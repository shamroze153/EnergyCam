"""Step 1 of the photoreal 3D (docs/recon.md): pick the frames of one phone video worth reconstructing from.

    python recon/select_frames.py "<video>" <area> [--fps 3] [--max 400] [--sheet out.jpg]

Writes to twin_scans/recon/<area>/ (git-ignored: these are pictures of the office):
  images/f_00001.jpg        the chosen frames, sharpest of each ~1/fps stretch, never a still repeat
  masks/f_00001.png         white = use, black = ignore (a person, padded): Brush skips black pixels
  colmap_masks/f_00001.jpg.png   the same mask under COLMAP's file naming (no features found on people)
  select.json               what was kept and why, so a rerun with the same settings does nothing
People are masked, never learnt into the splat; a frame mostly taken up by people is left out.
"""
import argparse, json, os, sys, time
import cv2, numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT_BASE = os.path.join(ROOT, "twin_scans", "recon")
BLUR_FLOOR = 0.40      # a frame under 40% of the video's median sharpness is motion blur
STILL_DIFF = 2.5       # mean grey difference (0-255) under which the camera has not moved
PAD = 0.10             # a person's box grows by this much each side before it is masked
TOO_MANY = 0.35        # a frame whose masked share is above this is left out


def sharpness(grey):
    return float(cv2.Laplacian(grey, cv2.CV_64F).var())


def scan(path):
    """One pass over the video: each frame's sharpness and a small grey copy for movement."""
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    sharp, small = [], []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        sharp.append(sharpness(g))
        small.append(cv2.resize(g, (96, int(96 * g.shape[0] / g.shape[1]))))
    cap.release()
    return fps, np.array(sharp), small


def choose(fps, sharp, small, target_fps, cap_n):
    """Sharpest frame of each stretch; blurred frames and still repeats dropped."""
    floor = BLUR_FLOOR * float(np.median(sharp)) if len(sharp) else 0
    step = max(1, int(round(fps / target_fps)))
    picked, last = [], None
    for s in range(0, len(sharp), step):
        i = s + int(np.argmax(sharp[s:s + step]))
        if sharp[i] < floor:
            continue
        if last is not None and float(np.mean(cv2.absdiff(small[i], small[last]))) < STILL_DIFF:
            continue
        picked.append(i)
        last = i
    if len(picked) > cap_n:                     # too many: keep an even spread
        picked = [picked[int(k * len(picked) / cap_n)] for k in range(cap_n)]
    return picked, floor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("area")
    ap.add_argument("--fps", type=float, default=3.0); ap.add_argument("--max", type=int, default=400)
    ap.add_argument("--sheet", default=None)
    a = ap.parse_args()
    out = os.path.join(OUT_BASE, a.area)
    man_path = os.path.join(out, "select.json")
    settings = {"video": os.path.abspath(a.video), "fps": a.fps, "max": a.max,
                "mtime": os.path.getmtime(a.video)}
    if os.path.exists(man_path):
        old = json.load(open(man_path))
        if old.get("settings") == settings and all(os.path.exists(os.path.join(out, "images", f["name"])) for f in old["frames"]):
            print("already done:", len(old["frames"]), "frames in", out)
            return
    for d in ("images", "masks", "colmap_masks"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    t0 = time.time()
    fps, sharp, small = scan(a.video)
    picked, floor = choose(fps, sharp, small, a.fps, a.max)
    print("frames %d at %.1f fps -> %d chosen (blur floor %.0f) in %.0f s" % (len(sharp), fps, len(picked), floor, time.time() - t0))

    from ultralytics import YOLO
    import privacy_blur as pb
    model = YOLO(pb.DETECTOR)
    want = set(picked)
    cap = cv2.VideoCapture(a.video)
    frames, dropped, with_people, i, n = [], 0, 0, -1, 0
    while want:
        ok, fr = cap.read()
        if not ok:
            break
        i += 1
        if i not in want:
            continue
        want.discard(i)
        h, w = fr.shape[:2]
        boxes = pb.people_boxes(fr, model, imgsz=960)
        mask = np.full((h, w), 255, np.uint8)
        for x1, y1, x2, y2, _ in boxes:
            px, py = int((x2 - x1) * PAD), int((y2 - y1) * PAD)
            mask[max(0, y1 - py):min(h, y2 + py), max(0, x1 - px):min(w, x2 + px)] = 0
        share = float(np.mean(mask == 0))
        if share > TOO_MANY:
            dropped += 1
            continue
        with_people += bool(boxes)
        n += 1
        name = "f_%05d.jpg" % n
        cv2.imwrite(os.path.join(out, "images", name), fr, [cv2.IMWRITE_JPEG_QUALITY, 95])
        cv2.imwrite(os.path.join(out, "masks", name[:-4] + ".png"), mask)
        cv2.imwrite(os.path.join(out, "colmap_masks", name + ".png"), mask)
        frames.append({"name": name, "frame": i, "t": round(i / fps, 2), "sharp": round(float(sharp[i]), 1),
                       "people": len(boxes), "masked": round(share, 3)})
    cap.release()
    json.dump({"settings": settings, "video_fps": fps, "size": [w, h], "frames": frames,
               "dropped_people": dropped, "with_people": with_people}, open(man_path, "w"), indent=1)
    with open(os.path.join(out, "log.txt"), "a") as lg:
        lg.write("%s select %d frames (%d with people masked, %d dropped) from %s\n" % (
            time.strftime("%Y-%m-%d %H:%M"), n, with_people, dropped, os.path.basename(a.video)))
    print("kept %d, people masked in %d, dropped %d, %.0f s" % (n, with_people, dropped, time.time() - t0))
    if a.sheet and frames:
        tiles = []
        for f in frames[:: max(1, len(frames) // 24)][:24]:
            im = cv2.imread(os.path.join(out, "images", f["name"]))
            m = cv2.imread(os.path.join(out, "masks", f["name"][:-4] + ".png"), 0)
            im[m == 0] = (im[m == 0] * 0.25).astype(np.uint8)
            tiles.append(cv2.resize(im, (320, int(320 * im.shape[0] / im.shape[1]))))
        th = max(t.shape[0] for t in tiles)
        tiles = [cv2.copyMakeBorder(t, 0, th - t.shape[0], 0, 0, cv2.BORDER_CONSTANT) for t in tiles]
        while len(tiles) % 6:
            tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[k:k + 6]) for k in range(0, len(tiles), 6)]
        cv2.imwrite(a.sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])


if __name__ == "__main__":
    main()
