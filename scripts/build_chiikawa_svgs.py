#!/usr/bin/env python3
"""Build transparent sprites and animated stage SVGs from Nano Banana Chiikawa artwork."""

from __future__ import annotations

import argparse
import base64
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "chiikawa"
SPRITES_DIR = ASSETS_DIR / "sprites"

STAGE_META = {
    1: {
        "code": "LV.1",
        "title": "RESTING",
        "ko": "휴식 중",
        "accent": "#9b8ec4",
        "glow": "#9b8ec4",
        "fill_ratio": 0.86,
        "y_offset": 10,
    },
    2: {
        "code": "LV.2",
        "title": "WARMING UP",
        "ko": "워밍업",
        "accent": "#b89ce8",
        "glow": "#b89ce8",
        "fill_ratio": 0.78,
        "y_offset": 4,
    },
    3: {
        "code": "LV.3",
        "title": "FOCUSED",
        "ko": "집중 코딩",
        "accent": "#D08BF5",
        "glow": "#D08BF5",
        "fill_ratio": 0.84,
        "y_offset": 4,
    },
    4: {
        "code": "LV.4",
        "title": "OVERDRIVE",
        "ko": "풀파워 몰입",
        "accent": "#f082c8",
        "glow": "#D08BF5",
        "fill_ratio": 0.88,
        "y_offset": 2,
    },
    5: {
        "code": "LV.5",
        "title": "AWAKENED",
        "ko": "전설의 각성",
        "accent": "#ffd166",
        "glow": "#D08BF5",
        "fill_ratio": 0.72,
        "y_offset": 4,
    },
}


