"""Frame-by-frame analysis of a promo video (trailer / glimpse / title teaser / song promo).

Measures, on every native frame:
  - hard cuts (HSV histogram + pixel difference, adaptive threshold)
  - flash frames (white / colour flashes), black frames, dips to black, fades
  - letterbox bars -> active picture aspect ratio
  - text/title-card likelihood (dark frame with dense high-contrast edges)
and on the audio (48 kHz mono):
  - RMS envelope per 30 fps frame, onsets (hits), silences (pre-drop gaps)
  - how many cuts land on an audio onset (within +-2 frames @30)

Every time is reported in seconds AND as a 30 fps timeline frame (f30 = round(t*30)).

usage: python -I analyze.py VIDEO OUT_DIR [--catalogue]
  --catalogue: sensitive cut detection for building a clip catalogue (over-splitting is harmless there,
               a missed cut puts an unplanned cut into the edit).
"""
import json, subprocess, sys, os, math
import numpy as np
import cv2

FPS_OUT = 30


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    num, den = map(int, v["avg_frame_rate"].split("/"))
    return {"fps": num / den, "fps_str": v["avg_frame_rate"], "w": int(v["width"]), "h": int(v["height"]),
            "duration": float(j["format"]["duration"])}


def f30(t):
    return int(round(t * FPS_OUT))


