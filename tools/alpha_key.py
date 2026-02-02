#!/usr/bin/env python3
import argparse
from collections import Counter, deque
from PIL import Image


def color_dist(c1, c2):
    return abs(c1[0] - c2[0]) + abs(c1[1] - c2[1]) + abs(c1[2] - c2[2])


def detect_bg_colors(img, margin_ratio=0.1, sample_step=8):
    w, h = img.size
    margin = max(4, int(min(w, h) * margin_ratio))
    counter = Counter()

    for y in range(0, h, sample_step):
        for x in range(0, w, sample_step):
            if x < margin or x >= w - margin or y < margin or y >= h - margin:
                r, g, b, _ = img.getpixel((x, y))
                counter[(r, g, b)] += 1

    common = [c for c, _ in counter.most_common(20)]
    if not common:
        return [(204, 204, 204), (230, 230, 230)]
    return common[:12]


def is_bg_color(c, bg_colors, th):
    return any(color_dist(c, bg) <= th for bg in bg_colors)


def trim_bbox(alpha, min_ratio=0.01, min_abs=6):
    w, h = alpha.size
    px = alpha.load()
    row_counts = [0] * h
    col_counts = [0] * w
    for y in range(h):
        for x in range(w):
            if px[x, y] > 0:
                row_counts[y] += 1
                col_counts[x] += 1

    row_min = max(min_abs, int(w * min_ratio))
    col_min = max(min_abs, int(h * min_ratio))

    ys = [i for i, c in enumerate(row_counts) if c >= row_min]
    xs = [i for i, c in enumerate(col_counts) if c >= col_min]
    if not xs or not ys:
        return None
    return (min(xs), min(ys), max(xs) + 1, max(ys) + 1)


def key_alpha(img, bg_colors, threshold=30):
    w, h = img.size
    px = img.load()
    alpha = Image.new("L", (w, h), 255)
    a = alpha.load()
    q = deque()

    # Seed with edges
    for x in range(w):
        q.append((x, 0))
        q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    visited = set()
    while q:
        x, y = q.popleft()
        if (x, y) in visited:
            continue
        visited.add((x, y))
        r, g, b, _ = px[x, y]
        if is_bg_color((r, g, b), bg_colors, threshold):
            a[x, y] = 0
            px[x, y] = (0, 0, 0, 0)
            if x > 0:
                q.append((x - 1, y))
            if x < w - 1:
                q.append((x + 1, y))
            if y > 0:
                q.append((x, y - 1))
            if y < h - 1:
                q.append((x, y + 1))

    # Second pass: remove any remaining background-ish pixels
    global_threshold = max(20, threshold // 2)
    for y in range(h):
        for x in range(w):
            if a[x, y] == 0:
                continue
            r, g, b, _ = px[x, y]
            if is_bg_color((r, g, b), bg_colors, global_threshold):
                a[x, y] = 0
                px[x, y] = (0, 0, 0, 0)

    img.putalpha(alpha)
    return img, alpha


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--threshold", type=int, default=30)
    parser.add_argument("--no-crop", action="store_true")
    args = parser.parse_args()

    img = Image.open(args.input).convert("RGBA")
    bg_colors = detect_bg_colors(img)
    img, alpha = key_alpha(img, bg_colors, threshold=args.threshold)

    if not args.no_crop:
        bbox = trim_bbox(alpha)
        if not bbox:
            bbox = alpha.getbbox()
        if bbox:
            img = img.crop(bbox)

    img.save(args.output)


if __name__ == "__main__":
    main()