def remove_chroma_green(image: Image.Image) -> Image.Image:
    """Remove pure #00FF00 chroma-key background with smooth alpha & green-spill unmixing."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    max_rb = np.maximum(r, b)
    green_excess = g - max_rb

    # Pixels with strong green dominance are definitely background (none of the sprites use green).
    definite_bg = (green_excess > 45.0) & (g > 110.0)
    # Remove any isolated 1px speckles inside foreground just in case.
    definite_bg = ndimage.binary_opening(definite_bg, iterations=1) | (green_excess > 90.0)

    # Distance from background to identify the narrow anti-aliased fringe (<= 4px).
    dist_from_bg = ndimage.distance_transform_edt(~definite_bg)
    edge_band = (~definite_bg) & (dist_from_bg <= 3.5)

    alpha = np.where(definite_bg, 0.0, 1.0).astype(np.float32)

    # Smooth alpha transition only in the thin fringe adjacent to chroma-green background.
    # For anti-aliased blends of dark outline (#26202a) + green (#00ff00), green_excess tracks (1 - alpha).
    fringe_alpha = np.clip(1.0 - (green_excess - 8.0) / 52.0, 0.0, 1.0)
    alpha = np.where(edge_band & (green_excess > 8.0), fringe_alpha, alpha)

    # Color unmixing against pure green (0, 255, 0) in semi-transparent fringe pixels:
    # C = a * F + (1 - a) * (0, 255, 0)  =>  F_r = C_r / a, F_b = C_b / a, F_g = (C_g - 255*(1-a)) / a
    safe_a = np.maximum(alpha, 0.08)
    unmix_mask = edge_band & (alpha > 0.0) & (alpha < 0.999)
    r_out = np.where(unmix_mask, np.clip(r / safe_a, 0.0, 255.0), r)
    b_out = np.where(unmix_mask, np.clip(b / safe_a, 0.0, 255.0), b)
    g_unmixed = (g - 255.0 * (1.0 - alpha)) / safe_a
    # Also clamp residual green spill on edge pixels so green never exceeds max(R, B).
    g_out = np.where(unmix_mask, np.clip(np.minimum(g_unmixed, np.maximum(r_out, b_out)), 0.0, 255.0), g)
    # Despill any very faint green halo on the innermost edge pixel too.
    inner_despill = (dist_from_bg <= 4.5) & (green_excess > 4.0) & (~definite_bg)
    g_out = np.where(inner_despill, np.minimum(g_out, np.maximum(r_out, b_out)), g_out)

    # Zero out RGB for fully transparent pixels for better compression.
    transparent = alpha < 0.04
    alpha = np.where(transparent, 0.0, alpha)
    r_out = np.where(transparent, 0.0, r_out)
    g_out = np.where(transparent, 0.0, g_out)
    b_out = np.where(transparent, 0.0, b_out)

    rgba = np.stack([r_out, g_out, b_out, alpha * 255.0], axis=-1).round().astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def normalize_sprite(rgba: Image.Image, canvas_size: int = 320, fill_ratio: float = 0.82, y_offset: int = 0) -> Image.Image:
    """Tightly crop transparent bounds and center on a normalized square RGBA canvas."""
    arr = np.asarray(rgba)
    ys, xs = np.where(arr[..., 3] > 24)
    if len(xs) == 0:
        raise ValueError("Empty sprite after chroma-key removal")
    crop = rgba.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    target = int(round(canvas_size * fill_ratio))
    scale = min(target / crop.width, target / crop.height)
    new_w = max(1, int(round(crop.width * scale)))
    new_h = max(1, int(round(crop.height * scale)))
    resized = crop.resize((new_w, new_h), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    paste_x = (canvas_size - new_w) // 2
    paste_y = (canvas_size - new_h) // 2 + y_offset
    paste_y = max(0, min(canvas_size - new_h, paste_y))
    canvas.paste(resized, (paste_x, paste_y), resized)
    return canvas


def to_webp_data_uri(image: Image.Image, quality: int = 92) -> tuple[bytes, str]:
    buf = BytesIO()
    image.save(buf, format="WEBP", quality=quality, method=6)
    raw = buf.getvalue()
    return raw, "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")


def stage_effects_svg(stage: int) -> tuple[str, str, str]:
    """Return (back_layer_svg, sprite_anim_svg, front_layer_svg) in 180x180 coordinates."""
    if stage == 1:
        back = """
    <ellipse cx="90" cy="126" rx="54" ry="18" fill="#9b8ec4" opacity="0.16">
      <animate attributeName="opacity" values="0.10;0.20;0.10" dur="4.2s" repeatCount="indefinite"/>
      <animate attributeName="rx" values="52;56;52" dur="4.2s" repeatCount="indefinite"/>
    </ellipse>"""
        anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 0;0 2.5;0 0" dur="3.6s" repeatCount="indefinite"/>"""
        front = """
    <g fill="#D08BF5" font-family="'SF Mono',Menlo,Consolas,monospace" font-weight="700" opacity="0.85">
      <text x="136" y="42" font-size="11">z
        <animate attributeName="opacity" values="0;0.9;0" dur="3.4s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 8;6 -10" dur="3.4s" repeatCount="indefinite"/>
      </text>
      <text x="147" y="28" font-size="14">Z
        <animate attributeName="opacity" values="0;0.85;0" dur="3.4s" begin="1.1s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 10;8 -12" dur="3.4s" begin="1.1s" repeatCount="indefinite"/>
      </text>
    </g>"""
        return back, anim, front

    if stage == 2:
        back = """
    <circle cx="90" cy="96" r="56" fill="url(#chiikawaGlow2)" opacity="0.32">
      <animate attributeName="r" values="53;58;53" dur="3.4s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.24;0.38;0.24" dur="3.4s" repeatCount="indefinite"/>
    </circle>"""
        anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 1;0 -2.5;0 1" dur="2.8s" repeatCount="indefinite"/>"""
        front = """
    <g fill="#D08BF5">
      <path d="M142 38 L144 43 L149 45 L144 47 L142 52 L140 47 L135 45 L140 43 Z" opacity="0.8">
        <animate attributeName="opacity" values="0.2;0.95;0.2" dur="2.6s" repeatCount="indefinite"/>
      </path>
      <circle cx="38" cy="48" r="2.2" fill="#f3d9ff" opacity="0.7">
        <animate attributeName="opacity" values="0.15;0.85;0.15" dur="2.2s" begin="0.8s" repeatCount="indefinite"/>
      </circle>
    </g>"""
        return back, anim, front

    if stage == 3:
        back = """
    <circle cx="90" cy="94" r="60" fill="url(#chiikawaGlow3)" opacity="0.42">
      <animate attributeName="r" values="57;63;57" dur="2.4s" repeatCount="indefinite"/>
    </circle>"""
        anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 0;0 -2;0 0;0 -1.2;0 0" dur="1.4s" repeatCount="indefinite"/>"""
        front = """
    <g fill="#D08BF5">
      <path d="M32 38 L34.5 44 L40.5 46.5 L34.5 49 L32 55 L29.5 49 L23.5 46.5 L29.5 44 Z">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.8s" repeatCount="indefinite"/>
      </path>
      <path d="M150 66 L151.8 70.2 L156 72 L151.8 73.8 L150 78 L148.2 73.8 L144 72 L148.2 70.2 Z" fill="#f0c8ff">
        <animate attributeName="opacity" values="0.2;0.95;0.2" dur="1.6s" begin="0.6s" repeatCount="indefinite"/>
      </path>
      <circle cx="144" cy="36" r="2.2" fill="#ffd166">
        <animate attributeName="opacity" values="0.2;1;0.2" dur="1.5s" begin="0.3s" repeatCount="indefinite"/>
      </circle>
    </g>"""
        return back, anim, front

    if stage == 4:
        back = """
    <circle cx="90" cy="92" r="66" fill="url(#chiikawaGlow4)" opacity="0.55">
      <animate attributeName="r" values="61;70;61" dur="1.3s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.42;0.68;0.42" dur="1.3s" repeatCount="indefinite"/>
    </circle>
    <circle cx="90" cy="92" r="68" fill="none" stroke="#D08BF5" stroke-width="1.5" stroke-dasharray="10 12" opacity="0.45">
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="10s" repeatCount="indefinite"/>
    </circle>"""
        anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 1;-1.5 -3;1.5 -2;0 1" dur="1.0s" repeatCount="indefinite"/>"""
        front = """
    <g>
      <circle cx="28" cy="118" r="2.6" fill="#D08BF5">
        <animate attributeName="opacity" values="0;1;0" dur="1.2s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 12;-4 -18" dur="1.2s" repeatCount="indefinite"/>
      </circle>
      <circle cx="154" cy="112" r="2.8" fill="#ff7b89">
        <animate attributeName="opacity" values="0;1;0" dur="1.1s" begin="0.4s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 14;4 -22" dur="1.1s" begin="0.4s" repeatCount="indefinite"/>
      </circle>
      <path d="M148 26 L150.5 32 L156.5 34.5 L150.5 37 L148 43 L145.5 37 L139.5 34.5 L145.5 32 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.2;1;0.2" dur="0.9s" repeatCount="indefinite"/>
      </path>
    </g>"""
        return back, anim, front

    # Stage 5: Awakened — rotating cosmic lavender-purple ring, golden sunburst rays, and twinkling stars!
    rays = []
    for angle in range(0, 360, 30):
        long_ray = angle % 60 == 0
        y1 = 10 if long_ray else 16
        y2 = 25 if long_ray else 27
        color = "#ffd166" if long_ray else "#D08BF5"
        width = "2.2" if long_ray else "1.6"
        rays.append(
            f'      <line x1="90" y1="{y1}" x2="90" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" transform="rotate({angle} 90 92)"/>'
        )
    rays_markup = "\n".join(rays)
    back = f"""
    <circle cx="90" cy="92" r="76" fill="url(#chiikawaGlow5)" opacity="0.72">
      <animate attributeName="r" values="70;80;70" dur="2.0s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.58;0.84;0.58" dur="2.0s" repeatCount="indefinite"/>
    </circle>
    <g opacity="0.9">
      <circle cx="90" cy="92" r="61" fill="none" stroke="#D08BF5" stroke-width="2.4" stroke-dasharray="22 8 6 8"/>
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="16s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.88">
{rays_markup}
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="28s" repeatCount="indefinite"/>
    </g>"""
    anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 2;0 -5;0 2" dur="2.2s" repeatCount="indefinite"/>"""
    front = """
    <g>
      <path d="M27 36 L30 43 L37 46 L30 49 L27 56 L24 49 L17 46 L24 43 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.4s" repeatCount="indefinite"/>
      </path>
      <path d="M153 34 L156 41 L163 44 L156 47 L153 54 L150 47 L143 44 L150 41 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.4s" begin="0.7s" repeatCount="indefinite"/>
      </path>
      <path d="M26 132 L28.2 137.2 L33.5 139.5 L28.2 141.8 L26 147 L23.8 141.8 L18.5 139.5 L23.8 137.2 Z" fill="#D08BF5">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.6s" begin="0.3s" repeatCount="indefinite"/>
      </path>
      <path d="M154 130 L156.2 135.2 L161.5 137.5 L156.2 139.8 L154 145 L151.8 139.8 L146.5 137.5 L151.8 135.2 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.6s" begin="1.0s" repeatCount="indefinite"/>
      </path>
    </g>"""
    return back, anim, front