def read_frames(path):
    cap = cv2.VideoCapture(path)
    feats = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        small = cv2.resize(fr, (192, 108), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1, 2], None, [16, 8, 8], [0, 180, 0, 256, 0, 256])
        hist = cv2.normalize(hist, None).flatten()
        # letterbox: rows whose mean luma < 18 at top/bottom of full-res frame
        g_full = cv2.cvtColor(cv2.resize(fr, (fr.shape[1] // 4, fr.shape[0] // 4)), cv2.COLOR_BGR2GRAY)
        rows = g_full.mean(axis=1)
        top = 0
        while top < len(rows) // 2 and rows[top] < 18:
            top += 1
        bot = 0
        while bot < len(rows) // 2 and rows[-1 - bot] < 18:
            bot += 1
        edges = cv2.Canny(gray, 80, 200)
        sat = hsv[..., 1].mean()
        feats.append({"gray": gray, "hist": hist, "luma": float(gray.mean()), "sat": float(sat),
                      "lb": (top * 4, bot * 4), "edge": float(edges.mean() / 255.0),
                      "dark_frac": float((gray < 30).mean()), "std": float(gray.std()),
                      "bright_frac": float((gray > 110).mean())})
    cap.release()
    return feats


def detect_cuts(feats, fps, sensitive=False):
    n = len(feats)
    dh = np.zeros(n)
    dp = np.zeros(n)
    for i in range(1, n):
        dh[i] = cv2.compareHist(feats[i - 1]["hist"], feats[i]["hist"], cv2.HISTCMP_BHATTACHARYYA)
        dp[i] = np.abs(feats[i]["gray"].astype(np.int16) - feats[i - 1]["gray"].astype(np.int16)).mean() / 255.0
    score = 0.6 * dh + 0.4 * dp * 3
    win = max(5, int(fps))
    cuts = []
    for i in range(1, n):
        lo, hi = max(1, i - win), min(n, i + win + 1)
        local = np.median(score[lo:hi])
        thr, k, add = (0.16, 2.0, 0.03) if sensitive else (0.28, 3.0, 0.05)
        if score[i] > thr and score[i] > k * local + add:
            # both frames black -> not a cut
            if feats[i]["luma"] < 10 and feats[i - 1]["luma"] < 10:
                continue
            if cuts and i - cuts[-1] < 2:
                if score[i] > score[cuts[-1]]:
                    cuts[-1] = i
                continue
            cuts.append(i)
    return cuts, score


def classify_frames(feats):
    lum = np.array([f["luma"] for f in feats])
    std = np.array([f["std"] for f in feats])
    black = (lum < 10) & (std < 4)
    white = lum > 215
    return lum, black, white


def runs(mask):
    out, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        if not m and start is not None:
            out.append((start, i - 1)); start = None
    if start is not None:
        out.append((start, len(mask) - 1))
    return out


def audio_env(path, dur):
    sr = 48000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.float32)
    if a.size == 0:
        return None
    hop = sr // FPS_OUT
    nfr = len(a) // hop
    a = a[: nfr * hop].reshape(nfr, hop)
    rms = np.sqrt((a ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    # spectral flux-ish onset: positive diff of log energy in 4 bands
    spec = np.abs(np.fft.rfft(a * np.hanning(hop), axis=1))
    bands = [(20, 150), (150, 800), (800, 4000), (4000, 16000)]
    freqs = np.fft.rfftfreq(hop, 1 / sr)
    be = np.stack([np.log1p(spec[:, (freqs >= lo) & (freqs < hi)].sum(axis=1)) for lo, hi in bands], axis=1)
    flux = np.clip(np.diff(be, axis=0, prepend=be[:1]), 0, None).sum(axis=1)
    thr = np.median(flux) + 2.5 * np.std(flux)
    onsets = [i for i in range(1, len(flux) - 1) if flux[i] > thr and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1]]
    # silences: >= 6 frames (0.2 s) below max(-45 dB, peak-35)
    floor = max(-45.0, float(db.max()) - 35)
    sil = [r for r in runs(db < floor) if r[1] - r[0] + 1 >= 6]
    # tempo estimate from onset autocorrelation (60-180 bpm)
    ac = np.correlate(flux - flux.mean(), flux - flux.mean(), mode="full")[len(flux) - 1:]
    lags = np.arange(len(ac))
    lo, hi = int(FPS_OUT * 60 / 180), int(FPS_OUT * 60 / 60)
    best = lo + int(np.argmax(ac[lo:hi + 1])) if hi < len(ac) else None
    bpm = 60 * FPS_OUT / best if best else None
    return {"db": db, "flux": flux, "onsets": onsets, "silences": sil, "bpm": bpm, "floor": floor}


def main(path, outdir, sensitive=False):
    os.makedirs(outdir, exist_ok=True)
    meta = probe(path)
    fps = meta["fps"]
    feats = read_frames(path)
    n = len(feats)
    cuts, score = detect_cuts(feats, fps, sensitive)
    lum, black, white = classify_frames(feats)

    # shots
    bounds = [0] + cuts + [n]
    shots = []
    for k in range(len(bounds) - 1):
        a, b = bounds[k], bounds[k + 1] - 1
        seg = feats[a:b + 1]
        L = np.array([f["luma"] for f in seg])
        kind = "picture"
        S = np.array([f["std"] for f in seg])
        bf = np.mean([f["bright_frac"] for f in seg])
        dark = np.mean([f["dark_frac"] for f in seg])
        edge = np.mean([f["edge"] for f in seg])
        if L.mean() < 10 and S.mean() < 4:
            kind = "black"
        elif L.mean() > 215:
            kind = "white_flash"
        elif dark > 0.88 and 0.002 < bf < 0.08 and edge > 0.004:
            kind = "text_on_black?"
        shots.append({"i": k, "start_s": round(a / fps, 3), "end_s": round((b + 1) / fps, 3),
                      "start_f30": f30(a / fps), "len_frames_native": b - a + 1,
                      "len_f30": f30((b + 1) / fps) - f30(a / fps), "kind": kind,
                      "luma_mean": round(float(L.mean()), 1),
                      "fade_in": bool(len(L) > 4 and L[0] < 0.4 * L[len(L) // 2] and L[len(L) // 2] > 20),
                      "fade_out": bool(len(L) > 4 and L[-1] < 0.4 * L[len(L) // 2] and L[len(L) // 2] > 20)})

    # letterbox mode
    lbs = [f["lb"] for f in feats if f["luma"] > 25]
    lb_top = int(np.median([x[0] for x in lbs])) if lbs else 0
    lb_bot = int(np.median([x[1] for x in lbs])) if lbs else 0
    active_h = meta["h"] - lb_top - lb_bot
    aspect = round(meta["w"] / active_h, 2) if active_h > 0 else None

    au = audio_env(path, meta["duration"])
    cut_f30 = [f30(c / fps) for c in cuts]
    on_beat = None; chance = None
    if au:
        on = np.array(au["onsets"])
        hits = [c for c in cut_f30 if on.size and np.min(np.abs(on - c)) <= 2]
        on_beat = round(len(hits) / max(1, len(cut_f30)), 3)
        near = np.zeros(len(au["db"]), bool)
        for o in on:
            near[max(0, o - 2):o + 3] = True
        chance = round(float(near.mean()), 3)

    pics = [s for s in shots if s["kind"] == "picture"]
    lens = np.array([s["len_f30"] for s in pics]) if pics else np.array([0])
    dur = meta["duration"]
    # pacing curve: mean shot length (f30) per decile of runtime
    curve = []
    for d in range(10):
        t0, t1 = dur * d / 10, dur * (d + 1) / 10
        ins = [s["len_f30"] for s in pics if t0 <= s["start_s"] < t1]
        curve.append({"decile": d, "cuts": len(ins), "mean_len_f30": round(float(np.mean(ins)), 1) if ins else None})

    summary = {
        "file": os.path.basename(path), **meta, "frames": n, "cuts": len(cuts),
        "letterbox_px": [lb_top, lb_bot], "active_aspect": aspect,
        "shot_len_f30": {"median": float(np.median(lens)), "mean": round(float(lens.mean()), 1),
                         "p10": float(np.percentile(lens, 10)), "p90": float(np.percentile(lens, 90)),
                         "min": int(lens.min()), "max": int(lens.max())},
        "cuts_per_min": round(len(cuts) / dur * 60, 1),
        "black_runs": [{"start_s": round(a / fps, 3), "start_f30": f30(a / fps), "len_f30": f30((b + 1) / fps) - f30(a / fps)}
                       for a, b in runs(black) if b - a >= 0],
        "white_flashes": [{"start_s": round(a / fps, 3), "start_f30": f30(a / fps), "len_native": b - a + 1}
                          for a, b in runs(white)],
        "cuts_on_audio_onset_ratio": on_beat, "onset_chance_ratio": chance,
        "audio": None if not au else {
            "bpm_est": round(au["bpm"], 1) if au["bpm"] else None,
            "onsets": len(au["onsets"]),
            "silences": [{"start_s": round(a / FPS_OUT, 3), "start_f30": a, "len_f30": b - a + 1} for a, b in au["silences"]],
            "peak_db": round(float(au["db"].max()), 1),
        },
        "pacing_curve": curve,
    }
    with open(os.path.join(outdir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    with open(os.path.join(outdir, "shots.json"), "w", encoding="utf-8") as fh:
        json.dump(shots, fh, indent=1)
    if au:
        np.save(os.path.join(outdir, "audio_db_f30.npy"), au["db"])
        with open(os.path.join(outdir, "onsets_f30.json"), "w") as fh:
            json.dump([int(x) for x in au["onsets"]], fh)
    print(json.dumps({k: summary[k] for k in ("file", "fps_str", "duration", "cuts", "cuts_per_min", "active_aspect",
                                              "shot_len_f30", "cuts_on_audio_onset_ratio", "onset_chance_ratio")}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--catalogue" in sys.argv[3:])
