"""Make a frame-exact plan from a clip catalogue + a measured Tamil-promo template.

catalogue JSON: [{"src": "x.mp4", "in": 3.2, "out": 7.9, "tag": "hero|action|impact|wide|face|button|gun|fire|any"}, ...]
meta JSON:      {"title": "தமிழ் title", "title_latin": "TITLE", "langs": ["தலைப்பு","..."],   # langs -> lang_flip
                 "hero_prefix": "MAKKAL SELVAN", "hero": "NAME", "presents": "PRODUCER NAME",
                 "cast": ["NAME", ...], "crew": [["MUSIC","NAME"], ["EDITING","NAME"], ...],
                 "director": "NAME", "date": "IN CINEMAS ...", "card_color": "gold|silver|orange", "texture": "embers|none"}
usage: python -I plan.py trailer|title_teaser|glimpse|song_hook|song_sketch_outro|video_song_promo|lyric_video CATALOGUE META SECONDS OUT_PLAN
  song kinds need meta['music'] (+ 'music_start'); lyric_video needs meta['lyrics']

All numbers are f30 frames measured from 17 official promos (see references/measurements.md).
"""
import json, sys, itertools

FPS = 30


class Picker:
    def __init__(self, cat):
        self.cat = [dict(c, used=0.0) for c in cat]

    def take(self, n, tag="any", strict=False):
        """strict=True: only clips carrying that tag (stutter/strobe/flash must sit on a real impact/fire moment)."""
        need = n / FPS + 0.10
        pools = [c for c in self.cat if c.get("tag") == tag] if tag != "any" else []
        if strict:
            for c in pools:
                start = c["in"] + c["used"]
                if c["out"] - start >= need:
                    c["used"] += need
                    return {"src": c["src"], "in": round(start + 0.04, 3), "label": tag}
            tag, pools = "any", []
        pools += [c for c in self.cat if c.get("tag") in (None, "any", "action", "wide", "face")] + self.cat
        for c in pools:
            start = c["in"] + c["used"]
            if c["out"] - start >= need:
                c["used"] += need
                return {"src": c["src"], "in": round(start + 0.04, 3), "label": c.get("tag", "any")}
        # recycle: allow reuse from the start of the longest clip
        c = max(self.cat, key=lambda c: c["out"] - c["in"])
        c["used"] = need
        return {"src": c["src"], "in": round(c["in"] + 0.04, 3), "label": "reuse"}


def shot(p, n, tag="any", **kw):
    d = p.take(n, tag); d.update({"t": "shot", "len": n}); d.update(kw); return d


def credit(role, name, m, frames=30):
    return {"t": "card", "spec": {"type": "credit", "frames": frames, "role": role, "name": name,
                                  "color": m.get("card_color", "gold"), "texture": m.get("texture", "embers")}}


def title_card(m):
    if m.get("langs"):
        return {"t": "card", "spec": {"type": "lang_flip", "frames": len(m["langs"]) * 61 - 6, "titles": m["langs"], "hold": 55}}
    return {"t": "card", "spec": {"type": "title_build", "frames": 120, "title": m["title"], "color": m.get("title_color", "silver")}}


def billing(m, frames=75):
    block = [f"{m.get('presents','')} PRESENTS", f"WRITTEN & DIRECTED BY {m.get('director','')}"] + \
            [f"{r} {n}" for r, n in m.get("crew", [])] + [" · ".join(m.get("cast", []))]
    return {"t": "card", "spec": {"type": "billing", "frames": frames, "title": m["title"], "block": block,
                                  "date": m.get("date", ""), "color": m.get("card_color", "gold")}}


