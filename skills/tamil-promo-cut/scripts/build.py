"""Frame-exact Tamil-promo builder. Plan JSON -> 30 fps master (1920x1080, optional 2.39 letterbox) + expected cut list.

plan = {
  "fps": 30, "letterbox": 2.39,             # 2.35/2.39 = every measured trailer; null = full 16:9
  "items": [
    {"t": "shot",    "src": "a.mp4", "in": 12.40, "len": 36},              # len in f30 frames
    {"t": "black",   "len": 6},                                           # cut-to-black beat
    {"t": "flash",   "src": "a.mp4", "in": 15.0, "len": 3},               # overexposed flash frame(s)
    {"t": "stutter", "src": "a.mp4", "in": 20.0, "len": 4, "repeat": 3},  # same 4 f repeated (Leo #7-10)
    {"t": "strobe",  "src": "a.mp4", "in": 30.0, "len": 30, "period": 4}, # alternate normal / cool-blown (Jailer)
    {"t": "invert",  "src": "a.mp4", "in": 40.0, "len": 4},               # negative flash (Coolie #144)
    {"t": "card",    "spec": {"type": "credit", "frames": 30, ...}}       # see cards.py
  ],
  "audio": {"file": "music.wav"} | {"synth": {"hits": [f30,...], "title_f": N, "end_f": N}}
}
usage: python -I build.py PLAN_JSON OUT_MP4   (needs ffmpeg; cards need playwright python -> set CARDS_PY)
"""
import json, os, subprocess, sys, shutil, hashlib, wave
import numpy as np

FPS = 30
W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
CARDS_PY = os.environ.get("CARDS_PY", sys.executable)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("ffmpeg failed:\n" + " ".join(cmd) + "\n" + r.stderr[-2000:])


def frame_vf(lb, extra=""):
    if lb:
        ah = int(round(W / lb / 2) * 2)
        top = (H - ah) // 2
        base = f"fps={FPS},scale={W}:-2,crop={W}:{ah},pad={W}:{H}:0:{top}:black"
    else:
        base = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    return (extra + "," if extra else "") + base + ",setsar=1,format=yuv420p"


TS = ["-video_track_timescale", "15360"]  # 15360 = 512 ticks per frame at 30 fps -> exact 30/1 in the container
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", *TS]


def seg_shot(it, lb, out, extra=""):
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{it['in']:.4f}", "-i", it["src"], "-vf", frame_vf(lb, extra),
         "-frames:v", str(it["len"]), *ENC, out])


def seg_black(n, out):
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:r={FPS}", "-frames:v", str(n), *ENC, out])


def seg_card(spec, lb, out, tmp):
    key = hashlib.md5(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
    d = os.path.join(tmp, "card_" + key)
    if not os.path.exists(os.path.join(d, f"f_{spec['frames'] - 1:05d}.png")):
        sp = os.path.join(tmp, key + ".json")
        json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run([CARDS_PY, "-I", os.path.join(HERE, "cards.py"), sp, d], check=True)
    vf = "format=yuv420p"
    if lb:
        ah = int(round(W / lb / 2) * 2); top = (H - ah) // 2
        vf = f"drawbox=0:0:{W}:{top}:black:t=fill,drawbox=0:{H - top}:{W}:{top}:black:t=fill," + vf
    run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(d, "f_%05d.png"), "-vf", vf,
         "-frames:v", str(spec["frames"]), *ENC, out])


MATTE = os.path.join(os.path.expanduser("~"), ".claude", "skills", "video-studio-core", "scripts", "matte.py")


