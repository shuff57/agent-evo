#!/usr/bin/env python3
"""Before/after comparison in the owner's house style.

Side by side: BEFORE on the left with numbered red boxes, AFTER on the right with the same
numbered boxes in blue, a light wash over every area that changed (red on before, blue on after),
and a legend strip underneath.

Usage:
    python3 compare.py before.png after.png out.png [--threshold 24] [--min-area 120] [--gap 18]
                       [--boxes boxes.json] [--title "Phase A, round 2"]

--boxes takes a JSON list of {"box": [x1, y1, x2, y2], "label": "..."} in image pixels. Use it to
mark the changes you mean to show. A box may add "after": [x1, y1, x2, y2] when the thing moved, so
the blue box sits where it is now instead of where it was. Without --boxes, boxes are found from the pixel difference. Labels
are listed in the legend by number.
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RED = (220, 38, 38)
BLUE = (37, 99, 235)
INK = (24, 24, 27)
PAPER = (250, 250, 250)


def font(size, bold=False):
    names = (["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["NotoSans-Regular.ttf", "DejaVuSans.ttf"])
    for name in names:
        for d in ("/usr/share/fonts/google-noto/", "/usr/share/fonts/dejavu-sans-fonts/", "/usr/share/fonts/truetype/dejavu/", ""):
            try:
                return ImageFont.truetype(d + name, size)
            except OSError:
                pass
    return ImageFont.load_default()


def changed_mask(a, b, threshold):
    w, h = min(a.width, b.width), min(a.height, b.height)
    pa = np.asarray(a.convert("RGB").crop((0, 0, w, h)), dtype=np.int16)
    pb = np.asarray(b.convert("RGB").crop((0, 0, w, h)), dtype=np.int16)
    return np.abs(pa - pb).max(axis=2) > threshold


def grow(mask, k):
    """The mask spread by k px in every direction (a square dilation)."""
    h, w = mask.shape
    padded = np.pad(mask, k)
    out = np.zeros_like(mask)
    step = max(1, k // 3)
    for dy in range(-k, k + 1, step):
        for dx in range(-k, k + 1, step):
            out |= padded[k + dy : k + dy + h, k + dx : k + dx + w]
    return out


def wash_region(mask):
    """Changed areas as solid patches. A per-pixel wash traces the letters of whichever side has
    text there, so each screenshot shows the other one's words as a ghost; patches show where
    something changed without drawing what."""
    return grow(mask, 6)


def find_boxes(mask, min_area, gap):
    """Connected regions of changed pixels, merged when closer than `gap` px."""
    h, w = mask.shape
    # Dilate by `gap` so nearby changes join into one region.
    k = max(1, gap // 2)
    padded = np.pad(mask, k)
    grown = np.zeros_like(mask)
    for dy in range(-k, k + 1, max(1, k // 2)):
        for dx in range(-k, k + 1, max(1, k // 2)):
            grown |= padded[k + dy : k + dy + h, k + dx : k + dx + w]
    seen = np.zeros_like(grown)
    boxes = []
    ys, xs = np.nonzero(grown)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        x1 = x2 = x0
        y1 = y2 = y0
        while stack:
            y, x = stack.pop()
            x1, x2, y1, y2 = min(x1, x), max(x2, x), min(y1, y), max(y2, y)
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and grown[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if mask[y1:y2 + 1, x1:x2 + 1].sum() >= min_area:
            boxes.append([int(x1), int(y1), int(x2), int(y2)])
    boxes.sort(key=lambda b: (b[1] // 40, b[0]))
    return [{"box": b, "label": ""} for b in boxes]


def wash(img, mask, colour, alpha=0.38):
    px = np.asarray(img.convert("RGB"), dtype=np.float32).copy()
    m = np.zeros(px.shape[:2], dtype=bool)
    m[: mask.shape[0], : mask.shape[1]] = mask
    px[m] = px[m] * (1 - alpha) + np.array(colour, dtype=np.float32) * alpha
    return Image.fromarray(px.astype(np.uint8))


def draw_boxes(draw, boxes, ox, oy, colour, f, key="box"):
    for i, b in enumerate(boxes, 1):
        x1, y1, x2, y2 = b.get(key) or b["box"]
        draw.rectangle([ox + x1 - 3, oy + y1 - 3, ox + x2 + 3, oy + y2 + 3], outline=colour, width=3)
        r = 13
        cx, cy = ox + x1 - 3, oy + y1 - 3
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=(255, 255, 255), width=2)
        draw.text((cx, cy), str(i), fill=(255, 255, 255), font=f, anchor="mm")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("before")
    p.add_argument("after")
    p.add_argument("out")
    p.add_argument("--threshold", type=int, default=24)
    p.add_argument("--min-area", type=int, default=120)
    p.add_argument("--gap", type=int, default=18)
    p.add_argument("--boxes")
    p.add_argument("--title", default="")
    a = p.parse_args()

    before, after = Image.open(a.before).convert("RGB"), Image.open(a.after).convert("RGB")
    mask = changed_mask(before, after, a.threshold)
    patches = wash_region(mask)
    if a.boxes:
        with open(a.boxes) as fh:
            boxes = json.load(fh)
    else:
        boxes = find_boxes(mask, a.min_area, a.gap)

    pad, head = 24, 56
    lines = [f"{i}. {b['label']}" for i, b in enumerate(boxes, 1) if b.get("label")]
    legend_h = 70 + 26 * len(lines)
    W = before.width + after.width + pad * 3
    H = head + max(before.height, after.height) + pad + legend_h
    canvas = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(canvas)
    big, small, num = font(22, True), font(17), font(15, True)

    lx, rx, top = pad, pad * 2 + before.width, head
    canvas.paste(wash(before, patches, RED, 0.16), (lx, top))
    canvas.paste(wash(after, patches, BLUE, 0.16), (rx, top))
    d.rectangle([lx - 1, top - 1, lx + before.width, top + before.height], outline=(200, 200, 205))
    d.rectangle([rx - 1, top - 1, rx + after.width, top + after.height], outline=(200, 200, 205))
    d.text((lx, 16), "BEFORE" + (f"  ·  {a.title}" if a.title else ""), fill=RED, font=big)
    d.text((rx, 16), f"AFTER  ·  {len(boxes)} change(s)", fill=BLUE, font=big)
    draw_boxes(d, boxes, lx, top, RED, num)
    draw_boxes(d, boxes, rx, top, BLUE, num, key="after")

    y = top + max(before.height, after.height) + pad
    d.rectangle([lx, y + 6, lx + 18, y + 24], fill=RED)
    d.text((lx + 26, y + 4), "Red box / wash: before", fill=INK, font=small)
    d.rectangle([lx + 260, y + 6, lx + 278, y + 24], fill=BLUE)
    d.text((lx + 286, y + 4), "Blue box / wash: after", fill=INK, font=small)
    d.text((lx + 520, y + 4), "Wash = areas that changed. Numbers match across both sides.", fill=INK, font=small)
    for i, line in enumerate(lines):
        d.text((lx, y + 40 + 26 * i), line, fill=INK, font=small)

    canvas.save(a.out)
    print(f"{a.out}: {len(boxes)} region(s), {int(mask.sum())} changed px")
    return 0


if __name__ == "__main__":
    sys.exit(main())
