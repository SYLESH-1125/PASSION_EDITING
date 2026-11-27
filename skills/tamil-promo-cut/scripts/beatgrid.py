"""Beat-grid vs cut analysis for songs (video songs, lyric videos, song promos).

1. onset envelope at 100 Hz (spectral flux, 4 bands)
2. tempo by autocorrelation (70-180 BPM, octave-checked), phase by comb-filter search
3. for every cut (from analyze.py shots.json): signed offset to nearest beat in f30 frames,
   and grid position: on bar (beat 1 of 4) / on beat / on half-beat / off-grid.
4. chance baseline = share of the timeline within +-1 f30 of a beat.

usage: python -I beatgrid.py VIDEO ANALYSIS_DIR      -> ANALYSIS_DIR/beatgrid.json + prints summary
"""
import json, os, subprocess, sys
import numpy as np

SR, HOP = 22050, 220   # ~100.2 Hz envelope


def envelope(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.float32)
    n = len(a) // HOP
    fr = a[: n * HOP].reshape(n, HOP) * np.hanning(HOP)
    sp = np.abs(np.fft.rfft(fr, axis=1))
    fq = np.fft.rfftfreq(HOP, 1 / SR)
    bands = [(30, 150), (150, 600), (600, 3000), (3000, 10000)]
    be = np.stack([np.log1p(10 * sp[:, (fq >= lo) & (fq < hi)].sum(1)) for lo, hi in bands], 1)
    fl = np.clip(np.diff(be, axis=0, prepend=be[:1]), 0, None)
    env = fl[:, 0] * 1.5 + fl[:, 1:].sum(1)
    env = env - np.convolve(env, np.ones(50) / 50, mode="same")
    return np.clip(env, 0, None), SR / HOP


def tempo_phase(env, rate, t0=None, t1=None):
    seg = env if t0 is None else env[int(t0 * rate): int(t1 * rate)]
    ac = np.correlate(seg - seg.mean(), seg - seg.mean(), "full")[len(seg) - 1:]
    lags = np.arange(len(ac)) / rate
    best, bpm = -1, None
    for b in np.arange(70, 181, 0.25):
        L = 60 / b * rate
        s = sum(np.interp(L * k, np.arange(len(ac)), ac) for k in (1, 2, 4)) if L * 4 < len(ac) else -1
        if s > best:
            best, bpm = s, b
    period = 60 / bpm * rate
    # phase: comb over the whole envelope
    idx = np.arange(len(env))
    scores = [env[np.round(np.arange(ph, len(env), period)).astype(int).clip(0, len(env) - 1)].sum() for ph in np.arange(0, period, 0.5)]
    ph = np.argmax(scores) * 0.5
    # downbeat: which of 4 beat phases carries the most low-frequency energy -> approximation
    beats = np.arange(ph, len(env), period) / rate
    bar_scores = [env[np.round(beats[k::4] * rate).astype(int).clip(0, len(env) - 1)].sum() for k in range(4)]
    return bpm, beats, int(np.argmax(bar_scores))


def track(video):
    import librosa
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.float32).copy()
    oenv = librosa.onset.onset_strength(y=y, sr=SR, hop_length=128)
    tempo, bfr = librosa.beat.beat_track(onset_envelope=oenv, sr=SR, hop_length=128, units="frames", tightness=120)
    tempo = float(np.atleast_1d(tempo)[0])
    beats = librosa.frames_to_time(bfr, sr=SR, hop_length=128)
    conf = float(oenv[bfr].mean() / (oenv.mean() + 1e-9)) if len(bfr) else 0.0   # pulse clarity: >1.6 = steady beat
    # bar phase: beat index (mod 4) with the strongest low-end onsets
    low = librosa.onset.onset_strength(y=y, sr=SR, hop_length=128, fmax=200, n_mels=32)
    bar0 = int(np.argmax([low[bfr[k::4]].sum() for k in range(4)])) if len(bfr) >= 8 else 0
    return tempo, beats, bar0, conf


def main(video, adir):
    shots = json.load(open(os.path.join(adir, "shots.json"), encoding="utf-8"))
    cuts = np.array([s["start_s"] for s in shots[1:]])
    bpm, beats, bar0, conf = track(video)
    beat_f30 = 30 * 60 / bpm
    res = {"bpm": round(bpm, 2), "beat_len_f30": round(beat_f30, 2), "beat_confidence": round(conf, 2), "cuts": int(len(cuts))}
    if len(cuts) and len(beats) > 4:
        rows = []
        period = float(np.median(np.diff(beats)))
        for c in cuts:
            k = int(np.argmin(np.abs(beats - c)))
            off_f = (c - beats[k]) * 30
            half_t = beats[k] + period / 2 * (1 if c >= beats[k] else -1)
            pos = "off"
            if abs(off_f) <= 1.5:
                pos = "bar" if (k - bar0) % 4 == 0 else "beat"
            elif abs((c - half_t) * 30) <= 1.5:
                pos = "half"
            rows.append({"t": round(float(c), 3), "off_f30": round(float(off_f), 2), "pos": pos})
        from collections import Counter
        cnt = Counter(r["pos"] for r in rows)
        on = [r for r in rows if r["pos"] in ("bar", "beat")]
        d = np.diff(cuts)
        res.update({
            "on_beat_ratio": round(len(on) / len(rows), 3),
            "on_beat_or_half_ratio": round((len(on) + cnt["half"]) / len(rows), 3),
            "chance_on_beat": round(min(1, 3.0 / beat_f30), 3),
            "chance_on_beat_or_half": round(min(1, 6.0 / beat_f30), 3),
            "bar_share_of_on_beat": round(cnt["bar"] / max(1, len(on)), 2),
            "positions": dict(cnt),
            "mean_signed_offset_on_grid_f30": round(float(np.mean([r["off_f30"] for r in on])), 2) if on else None,
            "shot_len_beats_median": round(float(np.median(d) / period), 2) if len(d) else None,
            "shot_len_beats_hist": dict(Counter(round(x / period * 2) / 2 for x in d).most_common(8)),
        })
        json.dump({"summary": res, "cuts": rows}, open(os.path.join(adir, "beatgrid.json"), "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