def trailer(p, m, total):
    """Measured: median shot 25-38 f, p10 3-14, cuts/min 39-54, cards on black 30 f (crew) / 40-50 (cast) /
    76 (hero name), title at 84-92 % of runtime, then button + director card + billing."""
    it, hits = [], []
    # post-title block is a FIXED-length tail in the references (Leo/Vikram ~18 s from title start to end).
    # Scale it for short cuts so the title start still lands at 84-92 % of runtime.
    tc = title_card(m)
    long_cut = total >= 120 * FPS
    btn = 96 if long_cut else 60
    tail = [shot(p, btn, "button"), credit("WRITTEN & DIRECTED BY", m.get("director", ""), m, 48 if long_cut else 45)]
    if long_cut:
        tail.append(shot(p, 50, "hero"))
    tail.append(billing(m, 75 if long_cut else 60))
    post = tc["spec"]["frames"] + sum(x.get("len", x.get("spec", {}).get("frames", 0)) for x in tail)
    title_f = total - post
    act1_end, act2_end = int(title_f * 0.34), int(title_f * 0.68)
    it += [{"t": "black", "len": 30}]
    it += [shot(p, 70, "wide"), credit("", f"{m.get('presents','')} PRESENTS", m, 60)]
    lens = itertools.cycle([48, 40, 56, 36, 44])
    f = sum(x.get("len", x.get("spec", {}).get("frames", 0)) for x in it)
    while f < act1_end - 160:
        n = next(lens); it.append(shot(p, n)); f += n
        if len(it) % 4 == 0:
            it.append({"t": "black", "len": 8}); f += 8           # first-glance style dark beat
    it += [shot(p, 85, "hero"), {"t": "card", "spec": {"type": "hero_name", "frames": 76, "prefix": m.get("hero_prefix", ""),
                                                        "name": m.get("hero", ""), "texture": m.get("texture", "embers")}}]
    f += 161
    cast = list(m.get("cast", []))
    lens = itertools.cycle([34, 28, 40, 30, 36, 26])
    k = 0
    while f < act2_end:
        k += 1
        if k == 3:
            it.append({"t": "stutter", **p.take(4, "impact", strict=True), "len": 4, "repeat": 3}); f += 12; hits.append(f - 12)
        elif k == 6:
            it.append(shot(p, 20, "fire")); it.append({"t": "flash", **p.take(3, "fire", strict=True), "len": 3}); f += 23
        elif k % 3 == 0 and cast:
            it.append(credit("", cast.pop(0), m, 45)); f += 45
        else:
            n = next(lens); it.append(shot(p, n)); hits.append(f + n // 2); f += n
    crew = list(m.get("crew", []))
    lens = itertools.cycle([30, 24, 20, 16, 14, 12, 10, 8])  # accelerating act 3
    k = 0
    while f < title_f - 40:
        k += 1
        if k % 3 == 0 and crew:
            r, nme = crew.pop(0); it.append(credit(r, nme, m, 30)); f += 30
        elif k == 4:
            it.append({"t": "strobe", **p.take(30, "impact", strict=True), "len": 30, "period": 4}); f += 30
        elif k == 7:
            it += [shot(p, 10, "gun"), {"t": "black", "len": 6}, shot(p, 10, "gun"), {"t": "black", "len": 5}]; hits += [f + 2, f + 18]; f += 31
        else:
            n = next(lens); it.append(shot(p, n)); hits.append(f + max(2, n // 3)); f += n
    if f < title_f:
        it.append(shot(p, title_f - f)); f = title_f
    it.append(tc); it += tail
    return it, hits, title_f


def title_teaser(p, m, total):
    """Coolie / Vikram title-teaser grammar: one staged scene, long takes 84-460 f, credits placed in-world,
    a star card (dotmatrix 177 f or hero_name 76 f), emblem at ~80-85 %, billing."""
    it = [{"t": "card", "spec": {"type": "credit", "frames": 72, "role": "", "name": f"{m.get('presents','')} PRESENTS",
                                  "color": "white", "texture": "none"}}]
    f = 72; hits = []
    lens = itertools.cycle([180, 120, 240, 90, 150])
    star_at = int(total * 0.40); title_f = int(total * 0.82)
    while f < title_f:
        if abs(f - star_at) < 120 and not any(x.get("spec", {}).get("type") == "dotmatrix" for x in it):
            it.append({"t": "card", "spec": {"type": "dotmatrix", "frames": 177, "word1": m.get("star_word1", "SUPER"),
                                              "word2": m.get("star_word2", "STAR"), "name": m.get("hero", ""), "name_native": m.get("hero_native", "")}})
            f += 177; continue
        n = min(next(lens), title_f - f)
        if n < 20: break
        it.append(shot(p, n)); hits.append(f + n // 2); f += n
    title_f = f
    tc = title_card(m); it.append(tc); f += tc["spec"]["frames"]
    it += [shot(p, 90, "button"), billing(m, 90)]
    return it, hits, title_f


def glimpse(p, m, total):
    """Vikram First Glance / Kanguva glimpse: fragments of 20-60 f separated by 6-26 f black beats,
    2-frame lightning flashes, title emblem ~160 f at 65-75 %, button, wish/date card."""
    it, hits, f = [{"t": "black", "len": 11}], [], 11
    title_f = int(total * 0.70)
    lens = itertools.cycle([39, 36, 31, 24, 26, 19])
    blacks = itertools.cycle([15, 17, 9, 10, 26, 6])
    k = 0
    while f < title_f - 60:
        k += 1
        n = next(lens); it.append(shot(p, n)); hits.append(f + n - 3); f += n
        if k % 5 == 0:
            it.append({"t": "flash", **p.take(2), "len": 2}); f += 2
        b = next(blacks); it.append({"t": "black", "len": b}); f += b
    tc = title_card(m); tc["spec"]["frames"] = max(tc["spec"]["frames"], 160) if tc["spec"]["type"] == "title_build" else tc["spec"]["frames"]
    title_f = f; it.append(tc); f += tc["spec"]["frames"]
    it += [{"t": "black", "len": 8}, shot(p, 100, "button"),
           {"t": "card", "spec": {"type": "credit", "frames": 150, "role": m.get("wish_small", ""), "name": m.get("wish", m.get("date", "")),
                                   "color": "white", "texture": "none", "tracking": 0.45}}]
    return it, hits, title_f


def beat_grid(m):
    """Beat frames (f30) of the song in meta['music'] (offset meta['music_start'] seconds)."""
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from beatgrid import track
    bpm, beats, bar0, conf = track(m["music"])
    st = m.get("music_start", 0.0)
    bf = [int(round((b - st) * FPS)) for b in beats if b >= st]
    k0 = next((k for k, b in enumerate(beats) if b >= st), 0)
    return bpm, bf, (bar0 - k0) % 4, conf


ANTICIPATE = 2  # measured: accent-locked song cuts land 1-3 f BEFORE the accent (Monica promo 0.40, Vaathi 0.33 vs 0.10 chance)


def song_hook(p, m, total):
    """Hook-teaser song promo (Hukum / Naa Ready / Monica / Bloody Sweet, 20-50 s):
    presents card -> star card (hero_name strobing 3 on / 3 off x8) -> hook footage cut on the bar with
    anticipation -> emblem -> song card (song, FIRST SINGLE, date) held 150-330 f -> billing."""
    bpm, bf, bar0, _ = beat_grid(m)
    beat = 60 / bpm * FPS
    it = [{"t": "card", "spec": {"type": "credit", "frames": 72, "role": "", "name": f"{m.get('presents','')} PRESENTS",
                                  "color": "white", "texture": "none"}}]
    f = 72
    it.append({"t": "card", "spec": {"type": "hero_name", "frames": 72, "prefix": m.get("hero_prefix", ""), "name": m.get("hero", ""),
                                      "texture": m.get("texture", "embers"), "strobe": [3, 3, 8]}}); f += 72
    song_card = 150 if total < 40 * FPS else 330
    tail = (title_card(m)["spec"]["frames"] if m.get("emblem", True) else 0) + song_card + 90
    hook_end = total - tail
    step = 4 if beat * 4 <= 60 else 2          # shots 33-60 f like the measured hook promos
    grid = [b - ANTICIPATE for k, b in enumerate(bf) if (k - bar0) % step == 0 and b - ANTICIPATE > f + 20]
    hits = []
    for g in grid:
        if g > hook_end: break
        n = g - f
        if n >= 12:
            it.append(shot(p, n)); hits.append(g + ANTICIPATE); f = g
    if hook_end - f >= 12:
        it.append(shot(p, hook_end - f, "hero")); f = hook_end
    title_f = f
    if m.get("emblem", True):
        tc = title_card(m); it.append(tc); f += tc["spec"]["frames"]
    it.append({"t": "card", "spec": {"type": "flat", "frames": song_card, "small": m.get("song_small", "FIRST SINGLE"),
               "text": m.get("song", "SONG") + "<br><span style='font-size:46px;letter-spacing:.3em'>" + m.get("song_date", "") + "</span>",
               "fg": "#f2f2f2", "size": 130}, "label": "song_card"})
    it.append(billing(m, 90))
    return it, hits, title_f


def song_sketch_outro(p, m, total):
    """Kaavaalaa / Arabic Kuthu promo ending: after the dialogue sketch (user footage, no music) the hook drops and
    flat illustrated credits flip colourway EVERY BEAT. Measured on Kaavaalaa: presents 3 beats, star 8, music 4,
    writer-director 6, then song + date card 104 f and the film billing."""
    bpm, bf, bar0, _ = beat_grid(m)
    beat = 60 / bpm * FPS
    it, f = [], 0
    sketch = m.get("sketch_f30", 0)
    if sketch:
        it.append(shot(p, sketch, "sketch")); f = sketch
    for role, name, nb in [("", m.get("presents", "") + "<br><span style='font-size:60px'>presents</span>", 3),
                           ("&#9733; " + m.get("hero_prefix", "superstar") + " &#9733;", m.get("hero", ""), 8),
                           ("music", m.get("composer", ""), 4), ("writer - director", m.get("director", ""), 6)]:
        n = int(round(nb * beat))
        it.append({"t": "card", "spec": {"type": "beatflip", "frames": n, "beat_f": beat, "role": role, "name": name}}); f += n
    it.append({"t": "card", "spec": {"type": "flat", "frames": 104, "small": "", "text": m.get("song", "SONG") +
               "<br><span style='font-size:40px'>FIRST SINGLE FROM " + m.get("song_date", "") + "</span>",
               "fg": "#f5c242", "size": 130}, "label": "song_card"})
    it.append(billing(m, 60))
    return it, [], sketch


def video_song_promo(p, m, total):
    """Vaathi Coming / Rowdy Baby / Jalabulajangu video promo: one choreography section (~250 f) cut every 2 beats
    with anticipation, persistent logo bug, 50 f end slate, repeated to fill (loops cleanly for Reels / Status)."""
    bpm, bf, bar0, _ = beat_grid(m)
    sec = m.get("loop_f30", 250)
    one, f, hits = [], 0, []
    grid = [b - ANTICIPATE for k, b in enumerate(bf) if (k - bar0) % 2 == 0 and b - ANTICIPATE > 20]
    for g in grid:
        if g > sec: break
        n = g - f
        if n >= 20:
            one.append(shot(p, n)); hits.append(g + ANTICIPATE); f = g
    if sec - f >= 12:
        one.append(shot(p, sec - f)); f = sec
    loop = one + [billing(m, 50)]
    it = []
    for _ in range(max(1, int(total // (sec + 50)))):
        it += [dict(x) for x in loop]
    m["_logo_bug"] = True
    return it, hits, 0


def lyric_video(p, m, total):
    """Lyric video: one lyric line = one composition (measured ~1 bar median, 40-75 f), giant condensed word
    behind the singer + small tracked sung word; cut 2 f before the line's vocal onset.
    meta['lyrics'] = [{"t": seconds_into_song, "big": "PURIYUDHA", "small": "puriyudha"}, ...]"""
    lines = sorted(m["lyrics"], key=lambda x: x["t"])
    st = m.get("music_start", 0.0)
    starts = [max(0, int(round((l["t"] - st) * FPS)) - ANTICIPATE) for l in lines]
    it, f = [], 0
    if starts and starts[0] > 0:
        it.append(shot(p, starts[0], "wide")); f = starts[0]
    for k, l in enumerate(lines):
        end = starts[k + 1] if k + 1 < len(lines) else min(total, starts[k] + 90)
        n = end - starts[k]
        if n < 6: continue
        d = p.take(n, l.get("tag", "singer"))
        spec = {k2: v for k2, v in l.items() if k2 not in ("t", "tag")}
        spec.setdefault("big_color", m.get("lyric_color", "#f2b630"))
        it.append({"t": "lyric", "src": d["src"], "in": d["in"], "len": n, "spec": spec, "mask": m.get("lyric_mask", True), "label": "lyric"})
        f = end
    return it, [], 0


if __name__ == "__main__":
    kind, cat, meta, secs, out = sys.argv[1:6]
    p = Picker(json.load(open(cat, encoding="utf-8")))
    m = json.load(open(meta, encoding="utf-8"))
    total = int(float(secs) * FPS)
    T = {"trailer": trailer, "title_teaser": title_teaser, "glimpse": glimpse, "song_hook": song_hook,
         "song_sketch_outro": song_sketch_outro, "video_song_promo": video_song_promo, "lyric_video": lyric_video}
    items, hits, title_f = T[kind](p, m, total)
    end = sum(x.get("len", 0) * x.get("repeat", 1) if x["t"] != "card" else x["spec"]["frames"] for x in items)
    song = kind in ("song_hook", "song_sketch_outro", "video_song_promo", "lyric_video")
    # lyric videos & video-song promos: mostly full 16:9 in the measured set; everything else 2.35/2.39 scope
    lb = m.get("letterbox", None if kind in ("lyric_video", "video_song_promo") else 2.39)
    audio = {"file": m["music"], "start": m.get("music_start", 0.0)} if song else {"synth": {"hits": hits, "title_f": title_f, "end_f": end}}
    plan = {"fps": FPS, "letterbox": lb, "kind": kind, "items": items, "audio": audio}
    if m.get("_logo_bug"):
        plan["logo_bug"] = {"text": m.get("title_latin", m["title"]), "y": 1000}
    json.dump(plan, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{kind}: {len(items)} items, {end} f ({end / FPS:.1f}s), title at f{title_f} ({title_f / end:.0%})")
