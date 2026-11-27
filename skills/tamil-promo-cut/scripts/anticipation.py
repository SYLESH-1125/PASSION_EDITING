"""Where exactly does a cut sit relative to the musical accent? (5.8 ms resolution)

For every cut: frames (f30) to the NEXT strong accent and from the PREVIOUS strong accent.
Strong accent = onset peak in the top 35 % of peak strengths (kicks, snares, vocal hits, choreography SFX).
Baseline: the same number of cuts placed at random (200 shuffles).
Output per video: share of cuts with a strong accent within 0..3 f AFTER the cut ("anticipation cut": the new shot
is already on screen when the hit lands), share with the accent exactly on the cut (|d|<=1 f), share 1..3 f BEFORE,
each vs random baseline.

usage: python -I anticipation.py VIDEO SHOTS_JSON
"""
import json, subprocess, sys
import numpy as np

SR, HOP = 22050, 128


def accents(video):
    import librosa
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    y = np.frombuffer(raw, np.float32).copy()
    o = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP)
    pk = librosa.util.peak_pick(o, pre_max=8, post_max=8, pre_avg=20, post_avg=20, delta=0.3, wait=10)
    thr = np.percentile(o[pk], 65) if len(pk) else 0
    strong = pk[o[pk] >= thr]
    return librosa.frames_to_time(strong, sr=SR, hop_length=HOP), len(y) / SR


def stats(cuts, acc):
    nxt, prv = [], []
    for c in cuts:
        a = acc[acc >= c - 1 / 60]
        b = acc[acc <= c + 1 / 60]
        nxt.append((a[0] - c) * 30 if len(a) else 99)
        prv.append((c - b[-1]) * 30 if len(b) else 99)
    nxt, prv = np.array(nxt), np.array(prv)
    on = np.minimum(np.abs(nxt), np.abs(prv)) <= 1.0
    after = (nxt > 1.0) & (nxt <= 3.5)     # accent lands 1-3 f after the cut
    before = (prv > 1.0) & (prv <= 3.5)    # accent landed 1-3 f before the cut
    return on.mean(), after.mean(), before.mean()


def main(video, shots_json):
    sh = json.load(open(shots_json, encoding="utf-8"))
    cuts = np.array([s["start_s"] for s in sh[1:]])
    acc, dur = accents(video)
    real = stats(cuts, acc)
    rng = np.random.default_rng(0)
    base = np.mean([stats(np.sort(rng.uniform(1, dur - 1, len(cuts))), acc) for _ in range(200)], axis=0)
    res = {"cuts": len(cuts), "accents_per_s": round(len(acc) / dur, 2),
           "on_accent(|d|<=1f)": [round(real[0], 2), round(base[0], 2)],
           "accent_1-3f_AFTER_cut": [round(real[1], 2), round(base[1], 2)],
           "accent_1-3f_BEFORE_cut": [round(real[2], 2), round(base[2], 2)]}
    print(json.dumps(res))
    return res


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
