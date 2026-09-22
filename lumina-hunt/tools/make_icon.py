"""アプリアイコン（1024px）とWeb用アイコンを生成する。

    python3 tools/make_icon.py

生成物:
    public/icon-1024.png  … App Store Connect 提出用（アルファなし・角丸なし）
    public/icon-512.png   … PWA / ファビコン用
"""

from __future__ import annotations

import math
import pathlib

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = 1024
BG_OUTER = (13, 16, 23)
BG_INNER = (34, 44, 62)
ACCENT = (127, 212, 193)
ACCENT_DEEP = (60, 107, 98)
GOLD = (232, 194, 106)

OUT = pathlib.Path(__file__).resolve().parent.parent / "public"


def radial_background(size: int) -> Image.Image:
    """中心が明るい放射グラデーション。"""
    img = Image.new("RGB", (size, size), BG_OUTER)
    px = img.load()
    assert px is not None
    cx = cy = size / 2
    max_d = math.hypot(cx, cy)
    for y in range(size):
        for x in range(size):
            t = min(1.0, math.hypot(x - cx, y - cy) / max_d)
            # 中心付近を持ち上げ、外縁を沈ませる
            k = (1.0 - t) ** 2.2
            px[x, y] = tuple(
                int(BG_OUTER[i] + (BG_INNER[i] - BG_OUTER[i]) * k) for i in range(3)
            )
    return img


def glow(size: int, center: tuple[float, float], radius: float, color: tuple[int, int, int], blur: float) -> Image.Image:
    layer = Image.new("RGB", (size, size), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = center
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color)
    return layer.filter(ImageFilter.GaussianBlur(blur))


def build() -> Image.Image:
    img = radial_background(SIZE)
    cx = cy = SIZE / 2

    # 中央の光（ランタン）
    # 加算合成。背景の紺を潰さずに光だけを足す
    img = ImageChops.add(img, glow(SIZE, (cx, cy), SIZE * 0.17, ACCENT_DEEP, SIZE * 0.09))
    img = ImageChops.add(img, glow(SIZE, (cx, cy), SIZE * 0.08, ACCENT, SIZE * 0.05))

    d = ImageDraw.Draw(img, "RGBA")

    # 光の芯
    core = SIZE * 0.052
    d.ellipse([cx - core, cy - core, cx + core, cy + core], fill=(*ACCENT, 255))

    # 外側の環（途切れた円＝踏み分けた軌跡）
    ring = SIZE * 0.30
    width = int(SIZE * 0.022)
    for start, end in ((-108, 48), (72, 198), (216, 258)):
        d.arc(
            [cx - ring, cy - ring, cx + ring, cy + ring],
            start=start,
            end=end,
            fill=(*ACCENT, 210),
            width=width,
        )

    # 内側の細い環
    ring2 = SIZE * 0.185
    d.arc(
        [cx - ring2, cy - ring2, cx + ring2, cy + ring2],
        start=140,
        end=400,
        fill=(*ACCENT_DEEP, 255),
        width=int(SIZE * 0.012),
    )

    # 進む方向を示す三つの印
    mark = SIZE * 0.028
    for i, angle in enumerate((-72, -90, -108)):
        rad = math.radians(angle)
        r = ring + SIZE * 0.075
        mx, my = cx + math.cos(rad) * r, cy + math.sin(rad) * r
        size_i = mark * (1.0 - i * 0.18)
        d.ellipse([mx - size_i, my - size_i, mx + size_i, my + size_i], fill=(*GOLD, 235))

    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    icon = build()
    # App Store 提出用はアルファチャンネル不可
    icon.convert("RGB").save(OUT / "icon-1024.png", format="PNG")
    icon.resize((512, 512), Image.LANCZOS).convert("RGB").save(OUT / "icon-512.png", format="PNG")
    icon.resize((180, 180), Image.LANCZOS).convert("RGB").save(OUT / "apple-touch-icon.png", format="PNG")
    print("wrote", OUT / "icon-1024.png")


if __name__ == "__main__":
    main()
