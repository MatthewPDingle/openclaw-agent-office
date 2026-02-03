#!/usr/bin/env python3
"""Generate 16x24 pixel avatars (idle frame) in an FFVI-inspired chibi style.

These are *inspired-by* style cues (hair silhouette + outfit block + prop) and are
not copied from game sprites.

Requires Pillow. Recommended to run via:
  source /home/therealpananon/openclaw/workspace/.venv-pixel/bin/activate

Output: agent-office/assets/avatars/*.png
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

W, H = 16, 24

# A small modern-office-friendly palette (aligned with our house palette).
# Avoid pure black/white so sprites sit in the same lighting as the room.
PAL = {
    "outline": (0x1E, 0x23, 0x2B),       # dark cool gray (not pure black)
    "shadow": (0x2B, 0x32, 0x40),        # deep shadow ramp
    "slate": (0x1C, 0x26, 0x3C),
    "slate_hi": (0x3B, 0x46, 0x60),
    "shirt": (0xE9, 0xED, 0xF2),
    "shirt_sh": (0xD8, 0xD2, 0xC3),
    "skin1": (0xF2, 0xC7, 0xA8),
    "skin2": (0xDD, 0xA4, 0x87),
    "skin3": (0xB7, 0x7A, 0x63),
    "blk": (0x0F, 0x14, 0x23),
    "mid": (0x6A, 0x6F, 0x78),
    "mid_sh": (0x3B, 0x3F, 0x46),
    "crimson": (0xB6, 0x40, 0x44),
    "royal": (0x3C, 0x5F, 0xAE),
    "teal": (0x2F, 0x8C, 0x8B),
    "mint": (0x4C, 0xBA, 0xA3),
    "gold": (0xC9, 0xA2, 0x4A),
    "blond": (0xC7, 0xA3, 0x4A),
    "blond_hi": (0xE3, 0xCC, 0x7A),
    "brown": (0x3A, 0x2A, 0x22),
    "brown_hi": (0x5A, 0x43, 0x36),
    "silver": (0xAE, 0xB7, 0xC2),
    "silver_sh": (0x7A, 0x85, 0x94),
    "violet": (0x6B, 0x4A, 0xAE),
    "green": (0x3D, 0x8B, 0x4A),
}


def img():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def px(im, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        im.putpixel((x, y), c)


def rect(im, x0, y0, x1, y1, c):
    for y in range(y0, y1):
        for x in range(x0, x1):
            px(im, x, y, c)


def outline_box(im, x0, y0, x1, y1, c):
    for x in range(x0, x1):
        px(im, x, y0, c)
        px(im, x, y1 - 1, c)
    for y in range(y0, y1):
        px(im, x0, y, c)
        px(im, x1 - 1, y, c)


@dataclass
class Spec:
    key: str
    hair_base: str
    hair_hi: str | None
    outfit: str
    accent: str
    prop: str  # scarf|pin|clipboard|mask|card|beret|staff|none


SPECS = [
    Spec("terra", "mint", None, "shirt", "teal", "clip"),
    Spec("locke", "brown", "brown_hi", "mid", "crimson", "scarf"),
    Spec("celes", "blond", "blond_hi", "slate", "gold", "badge"),
    Spec("edgar", "blond", "blond_hi", "shirt", "gold", "pin"),
    Spec("sabin", "blond", None, "mid", "green", "wrap"),
    Spec("cyan", "slate", None, "slate", "gold", "mustache"),
    Spec("shadow", "blk", None, "slate", "mid", "mask"),
    Spec("setzer", "silver", "silver_sh", "blk", "shirt", "card"),
    Spec("relm", "brown", None, "shirt", "violet", "beret"),
    Spec("strago", "silver", "silver_sh", "mid", "shirt", "glasses"),
    # originals
    Spec("kappa", "slate", None, "mid", "mint", "lanyard"),
    Spec("oni", "brown", "brown_hi", "blk", "crimson", "mug"),
]


def draw(spec: Spec) -> Image.Image:
    im = img()
    o = PAL["outline"]

    hair = PAL[spec.hair_base]
    hair_hi = PAL[spec.hair_hi] if spec.hair_hi else PAL.get("slate_hi")
    outfit = PAL[spec.outfit]
    # pick a sensible shadow tone for outfits
    outfit_sh = PAL["shirt_sh"] if spec.outfit == "shirt" else (PAL["mid_sh"] if spec.outfit == "mid" else PAL["shadow"])
    accent = PAL[spec.accent]

    # --- silhouette scaffold (strong head/torso/legs read) ---
    # head + hair mass
    rect(im, 5, 2, 11, 9, hair)

    # hair silhouette per character
    if spec.key == "terra":
        # long hair + ponytail suggestion
        rect(im, 4, 4, 5, 12, hair)
        rect(im, 11, 4, 12, 12, hair)
        rect(im, 6, 9, 10, 12, hair)
        rect(im, 9, 10, 12, 14, hair)  # ponytail bump right
        # highlight streak
        rect(im, 6, 3, 7, 8, hair_hi)
    elif spec.key == "locke":
        # messy hair + bandana
        rect(im, 5, 2, 11, 4, hair)
        px(im, 6, 1, hair); px(im, 8, 1, hair); px(im, 10, 1, hair)
        rect(im, 5, 4, 11, 5, accent)  # bandana stripe
    elif spec.key == "celes":
        # blond bob + angled lock
        rect(im, 4, 4, 12, 8, hair)
        rect(im, 5, 8, 11, 10, hair)
        px(im, 11, 6, hair_hi)
    elif spec.key == "edgar":
        # swept hair + coat vibe
        rect(im, 5, 2, 11, 4, hair)
        rect(im, 6, 4, 10, 5, hair)
        px(im, 10, 1, hair_hi)
    elif spec.key == "sabin":
        # broader hair crown + wider shoulders
        rect(im, 4, 2, 12, 4, hair)
        px(im, 5, 1, hair); px(im, 8, 1, hair); px(im, 11, 1, hair)
    elif spec.key == "cyan":
        # topknot + older vibe
        rect(im, 7, 0, 9, 2, hair)
        rect(im, 5, 2, 11, 3, hair)
    elif spec.key == "shadow":
        # hood dominates
        rect(im, 4, 1, 12, 10, hair)
        rect(im, 6, 9, 10, 11, hair)
    elif spec.key == "setzer":
        # slick + collar
        rect(im, 5, 2, 11, 3, hair)
        rect(im, 6, 3, 10, 4, hair)
    elif spec.key == "relm":
        # neat hair, beret later
        rect(im, 5, 2, 11, 8, hair)
    elif spec.key == "strago":
        # bushy eyebrows + beard later
        rect(im, 5, 2, 11, 7, hair)

    # face
    rect(im, 6, 5, 10, 8, PAL["skin1"])
    # skin shadow (right side)
    px(im, 9, 6, PAL["skin2"])
    px(im, 9, 7, PAL["skin2"])

    # eyes (y=6)
    px(im, 7, 6, PAL["blk"])
    px(im, 9, 6, PAL["blk"])

    # torso (with simple shading)
    rect(im, 5, 10, 11, 17, outfit)
    rect(im, 10, 11, 11, 17, outfit_sh)  # shadow side strip
    # arms
    rect(im, 4, 11, 5, 15, outfit)
    rect(im, 11, 11, 12, 15, outfit_sh)

    # character-specific silhouette tweaks (coat/cape/shoulders)
    if spec.key in ("edgar", "celes", "setzer"):
        # long coat / cape hint
        rect(im, 4, 12, 5, 20, outfit)
        rect(im, 11, 12, 12, 20, outfit_sh)
    if spec.key == "sabin":
        # wider shoulders
        rect(im, 3, 11, 4, 14, outfit)
        rect(im, 12, 11, 13, 14, outfit_sh)
    if spec.key == "shadow":
        # scarf / collar
        rect(im, 5, 9, 11, 11, PAL["mid"]) 

    # legs
    rect(im, 6, 17, 8, 22, PAL["shadow"])
    rect(im, 9, 17, 11, 22, PAL["shadow"])
    # shoes
    rect(im, 5, 22, 8, 24, PAL["blk"])
    rect(im, 8, 22, 11, 24, PAL["blk"])

    # props / accessories (signature read)
    if spec.prop == "scarf":
        rect(im, 5, 9, 11, 11, accent)
        px(im, 6, 11, accent); px(im, 10, 11, accent)
    elif spec.prop in ("badge", "lanyard"):
        rect(im, 7, 12, 9, 14, accent)
        px(im, 8, 14, accent)
    elif spec.prop == "pin":
        px(im, 5, 12, accent)
        px(im, 6, 12, PAL["gold"])
    elif spec.prop == "wrap":
        rect(im, 4, 15, 5, 17, accent)
    elif spec.prop == "mustache":
        px(im, 7, 7, o); px(im, 8, 7, o); px(im, 9, 7, o)
    elif spec.prop == "mask":
        rect(im, 6, 6, 10, 8, PAL["mid"])
    elif spec.prop == "card":
        rect(im, 10, 12, 12, 15, PAL["shirt"])
        px(im, 11, 13, PAL["crimson"])
    elif spec.prop == "beret":
        rect(im, 4, 1, 12, 3, accent)
        rect(im, 5, 0, 11, 1, accent)
    elif spec.prop == "glasses":
        px(im, 6, 6, o); px(im, 7, 6, o)
        px(im, 9, 6, o); px(im, 10, 6, o)
        px(im, 8, 6, o)
    elif spec.prop == "mug":
        rect(im, 12, 14, 15, 17, PAL["shirt"])
        px(im, 15, 15, PAL["shirt"])
    elif spec.prop == "clip":
        px(im, 4, 5, PAL["gold"])

    # --- outline pass: keep it lighter/less "sticker" ---
    # Only apply dark outline on shadow-side edges (right/bottom). On lit edges, use shadow ramp.
    data = im.load()
    out = img()
    out.paste(im)
    outd = out.load()

    def is_opaque(x, y):
        return 0 <= x < W and 0 <= y < H and data[x, y][3] > 0

    for y in range(H):
        for x in range(W):
            if not is_opaque(x, y):
                continue
            # edge detection
            left = is_opaque(x - 1, y)
            right = is_opaque(x + 1, y)
            up = is_opaque(x, y - 1)
            down = is_opaque(x, y + 1)
            if left and right and up and down:
                continue
            # shadow-side outline
            if (not right) or (not down):
                outd[x, y] = o
            # lit-side soft edge
            elif (not left) or (not up):
                outd[x, y] = PAL["shadow"]

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=str(Path(__file__).resolve().parent.parent / "assets" / "avatars"))
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    for spec in SPECS:
        im = draw(spec)
        out = outdir / f"{spec.key}.png"
        im.save(out)


if __name__ == "__main__":
    main()
