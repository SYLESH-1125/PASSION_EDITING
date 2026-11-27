"""Contact sheets: one thumbnail per shot (middle frame) labelled with shot#, start f30 and length f30.
Also a dense strip for a time range (every native frame) to inspect title cards / transitions frame by frame.

usage:
  python -I contact.py shots VIDEO SHOTS_JSON OUT_PREFIX [cols=6] [per_sheet=36]
  python -I contact.py strip VIDEO START_S END_S OUT_PNG [step=1] [cols=8]
"""
import sys, json, cv2, numpy as np


def label(img, text):
    cv2.rectangle(img, (0, 0), (img.shape[1], 18), (0, 0, 0), -1)
    cv2.putText(img, text, (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1, cv2.LINE_AA)
    return img


def grab(cap, t, w=320):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    if not ok:
        fr = np.zeros((180, 320, 3), np.uint8)
    h = int(fr.shape[0] * w / fr.shape[1])
    return cv2.resize(fr, (w, h))


def grid(tiles, cols):
    h, w = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    sheet = np.zeros((rows * h, cols * w, 3), np.uint8)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = t
    return sheet


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "shots":
        video, sj, prefix = sys.argv[2:5]
        cols = int(sys.argv[5]) if len(sys.argv) > 5 else 6
        per = int(sys.argv[6]) if len(sys.argv) > 6 else 36
        shots = json.load(open(sj))
        cap = cv2.VideoCapture(video)
        tiles = []
        for s in shots:
            t = (s["start_s"] + s["end_s"]) / 2
            tiles.append(label(grab(cap, t), f"#{s['i']} f{s['start_f30']} L{s['len_f30']} {s['kind'][:5]}"))
        for k in range(0, len(tiles), per):
            cv2.imwrite(f"{prefix}_{k // per:02d}.jpg", grid(tiles[k:k + per], cols), [cv2.IMWRITE_JPEG_QUALITY, 80])
        print(f"{len(tiles)} shots -> {(len(tiles) + per - 1) // per} sheets")
    else:
        video, a, b, out = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
        step = int(sys.argv[6]) if len(sys.argv) > 6 else 1
        cols = int(sys.argv[7]) if len(sys.argv) > 7 else 8
        cap = cv2.VideoCapture(video)
        fps = cap.get(cv2.CAP_PROP_FPS)
        idx0 = int(round(a * fps))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx0)
        tiles, i = [], 0
        while True:
            pos = (idx0 + i) / fps          # label from the frame index, not the decoder clock
            ok, fr = cap.read()
            if not ok or pos > b:
                break
            if i % step == 0:
                fr = cv2.resize(fr, (240, int(fr.shape[0] * 240 / fr.shape[1])))
                tiles.append(label(fr, f"{pos:.3f}s f30={round(pos * 30)}"))
            i += 1
        cv2.imwrite(out, grid(tiles, cols), [cv2.IMWRITE_JPEG_QUALITY, 82])
        print(f"{len(tiles)} frames @ {fps:.3f}fps")