def render_stage_svg(stage: int, webp_uri: str) -> str:
    meta = STAGE_META[stage]
    back, anim, front = stage_effects_svg(stage)
    if stage == 4:
        grad = """
    <radialGradient id="chiikawaGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="#ff6b8b" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""
    elif stage == 5:
        grad = """
    <radialGradient id="chiikawaGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd166" stop-opacity="0.75"/>
      <stop offset="48%" stop-color="#D08BF5" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""
    else:
        grad = f"""
    <radialGradient id="chiikawaGlow{stage}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{meta['glow']}" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="{meta['glow']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="Chiikawa {meta['code']} {meta['title']}">
  <title>Chiikawa {meta['code']} · {meta['title']} ({meta['ko']})</title>
  <defs>{grad}
  </defs>
  <g id="chiikawa-stage-{stage}">{back}
    <g>
      <image x="10" y="10" width="160" height="160" xlink:href="{webp_uri}"/>{anim}
    </g>{front}
  </g>
</svg>
"""


def build_showcase_svg(stage_uris: dict[int, str]) -> str:
    width, height = 960, 274
    panels = []
    for stage in range(1, 6):
        meta = STAGE_META[stage]
        x = 20 + (stage - 1) * 186
        back, anim, front = stage_effects_svg(stage)
        # Dots indicator
        dots = []
        for idx in range(1, 6):
            cx = 60 + (idx - 1) * 14
            fill = meta["accent"] if idx <= stage else "#45454a"
            dots.append(f'<circle cx="{cx}" cy="202" r="3.4" fill="{fill}"/>')
        dots_svg = "".join(dots)
        panels.append(f"""
  <g transform="translate({x} 44)">
    <rect width="176" height="216" rx="10" fill="#29292c" stroke="#3f3f45" stroke-width="1"/>
    <svg x="8" y="4" width="160" height="160" viewBox="0 0 180 180">
      <g>{back}
        <g>
          <image x="10" y="10" width="160" height="160" xlink:href="{stage_uris[stage]}"/>{anim}
        </g>{front}
      </g>
    </svg>
    <text x="88" y="174" text-anchor="middle" fill="{meta['accent']}" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="11" font-weight="700">{meta['code']} · {meta['title']}</text>
    <text x="88" y="189" text-anchor="middle" fill="#afafb4" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="9.5">{meta['ko']}</text>
    <g>{dots_svg}</g>
  </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Chiikawa 5-Stage Weekly Effort Evolution">
  <title>Chiikawa 5-Stage Weekly Effort Evolution</title>
  <defs>
    <radialGradient id="chiikawaGlow2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#b89ce8" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="#b89ce8" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chiikawaGlow3" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="#D08BF5" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chiikawaGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="#ff6b8b" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chiikawaGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd166" stop-opacity="0.75"/>
      <stop offset="48%" stop-color="#D08BF5" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{width}" height="{height}" rx="12" fill="#242426"/>
  <path d="M0 32V12A12 12 0 0 1 12 0H{width - 12}A12 12 0 0 1 {width} 12V32Z" fill="#343437"/>
  <path d="M0 31.5H{width}" stroke="#4c4c50"/>
  <circle cx="18" cy="16" r="5" fill="#ff5f57"/>
  <circle cx="34" cy="16" r="5" fill="#febc2e"/>
  <circle cx="50" cy="16" r="5" fill="#28c840"/>
  <text x="{width // 2}" y="20" text-anchor="middle" fill="#d5d5d8" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="600">Chiikawa 7-Day Effort Stages (LV.1 - LV.5)</text>
  {"".join(panels)}
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description="Convert Nano Banana Chiikawa stage images into animated SVGs.")
    parser.add_argument("inputs", nargs=5, type=Path, help="5 source image paths for stages 1..5")
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "previews").mkdir(parents=True, exist_ok=True)

    stage_uris = {}
    for stage, src_path in enumerate(args.inputs, start=1):
        meta = STAGE_META[stage]
        with Image.open(src_path) as img:
            rgba = remove_chroma_green(img)
        normalized = normalize_sprite(rgba, canvas_size=320, fill_ratio=meta["fill_ratio"], y_offset=meta["y_offset"])
        webp_bytes, webp_uri = to_webp_data_uri(normalized)
        stage_uris[stage] = webp_uri

        sprite_out = SPRITES_DIR / f"stage-{stage}.webp"
        sprite_out.write_bytes(webp_bytes)

        svg_out = ASSETS_DIR / f"stage-{stage}.svg"
        svg_out.write_text(render_stage_svg(stage, webp_uri), encoding="utf-8")
        print(f"Stage {stage}: sprite={len(webp_bytes):,}B, svg={svg_out.stat().st_size:,}B -> {svg_out}")

    showcase_path = ROOT / "docs" / "previews" / "chiikawa-stages.svg"
    showcase_path.write_text(build_showcase_svg(stage_uris), encoding="utf-8")
    print(f"Showcase SVG ({showcase_path.stat().st_size:,}B) -> {showcase_path}")


if __name__ == "__main__":
    main()