def seg_lyric(it, lb, out, tmp, i):
    """Shot + lyric type. mask=True: the giant word sits BEHIND the person (person matte from video-studio-core
    matte.py, MediaPipe), as in the Monica / Hukum lyric videos."""
    base = os.path.join(tmp, f"{i:04d}_base.mp4"); seg_shot(it, lb, base)
    spec = dict(it["spec"], type="lyric", frames=it["len"], transparent=True)
    key = hashlib.md5(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]
    d = os.path.join(tmp, "lyric_" + key)
    if not os.path.exists(os.path.join(d, f"f_{spec['frames'] - 1:05d}.png")):
        sp = os.path.join(tmp, key + ".json"); json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run([CARDS_PY, "-I", os.path.join(HERE, "cards.py"), sp, d], check=True)
    txt = ["-framerate", str(FPS), "-i", os.path.join(d, "f_%05d.png")]
    if it.get("mask", True) and os.path.exists(MATTE):
        wd = os.path.join(tmp, f"{i:04d}_matte"); os.makedirs(wd, exist_ok=True)
        mt = os.path.join(wd, "matte.mp4")
        r = subprocess.run([CARDS_PY, MATTE, "--work", wd, "--input", base, "--out", mt], capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(mt):
            run(["ffmpeg", "-y", "-v", "error", "-i", base, *txt, "-i", mt, "-filter_complex",
                 "[0:v][1:v]overlay=0:0:format=auto[c];[2:v]format=gray,scale=%d:%d[m];[0:v][m]alphamerge[p];[c][p]overlay=0:0,format=yuv420p" % (W, H),
                 "-frames:v", str(it["len"]), *ENC, out])
            return
        print("matte failed, lyric goes in front:", r.stderr[-300:])
    run(["ffmpeg", "-y", "-v", "error", "-i", base, *txt, "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p",
         "-frames:v", str(it["len"]), *ENC, out])


def build(plan, out_mp4):
    lb = plan.get("letterbox", 2.39)
    tmp = os.path.splitext(out_mp4)[0] + "_parts"
    os.makedirs(tmp, exist_ok=True)
    parts, cuts, soft, f = [], [], [], 0
    timeline = []
    for i, it in enumerate(plan["items"]):
        t = it["t"]
        p = os.path.join(tmp, f"{i:04d}.mp4")
        if t == "shot":
            seg_shot(it, lb, p, it.get("grade", ""))
            n = it["len"]
        elif t == "black":
            seg_black(it["len"], p); n = it["len"]
        elif t == "flash":
            seg_shot(it, lb, p, "eq=brightness=0.55:contrast=0.6:saturation=0.4"); n = it["len"]
        elif t == "invert":
            seg_shot(it, lb, p, "negate,hue=s=0.5"); n = it["len"]
        elif t == "stutter":
            one = os.path.join(tmp, f"{i:04d}_one.mp4"); seg_shot(it, lb, one)
            lst = os.path.join(tmp, f"{i:04d}.txt")
            open(lst, "w").write("".join(f"file '{os.path.abspath(one)}'\n" for _ in range(it.get("repeat", 3))))
            run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", *TS, p])
            n = it["len"] * it.get("repeat", 3)
            for k in range(1, it.get("repeat", 3)):
                soft.append(f + k * it["len"])
        elif t == "strobe":
            per = it.get("period", 4); n = it["len"]; subs = []
            for k in range(0, n, per):
                sp = os.path.join(tmp, f"{i:04d}_{k:03d}.mp4")
                sub = dict(it, **{"in": it["in"] + k / FPS, "len": min(per, n - k)})
                seg_shot(sub, lb, sp, "eq=brightness=0.25:saturation=0.5,colorbalance=bs=0.35:bm=0.2" if (k // per) % 2 else "")
                subs.append(sp)
                if k: cuts.append(f + k)
            lst = os.path.join(tmp, f"{i:04d}.txt")
            open(lst, "w").write("".join(f"file '{os.path.abspath(s)}'\n" for s in subs))
            run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", *TS, p])
        elif t == "lyric":
            seg_lyric(it, lb, p, tmp, i); n = it["len"]
        elif t == "card":
            seg_card(it["spec"], lb, p, tmp); n = it["spec"]["frames"]
        else:
            raise SystemExit("unknown item type " + t)
        if f:
            cuts.append(f)
        row = {"i": i, "t": t, "start_f30": f, "len": n, "label": it.get("label", it.get("spec", {}).get("type", ""))}
        if t in ("shot", "lyric"):
            row.update({"src": it["src"], "in": it["in"]})
        if t == "card" and it["spec"].get("strobe"):
            on, off, cyc = it["spec"]["strobe"]
            for k in range(cyc):
                soft += [f + k * (on + off) + on, f + (k + 1) * (on + off)]
        timeline.append(row)
        parts.append(p); f += n
    total = f
    lst = os.path.join(tmp, "all.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    vid = os.path.join(tmp, "video.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", *TS, vid])
    if plan.get("logo_bug"):   # persistent bottom-centre title over the whole promo (Vaathi Coming)
        lg = plan["logo_bug"]
        spec = {"type": "flat", "frames": 1, "text": lg["text"], "fg": "#f0b060", "size": 54, "y": lg.get("y", 1000) - 40, "transparent": True}
        d = os.path.join(tmp, "logo_bug"); sp = os.path.join(tmp, "logo_bug.json")
        json.dump(spec, open(sp, "w", encoding="utf-8"), ensure_ascii=False)
        subprocess.run([CARDS_PY, "-I", os.path.join(HERE, "cards.py"), sp, d], check=True)
        vid2 = os.path.join(tmp, "video_bug.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-loop", "1", "-i", os.path.join(d, "f_00000.png"), "-filter_complex",
             "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p", "-frames:v", str(total), *ENC, vid2])
        vid = vid2

    au = plan.get("audio", {})
    wav = os.path.join(tmp, "audio.wav")
    if "file" in au:
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{au.get('start', 0.0):.4f}", "-i", au["file"], "-t", f"{total / FPS:.4f}",
             "-ac", "2", "-ar", "48000", "-af", "afade=t=out:st=%.3f:d=0.6" % max(0, total / FPS - 0.6), wav])
    else:
        synth_audio(au.get("synth", {}), total, wav)
    # linear gain to target LUFS + true-peak limiter, measured and corrected twice (dynamic loudnorm flattens the
    # title hit - in every measured promo the title is the loudest moment)
    def lufs(path):
        st = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float([l.split()[1] for l in st.splitlines() if l.strip().startswith("I:")][-1])
    target = plan.get("target_lufs", -14.0)
    gain = target - lufs(wav); wav2 = os.path.join(tmp, "audio_master.wav")
    for _ in range(3):
        run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false", wav2])
        err = target - lufs(wav2)
        if abs(err) < 0.3: break
        gain += err
    run(["ffmpeg", "-y", "-v", "error", "-i", vid, "-i", wav2, "-map", "0:v", "-map", "1:a", "-c:v", "copy", *TS,
         "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", f"{total / FPS:.4f}", out_mp4])
    meta = {"total_f30": total, "expected_cuts_f30": sorted(set(cuts)), "soft_cuts_f30": sorted(set(soft)), "timeline": timeline}
    json.dump(meta, open(os.path.splitext(out_mp4)[0] + "_plan_cuts.json", "w"), indent=1)
    print(f"built {out_mp4}: {total} frames ({total / FPS:.2f}s), {len(meta['expected_cuts_f30'])} cuts")


def synth_audio(s, total, path):
    """Original placeholder score that follows the measured Tamil-promo sound rules:
    drone that rises per act, hits ON in-shot action frames (not on cuts), a 2-frame 'suck' dip 10 f before
    the title, the title hit = loudest moment (+6 dB over the section before), riser 120 f into the title."""
    sr = 48000; n = int(total / FPS * sr); t = np.arange(n) / sr
    title = s.get("title_f", int(total * 0.88)); end = s.get("end_f", total)
    prog = np.clip(t / (title / FPS), 0, 1)
    drone = (0.10 + 0.25 * prog) * (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t) + 0.3 * np.sin(2 * np.pi * 110 * t * (1 + 0.002 * np.sin(t))))
    rng = np.random.default_rng(7)
    noise = np.convolve(rng.standard_normal(n), np.ones(60) / 60, mode="same") * (0.05 + 0.25 * prog)
    y = drone + noise
    post = t > title / FPS
    y[post] *= 0.45

    def hit(f0, gain=1.0, dur=0.9):
        i0 = int(f0 / FPS * sr); m = int(dur * sr)
        if i0 >= n: return
        tt = np.arange(min(m, n - i0)) / sr
        boom = np.sin(2 * np.pi * (50 + 120 * np.exp(-tt * 18)) * tt) * np.exp(-tt * 4.5)
        crack = rng.standard_normal(len(tt)) * np.exp(-tt * 40) * 0.6
        y[i0:i0 + len(tt)] += gain * (boom + crack)

    for h in s.get("hits", []):
        hit(h, 0.9)
    # riser into the title
    r0 = max(0, title - 120); i0, i1 = int(r0 / FPS * sr), int(title / FPS * sr)
    tt = np.arange(i1 - i0) / sr; k = tt / max(tt[-1], 1e-6)
    y[i0:i1] += (k ** 2) * 0.5 * np.sin(2 * np.pi * (200 + 1800 * k ** 2) * tt) + (k ** 3) * 0.4 * rng.standard_normal(len(tt))
    # suck: 2-frame dip 10 f before title (measured: 1-3 f dip, 8-26 f before; never a long silence)
    a, b = int((title - 10) / FPS * sr), int((title - 8) / FPS * sr)
    y[a:b] *= 0.05
    hit(title, 2.0, 2.5)  # title = loudest point
    y = y / (np.abs(y).max() + 1e-9) * 0.95
    st = np.stack([y, y], axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    build(json.load(open(sys.argv[1], encoding="utf-8")), sys.argv[2])
