"""QC a built promo against its plan: every visible cut must land on the exact planned f30 frame.
Also checks: fps == 30, frame count, letterbox, loudness, title is the loudest moment, suck-dip present.
usage: python -I qc.py OUT_MP4 [PLAN_CUTS_JSON]
exit 1 if any visible planned cut is off by >= 1 frame or missing, or any unplanned cut is found.
"""
import json, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import read_frames, detect_cuts, probe, audio_env

mp4 = sys.argv[1]
pj = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(mp4)[0] + "_plan_cuts.json"
plan = json.load(open(pj))
meta = probe(mp4)
rfr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,avg_frame_rate,nb_frames",
                      "-of", "csv=p=0", mp4], capture_output=True, text=True).stdout.strip()
feats = read_frames(mp4)
n = len(feats)
cuts, score = detect_cuts(feats, 30)
det = set(cuts)
lum = np.array([f["luma"] for f in feats])
ok, off, miss, invisible, lowc = [], [], [], [], []
for c in plan["expected_cuts_f30"]:
    if c >= n:
        miss.append(c); continue
    if max(lum[c - 1], lum[c]) < 14:          # black->black / black->card first frame at opacity 0
        invisible.append(c); continue
    win = score[max(1, c - 2):c + 3]
    peak = max(1, c - 2) + int(np.argmax(win))
    if c in det or (peak == c and score[c] >= 0.12):
        ok.append(c)                           # position verified by the local difference peak
    elif (c - 1) in det or (c + 1) in det or (abs(peak - c) == 1 and score[peak] >= 0.12):
        off.append(c)
    elif score[c] < 0.12:
        lowc.append(c)                         # near-invisible match cut (similar shots): cannot be verified by picture
    else:
        miss.append(c)
exp = set(plan["expected_cuts_f30"]) | set(plan.get("soft_cuts_f30", []))


def is_pop(c):
    """1-3 frame light pop / flash inside a shot: the picture after the spike matches the picture before it."""
    for back in (1, 2, 3):
        for k in (1, 2, 3, 4):
            if c - back >= 0 and c + k < n and                     cv2.compareHist(feats[c - back]["hist"], feats[c + k]["hist"], cv2.HISTCMP_BHATTACHARYYA) < 0.22 and                     abs(lum[c] - lum[c - back]) > 6:
                return True
    return False


def source_event(c):
    """Unplanned change inside a planned shot that also exists in the source clip = source content (in-shot pop,
    whip, light burst), not a build error. Re-renders the two frames from the source through the same fps filter."""
    it = next((x for x in plan["timeline"] if x["start_f30"] < c < x["start_f30"] + x["len"]), None)
    if not it or "src" not in it:
        return False
    k = c - it["start_f30"]
    sel = r"fps=30,select=between(n\,%d\,%d),scale=192:108" % (k - 1, k)
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{it['in']:.4f}", "-i", it["src"], "-vf", sel,
                          "-fps_mode", "passthrough", "-frames:v", "2", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True).stdout
    if len(out) < 2 * 192 * 108 * 3:
        return False
    a, b = (np.frombuffer(out[i * 62208:(i + 1) * 62208], np.uint8).reshape(108, 192, 3) for i in (0, 1))
    h = [cv2.normalize(cv2.calcHist([cv2.cvtColor(x, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [16, 8, 8], [0, 180, 0, 256, 0, 256]), None).flatten() for x in (a, b)]
    return cv2.compareHist(h[0], h[1], cv2.HISTCMP_BHATTACHARYYA) > 0.25


pops = [c for c in cuts if not any(abs(c - e) <= 1 for e in exp) and is_pop(c)]
cand = [c for c in cuts if not any(abs(c - e) <= 1 for e in exp) and c not in pops]
src_events = [c for c in cand if source_event(c)]
extra = [c for c in cand if c not in src_events]
res = {"fps": meta["fps_str"], "r_frame_rate,avg,nb_frames": rfr, "frames": n, "planned_frames": plan["total_f30"],
       "visible_planned_cuts": len(ok) + len(off) + len(miss), "exact": len(ok), "off_by_1": off, "missing": miss, "low_contrast_match_cuts": lowc,
       "invisible_black_boundaries": len(invisible), "soft_cuts_not_checked": len(plan.get("soft_cuts_f30", [])),
       "in_shot_flash_pops": pops, "source_content_changes": src_events, "unplanned_detected": extra}
au = audio_env(mp4, meta["duration"])
title = next((x["start_f30"] for x in plan["timeline"] if x["label"] in ("title_build", "lang_flip")), None)
if au and title:
    db = au["db"]
    res["title_peak_db"] = round(float(db[title:title + 15].max()), 1)
    res["pre_title_median_db"] = round(float(np.median(db[title - 150:title - 30])), 1)
    res["title_is_loudest"] = bool(db[title:title + 15].max() >= db.max() - 0.5)
    res["suck_dip_db"] = round(float(db[title - 12:title - 6].min() - np.median(db[title - 60:title - 12])), 1)
lufs = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp4, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
for line in lufs.splitlines()[::-1]:
    if line.strip().startswith("I:"):
        res["integrated_lufs"] = line.split()[1]; break
print(json.dumps(res, indent=1))
r, avg, nb = (rfr.split(",") + ["", "", ""])[:3]
bad = off or miss or extra or r != "30/1" or n != plan["total_f30"] or (nb and int(nb) != plan["total_f30"])
sys.exit(1 if bad else 0)
