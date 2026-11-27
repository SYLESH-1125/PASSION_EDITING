"""Aggregate all analysis/*/summary.json into one table (markdown + json).
usage: python -I aggregate.py ANALYSIS_DIR RAW_DIR OUT_MD
"""
import json, os, sys
from collections import Counter

CATEGORY = {
    "OKBMCL-frPU": "trailer", "Y5BeWdODPqo": "trailer", "Po3jStA673E": "trailer", "qeVfT2iLiu0": "trailer",
    "1_iUFT3nWHk": "trailer", "NXSigiaZ0W0": "title_teaser", "6xqNk5Sf5jo": "title_teaser",
    "EtXQqufHoAk": "announcement", "QYveXoqd-zY": "title_teaser", "Uw17HJkrGR0": "first_glance",
    "oBlxdr1KbEA": "glimpse", "UTiXQcrLlv4": "teaser", "sKdHm-VOqww": "song_promo", "qN3wfuPYTI4": "song_promo",
    "AvDrTyXNOxg": "song_promo", "7aj8p-QzYQU": "character_promo", "EptnMYijPjc": "countdown_promo",
}

ana, raw, out = sys.argv[1:4]
rows = []
for vid in sorted(os.listdir(ana)):
    p = os.path.join(ana, vid, "summary.json")
    if not os.path.exists(p):
        continue
    s = json.load(open(p, encoding="utf-8"))
    sh = json.load(open(os.path.join(ana, vid, "shots.json"), encoding="utf-8"))
    info = json.load(open(os.path.join(raw, vid + ".info.json"), encoding="utf-8"))
    k = Counter(x["kind"] for x in sh)
    rows.append({"id": vid, "cat": CATEGORY.get(vid, "?"), "title": info["title"].split("|")[0].strip(),
                 "fps": s["fps_str"], "dur": round(s["duration"], 1), "cuts": s["cuts"], "cpm": s["cuts_per_min"],
                 "ar": s["active_aspect"], "med": s["shot_len_f30"]["median"], "p10": s["shot_len_f30"]["p10"],
                 "p90": round(s["shot_len_f30"]["p90"], 1), "onset": s["cuts_on_audio_onset_ratio"],
                 "chance": s["onset_chance_ratio"], "bpm": s["audio"]["bpm_est"] if s["audio"] else None,
                 "white": len(s["white_flashes"]), "black_runs": len(s["black_runs"]),
                 "text": k.get("text_on_black?", 0),
                 "silences": [(x["start_f30"], x["len_f30"]) for x in s["audio"]["silences"]] if s["audio"] else [],
                 "curve": [c["mean_len_f30"] for c in s["pacing_curve"]]})
rows.sort(key=lambda r: (r["cat"], r["id"]))
with open(out, "w", encoding="utf-8") as fh:
    fh.write("| cat | title | fps | dur s | cuts | cuts/min | aspect | median shot f30 | p10 | p90 | cut-on-onset | chance | bpm | white flashes | text-on-black | silences (f30,len) |\n")
    fh.write("|" + "---|" * 16 + "\n")
    for r in rows:
        fh.write(f"| {r['cat']} | {r['title']} | {r['fps']} | {r['dur']} | {r['cuts']} | {r['cpm']} | {r['ar']} | {r['med']} | {r['p10']} | {r['p90']} | {r['onset']} | {r['chance']} | {r['bpm']} | {r['white']} | {r['text']} | {r['silences'][:4]} |\n")
    fh.write("\n## Pacing curve (mean shot length in f30 per runtime decile)\n\n")
    for r in rows:
        fh.write(f"- {r['cat']} / {r['title']}: {r['curve']}\n")
json.dump(rows, open(out.replace(".md", ".json"), "w", encoding="utf-8"), indent=1)
print(open(out, encoding="utf-8").read())
