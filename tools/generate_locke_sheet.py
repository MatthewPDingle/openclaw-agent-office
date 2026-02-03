#!/usr/bin/env python3
"""Generate a 16x24 sprite sheet for a Locke-inspired office "field agent".

- Original pixel art (inspired-by style cues; not copied).
- Output sheet layout: rows = directions, cols = frames.
  directions: front, left, right
  frames: idle, step1, step2

Outputs:
- agent-office/assets/avatars/locke.png (idle/front)
- agent-office/assets/avatars/locke-sheet.png (3x3 sheet)

Requires Pillow.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

W, H = 16, 24
DIRS = ["front", "left", "right"]
FRAMES = ["idle", "step1", "step2"]

PAL = {
    "o": (0x1E, 0x23, 0x2B, 255),         # outline
    "sh": (0x2B, 0x32, 0x40, 255),        # deep shadow
    "sl": (0x1C, 0x26, 0x3C, 255),        # slate
    "mid": (0x3B, 0x3F, 0x46, 255),       # neutral dark
    "skin": (0xF2, 0xC7, 0xA8, 255),
    "skin2": (0xDD, 0xA4, 0x87, 255),
    "shirt": (0xE9, 0xED, 0xF2, 255),
    "vest": (0x6A, 0x6F, 0x78, 255),
    "hair": (0x3A, 0x2A, 0x22, 255),
    "hair2": (0x5A, 0x43, 0x36, 255),
    "band": (0xB6, 0x40, 0x44, 255),     # bandana/scarf
    "shoe": (0x0F, 0x14, 0x23, 255),
    "none": (0, 0, 0, 0),
}


def blank():
    return Image.new("RGBA", (W, H), PAL["none"])


def p(im, x, y, k):
    if 0 <= x < W and 0 <= y < H:
        im.putpixel((x, y), PAL[k])


def fill(im, x0, y0, x1, y1, k):
    for y in range(y0, y1):
        for x in range(x0, x1):
            p(im, x, y, k)


def edge_outline(im):
    src = im.load()
    out = im.copy()
    dst = out.load()

    def opaque(x, y):
        return 0 <= x < W and 0 <= y < H and src[x, y][3] > 0

    for y in range(H):
        for x in range(W):
            if not opaque(x, y):
                continue
            left = opaque(x - 1, y)
            right = opaque(x + 1, y)
            up = opaque(x, y - 1)
            down = opaque(x, y + 1)
            if left and right and up and down:
                continue
            # shadow-side outline: right/bottom
            if (not right) or (not down):
                dst[x, y] = PAL["o"]
            # lit-side soft edge: left/top
            elif (not left) or (not up):
                dst[x, y] = PAL["sh"]

    return out


def draw_locke(direction: str, frame: str) -> Image.Image:
    im = blank()

    # --- head/hair silhouette ---
    # base hair mass
    fill(im, 5, 2, 11, 5, "hair")
    fill(im, 5, 5, 11, 9, "hair")
    # spiky tuft
    p(im, 6, 1, "hair"); p(im, 8, 1, "hair"); p(im, 10, 1, "hair")
    # highlight streak
    p(im, 9, 3, "hair2"); p(im, 10, 4, "hair2")

    # bandana across forehead (signature)
    fill(im, 5, 4, 11, 5, "band")

    # face
    fill(im, 6, 5, 10, 8, "skin")
    p(im, 9, 6, "skin2")

    # eyes
    p(im, 7, 6, "shoe")
    p(im, 9, 6, "shoe")

    # scarf triangle (neck)
    fill(im, 6, 9, 10, 10, "band")
    p(im, 7, 10, "band"); p(im, 8, 10, "band"); p(im, 9, 10, "band")

    # --- torso (shirt + vest) ---
    fill(im, 5, 10, 11, 17, "shirt")
    # vest sides
    fill(im, 5, 11, 7, 17, "vest")
    fill(im, 9, 11, 11, 17, "vest")
    # vest shadow side
    fill(im, 10, 11, 11, 17, "mid")

    # arms
    fill(im, 4, 11, 5, 15, "shirt")
    fill(im, 11, 11, 12, 15, "mid")

    # small shoulder strap hint
    p(im, 5, 12, "mid")
    p(im, 6, 13, "mid")

    # --- legs / walk frames ---
    # base legs positions
    if frame == "idle":
        fill(im, 6, 17, 8, 22, "sh")
        fill(im, 9, 17, 11, 22, "sh")
    elif frame == "step1":
        fill(im, 6, 17, 8, 22, "sh")
        fill(im, 9, 18, 11, 22, "sh")
        p(im, 9, 17, "sh")
    else:  # step2
        fill(im, 6, 18, 8, 22, "sh")
        p(im, 6, 17, "sh")
        fill(im, 9, 17, 11, 22, "sh")

    # shoes
    fill(im, 5, 22, 8, 24, "shoe")
    fill(im, 8, 22, 11, 24, "shoe")

    # direction adjustments (simple: profile compress + face offset)
    if direction == "left":
        # shift face details left a bit
        # erase right eye and move eyes
        p(im, 9, 6, "skin2")
        p(im, 9, 6, "skin2")
        # make nose/cheek
        p(im, 6, 6, "skin2")
        # hair fall
        fill(im, 4, 5, 5, 9, "hair")
        p(im, 4, 4, "band")
    elif direction == "right":
        fill(im, 11, 5, 12, 9, "hair")
        p(im, 11, 4, "band")
        p(im, 9, 6, "skin2")

    return edge_outline(im)


def main():
    base = Path(__file__).resolve().parent.parent
    outdir = base / "assets" / "avatars"
    outdir.mkdir(parents=True, exist_ok=True)

    sheet = Image.new("RGBA", (W * len(FRAMES), H * len(DIRS)), (0, 0, 0, 0))

    for r, d in enumerate(DIRS):
        for c, f in enumerate(FRAMES):
            frame = draw_locke(d, f)
            sheet.paste(frame, (c * W, r * H))

    sheet_path = outdir / "locke-sheet.png"
    sheet.save(sheet_path)

    # Export default avatar
    idle_front = draw_locke("front", "idle")
    idle_front.save(outdir / "locke.png")


if __name__ == "__main__":
    main()
