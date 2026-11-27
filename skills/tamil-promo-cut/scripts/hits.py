"""Big-hit vs cut alignment. hit = dB jump >= 9 dB within 3 frames and level >= peak-18 dB (f30 grid).
Reports: share of hits with a cut within +-1 f30, chance, and signed lag histogram (cut - hit)."""
import json, os, sys, numpy as np
from collections import Counter
ana = sys.argv[1]
tot = Counter()
for vid in sorted(os.listdir(ana)):
    d = os.path.join(ana, vid)
    if not os.path.exists(os.path.join(d, "audio_db_f30.npy")): continue
    db = np.load(os.path.join(d, "audio_db_f30.npy"))
    sh = json.load(open(os.path.join(d, "shots.json"), encoding="utf-8"))
    cuts = np.array([s["start_f30"] for s in sh[1:]])
    pk = db.max(); hits = []
    for i in range(3, len(db)):
        if db[i] - db[i-3:i].min() >= 9 and db[i] >= pk - 18 and (not hits or i - hits[-1] > 6):
            hits.append(i)
    lags = [int(cuts[np.argmin(np.abs(cuts - h))] - h) for h in hits] if len(cuts) else []
    on = sum(abs(l) <= 1 for l in lags)
    near = np.zeros(len(db), bool)
    for c in cuts: near[max(0, c-1):c+2] = True
    lc = Counter(l for l in lags if abs(l) <= 3); tot.update(lc)
    print(f"{vid}: hits={len(hits)} hit_on_cut(+-1)={on/max(1,len(hits)):.2f} chance={near.mean():.2f} lag-hist={dict(sorted(lc.items()))}")
print("ALL lag histogram (cut minus hit, f30):", dict(sorted(tot.items())))
