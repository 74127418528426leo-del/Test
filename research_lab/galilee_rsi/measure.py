"""Frozen CPU regression measures for three specific Starfall fixtures. No frame editing."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
cv.setRNGSeed(7)
ROOT = Path("research_lab/starfall60")
# Indexed by original V4.3 take, crop, initial head centres and action region.
SHOTS = {
    "Compass": (3, 6, (640, 700), [(.33, .32), (.67, .21)], (.12, .10, .86, .74)),
    "Boat": (7, 10, (448, 672), [(.44, .37), (.13, .56)], (.02, .28, .79, .91)),
    "Embrace": (1, 19, (640, 700), [(.36, .31), (.55, .22)], (.13, .10, .83, .82)),
}


def source(scene):
    _, i, dims, _, _ = SHOTS[scene]
    raw = base64.b64decode((ROOT / f"ref{i:02}.jpg.b64").read_bytes(), validate=True)
    im = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_COLOR)
    return cv.resize(im, dims, interpolation=cv.INTER_LANCZOS4)


def load(scene, path):
    cap = cv.VideoCapture(str(path))
    frames = []
    if abs(cap.get(cv.CAP_PROP_FPS) - 11) > .001:
        raise ValueError("Wrong native frame rate")
    while True:
        ok, im = cap.read()
        if not ok:
            break
        if len(frames) >= 33 or im.shape[:2][::-1] != SHOTS[scene][2]:
            raise ValueError("Unexpected native format")
        frames.append(im)
    cap.release()
    if len(frames) != 33:
        raise ValueError("Incomplete decode")
    return frames


def detail(gray):
    # Edge acutance relative to the same edges after a small low-pass filter.
    def energy(im):
        return np.percentile(cv.magnitude(cv.Sobel(im, cv.CV_32F, 1, 0),
                                          cv.Sobel(im, cv.CV_32F, 0, 1)), 97)
    return float(energy(gray) / (energy(cv.GaussianBlur(gray, (9, 9), 1.55)) + 1e-6))


def percent(value, bad, good):
    return float(100 * np.clip((value - bad) / (good - bad), 0, 1))


def box(im, coords):
    h, w = im.shape[:2]
    x, y, r, b = np.rint(np.array(coords) * [w, h, w, h]).astype(int)
    return im[y:b, x:r]


def follow(a, b, heads, radius):
    # Track independent patches. A lost patch stays lost, never substitute another face.
    centers, quality = [], []
    for center in heads:
        if center is None:
            centers.append(None)
            quality.append(0.)
            continue
        mask = np.zeros_like(a)
        cv.circle(mask, tuple(np.rint(center).astype(int)), radius, 255, -1)
        p = cv.goodFeaturesToTrack(a, 45, .017, 3, mask=mask)
        new, score = None, 0.
        if p is not None and len(p) >= 6:
            q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, p, None, winSize=(15, 15), maxLevel=3)
            back, ok2, _ = cv.calcOpticalFlowPyrLK(b, a, q, None, winSize=(15, 15), maxLevel=3)
            valid = (ok * ok2).ravel().astype(bool) & (np.linalg.norm(back - p, axis=2).ravel() < 1.2)
            if valid.sum() >= 5:
                M, inliers = cv.estimateAffinePartial2D(p[valid], q[valid], ransacReprojThreshold=1.9)
                if M is not None and .80 < np.linalg.norm(M[0, :2]) < 1.23:
                    point = M @ np.r_[center, 1.]
                    if np.all(point >= 0) and np.all(point < a.shape[::-1]):
                        new = point
                        score = float(inliers.sum() / len(p))
        centers.append(new)
        quality.append(score)
    return centers, quality


def line_error(gray, warp, region):
    # Straight edge fragments should not buckle in the next frame under rigid motion.
    lines = cv.HoughLinesP(cv.Canny(gray, 60, 140), 1, np.pi/180, 26,
                           minLineLength=34, maxLineGap=3)
    if lines is None:
        return []
    h, w = gray.shape
    xy = lines[:100, 0].reshape(-1, 2, 2)
    mid = xy.mean(axis=1) / [w, h]
    use = ((mid >= region[:2]) & (mid <= region[2:])).all(axis=1)
    xy = xy[use]
    if not len(xy):
        return []
    t = np.linspace(0, 1, 17)[None, :, None]
    q = np.rint(xy[:, :1] * (1 - t) + xy[:, 1:] * t).astype(int)
    # Distance of warped samples to their own best-fit line.
    points = warp[q[:, :, 1], q[:, :, 0]]
    residual = np.linalg.svd(points - points.mean(axis=1, keepdims=True),
                             compute_uv=False)[:, 1] / np.sqrt(17)
    return residual.tolist()


def evaluate(scene, frames):
    cv.setRNGSeed(7)
    _, _, (W, H), initial, region = SHOTS[scene]
    ref = source(scene)
    gray = [cv.cvtColor(f, cv.COLOR_BGR2GRAY) for f in frames]
    unique = len({hashlib.sha256(g).digest() for g in gray})
    sharp = [detail(g) for g in gray]
    normal = detail(cv.cvtColor(ref, cv.COLOR_BGR2GRAY))
    h, w = round(288 * H / W), 288
    small = [cv.resize(g, (w, h), interpolation=cv.INTER_AREA) for g in gray]
    heads = np.array(initial) * [w, h]
    y, x = np.mgrid[:h, :w].astype(np.float32)
    coords = np.dstack([x, y])
    edges = (x < w * .13) | (x > w * .87) | (y < h * .15) | (y > h * .93)
    samples = edges & ((x % 6 == 0) & (y % 6 == 0))
    tracks, movement, texture, errors, flow_steps, deltas, water = [], [], [], [], [], [], []
    bends = []
    for a, b in zip(small, small[1:]):
        heads, hits = follow(a, b, heads, 20 if scene != "Boat" else 15)
        tracks.append(hits)
        flow = cv.calcOpticalFlowFarneback(a, b, None, .5, 4, 19, 3, 5, 1.2, 0)
        warp = coords + flow
        bends.extend(line_error(a, warp, region))
        M, _ = cv.estimateAffinePartial2D(coords[samples], warp[samples], ransacReprojThreshold=1.4)
        camera = cv.transform(coords, M) if M is not None else coords
        residual = warp - camera
        mag = np.linalg.norm(residual, axis=2)
        motion = box(mag, region)
        movement.append(np.percentile(motion, 80))
        texture.append(np.mean(motion > .85))
        flow_steps.append(box(residual, region)[::5, ::5])
        if scene == "Boat":
            water.append(np.percentile(box(mag, (.72, .30, .98, .80)), 80))
        pred = cv.remap(b, warp, None, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT)
        errors.append(np.mean(box(cv.absdiff(a, pred), region)))
        deltas.append(float(cv.absdiff(a, b).mean()))
    # Distinct checks for actual movement and stable timing. Penalize both freezes and cuts.
    acc = np.linalg.norm(np.diff(np.stack(flow_steps), axis=0), axis=-1)
    jerk = float(np.percentile(np.mean(acc, axis=(1, 2)), 90) / (1 + np.mean(movement)))
    high_error = float(np.percentile(errors, 90))
    face = float(np.mean(np.mean(tracks, axis=0)))  # both tracks count, including lost frames
    sharpness = float(np.percentile(sharp, 20) / normal)
    avg_motion = float(np.mean(np.minimum(movement, 6)))
    active = float(np.mean(np.array(texture) >= .12))
    underwater = float(np.mean(np.minimum(water, 5))) if water else None
    ref_error = float(cv.absdiff(ref, frames[0]).mean())
    # Appearance distribution over each shot, tolerant of moving subjects.
    def hist(im):
        return cv.normalize(cv.calcHist([im], [0, 1, 2], None, [8]*3, [0, 256]*3),
                            None, 1., 0., cv.NORM_L1)
    target = hist(ref)
    drift = float(np.percentile([cv.compareHist(target, hist(f), cv.HISTCMP_BHATTACHARYYA)
                                 for f in frames], 85))
    bend = float(np.percentile(bends, 90)) if len(bends) >= 20 else 3.
    metrics = {
        "Line stability": percent(bend, 1.9, .12),
        "Detail": min(percent(sharpness, .70, .99), percent(sharpness, 1.40, 1.12)),
        "Head tracks": percent(face, .32, .965),
        "Motion": min(percent(avg_motion, .22, 2.25), percent(avg_motion, 6, 4.3),
                      percent(active, .12, .82)),
        "Continuity": percent(high_error, 19., 3.),
        "Timing": percent(jerk, 1.1, .17),
        "Palette": percent(drift, .61, .12),
    }
    if water:
        metrics["Water motion"] = percent(underwater, .10, 1.4)
    flags = []
    if unique != 33 or min(deltas) < .32:
        flags.append("repeat or freeze")
    if avg_motion < .65 or active < .32:
        flags.append("weak local action")
    if max(deltas) > 45 or high_error > 22:
        flags.append("cut or severe discontinuity")
    if ref_error > 21:
        flags.append("first frame mismatch")
    if sharpness < .78:
        flags.append("blur")
    if face < .32:
        flags.append("lost head regions")
    if water and underwater < .22:
        flags.append("weak water motion")
    raw = dict(bend_px=bend, detail_ratio=sharpness, track_fraction=face, local_px=avg_motion, active=active,
               warp_mae=high_error, jerk=jerk, color_distance=drift, first_mae=ref_error,
               min_change=min(deltas), max_change=max(deltas))
    if water:
        raw["water_px"] = underwater
    scores = {k: round(v, 3) for k, v in metrics.items()}
    return dict(score=round(float(np.mean(list(scores.values()))), 3), metrics=scores,
                flags=flags, unique=unique, raw={k: round(v, 5) for k, v in raw.items()})


def measure(scene, path):
    record = evaluate(scene, load(scene, path))
    record.update(scene=scene, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    records = {s: measure(s, args.directory / str(info[0]) / "native.mp4")
               for s, info in SHOTS.items()}
    args.out.write_text(json.dumps(records, indent=2) + "\n")
