#!/usr/bin/env python3
"""Build transparent sprites and animated stage SVGs from Nano Banana Hachiware artwork."""

from __future__ import annotations

import argparse
import base64
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "hachiware"
SPRITES_DIR = ASSETS_DIR / "sprites"

STAGE_META = {
    1: {
        "code": "LV.1",
        "title": "RESTING",
        "ko": "휴식 중",
        "accent": "#75a2b7",
        "glow": "#75a2b7",
        "fill_ratio": 0.86,
        "y_offset": 10,
    },
    2: {
        "code": "LV.2",
        "title": "WARMING UP",
        "ko": "워밍업",
        "accent": "#8cc5e3",
        "glow": "#8cc5e3",
        "fill_ratio": 0.78,
        "y_offset": 4,
    },
    3: {
        "code": "LV.3",
        "title": "FOCUSED",
        "ko": "집중 코딩",
        "accent": "#68b8f0",
        "glow": "#68b8f0",
        "fill_ratio": 0.84,
        "y_offset": 4,
    },
    4: {
        "code": "LV.4",
        "title": "OVERDRIVE",
        "ko": "풀파워 몰입",
        "accent": "#52d1ff",
        "glow": "#52d1ff",
        "fill_ratio": 0.88,
        "y_offset": 2,
    },
    5: {
        "code": "LV.5",
        "title": "AWAKENED",
        "ko": "전설의 각성",
        "accent": "#ffd166",
        "glow": "#68b8f0",
        "fill_ratio": 0.78,
        "y_offset": 6,
    },
}


def remove_chroma_green(image: Image.Image) -> Image.Image:
    """Remove pure #00FF00 chroma-key background with smooth alpha & green-spill unmixing."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    max_rb = np.maximum(r, b)
    green_excess = g - max_rb

    # Pixels with strong green dominance are definitely background.
    # Hachiware's signature dusty blue (#75a2b7) and sky/cobalt accents have B > G, so green_excess < 0.
    definite_bg = (green_excess > 45.0) & (g > 110.0)
    definite_bg = ndimage.binary_opening(definite_bg, iterations=1) | (green_excess > 90.0)

    # Keep only background components connected to the image border so any interior pixel is protected.
    labeled, _ = ndimage.label(definite_bg)
    border_labels = set(np.unique(labeled[0, :])) | set(np.unique(labeled[-1, :])) | set(
        np.unique(labeled[:, 0])
    ) | set(np.unique(labeled[:, -1]))
    border_labels.discard(0)
    if border_labels:
        definite_bg = np.isin(labeled, list(border_labels)) | (green_excess > 95.0)

    # Distance from background to identify the narrow anti-aliased fringe (<= 4px).
    dist_from_bg = ndimage.distance_transform_edt(~definite_bg)
    edge_band = (~definite_bg) & (dist_from_bg <= 3.5)

    alpha = np.where(definite_bg, 0.0, 1.0).astype(np.float32)

    # Smooth alpha transition in the thin fringe adjacent to chroma-green background.
    fringe_alpha = np.clip(1.0 - (green_excess - 8.0) / 52.0, 0.0, 1.0)
    alpha = np.where(edge_band & (green_excess > 8.0), fringe_alpha, alpha)

    # Color unmixing against pure green (0, 255, 0) in semi-transparent fringe pixels.
    safe_a = np.maximum(alpha, 0.08)
    unmix_mask = edge_band & (alpha > 0.0) & (alpha < 0.999)
    r_out = np.where(unmix_mask, np.clip(r / safe_a, 0.0, 255.0), r)
    b_out = np.where(unmix_mask, np.clip(b / safe_a, 0.0, 255.0), b)
    g_unmixed = (g - 255.0 * (1.0 - alpha)) / safe_a
    g_out = np.where(unmix_mask, np.clip(np.minimum(g_unmixed, np.maximum(r_out, b_out)), 0.0, 255.0), g)

    # Despill any faint green halo on the innermost edge pixels.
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


def normalize_sprite(
    rgba: Image.Image,
    canvas_size: int = 320,
    fill_ratio: float = 0.82,
    y_offset: int = 0,
) -> Image.Image:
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


def extract_animated_strip_from_codex_sheet(
    sheet_path: Path,
    row: int = 5,
    frame_count: int = 8,
    cell_size: int = 180,
    fill_ratio: float = 0.78,
    y_offset: int = 6,
) -> Image.Image:
    """Extract an animated horizontal RGBA strip from a Codex Pets 192x208 grid spritesheet."""
    with Image.open(sheet_path) as raw_sheet:
        sheet = raw_sheet.convert("RGBA")
        frames = [
            sheet.crop((col * 192, row * 208, (col + 1) * 192, (row + 1) * 208))
            for col in range(frame_count)
        ]

    min_x, min_y, max_x, max_y = 192, 208, 0, 0
    for frame in frames:
        arr = np.asarray(frame)
        ys, xs = np.where(arr[..., 3] > 24)
        if len(xs) == 0:
            continue
        min_x = min(min_x, int(xs.min()))
        min_y = min(min_y, int(ys.min()))
        max_x = max(max_x, int(xs.max()) + 1)
        max_y = max(max_y, int(ys.max()) + 1)

    crop_w, crop_h = max_x - min_x, max_y - min_y
    target = int(round(cell_size * fill_ratio))
    scale = min(target / crop_w, target / crop_h)
    new_w = max(1, int(round(crop_w * scale)))
    new_h = max(1, int(round(crop_h * scale)))
    paste_x = (cell_size - new_w) // 2
    paste_y = max(0, min(cell_size - new_h, (cell_size - new_h) // 2 + y_offset))

    strip = Image.new("RGBA", (cell_size * frame_count, cell_size), (0, 0, 0, 0))
    for idx, frame in enumerate(frames):
        resized = frame.crop((min_x, min_y, max_x, max_y)).resize(
            (new_w, new_h), Image.Resampling.LANCZOS
        )
        strip.paste(resized, (idx * cell_size + paste_x, paste_y), resized)
    return strip


def to_webp_data_uri(image: Image.Image, quality: int = 92) -> tuple[bytes, str]:
    buf = BytesIO()
    image.save(buf, format="WEBP", quality=quality, method=6)
    raw = buf.getvalue()
    return raw, "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")


def stage_effects_svg(stage: int) -> tuple[str, str, str, str]:
    """Return (back_layer_svg, outer_anim_svg, inner_anim_svg, front_layer_svg) in 180x180 coords."""
    if stage == 1:
        back = """
    <ellipse cx="90" cy="128" rx="54" ry="18" fill="#75a2b7" opacity="0.18">
      <animate attributeName="opacity" values="0.10;0.24;0.10" dur="4.2s" repeatCount="indefinite"/>
      <animate attributeName="rx" values="51;57;51" dur="4.2s" repeatCount="indefinite"/>
    </ellipse>"""
        outer_anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 0;0 2.6;0 0" dur="3.6s" repeatCount="indefinite"/>"""
        inner_anim = """
        <animateTransform attributeName="transform" type="rotate"
          values="-0.8 90 110;0.8 90 110;-0.8 90 110" dur="3.6s" repeatCount="indefinite"/>"""
        front = """
    <g fill="#8cc5e3" font-family="'SF Mono',Menlo,Consolas,monospace" font-weight="700" opacity="0.88">
      <text x="134" y="44" font-size="11">z
        <animate attributeName="opacity" values="0;0.92;0" dur="3.4s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 8;6 -10" dur="3.4s" repeatCount="indefinite"/>
      </text>
      <text x="146" y="30" font-size="14">Z
        <animate attributeName="opacity" values="0;0.88;0" dur="3.4s" begin="1.1s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 10;8 -12" dur="3.4s" begin="1.1s" repeatCount="indefinite"/>
      </text>
    </g>"""
        return back, outer_anim, inner_anim, front

    if stage == 2:
        back = """
    <circle cx="90" cy="96" r="56" fill="url(#hachiwareGlow2)" opacity="0.34">
      <animate attributeName="r" values="53;59;53" dur="3.2s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.24;0.40;0.24" dur="3.2s" repeatCount="indefinite"/>
    </circle>"""
        outer_anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 1.2;0 -2.8;0 1.2" dur="2.6s" repeatCount="indefinite"/>"""
        inner_anim = """
        <animateTransform attributeName="transform" type="rotate"
          values="-1.6 90 118;1.6 90 118;-1.6 90 118" dur="3.4s" repeatCount="indefinite"/>"""
        front = """
    <g>
      <path d="M84 114 Q81 108 85 103 Q88 98 85 93" fill="none" stroke="#d8f0ff" stroke-width="1.5" stroke-linecap="round" opacity="0">
        <animate attributeName="opacity" values="0;0.72;0" dur="2.8s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 4;0 -10" dur="2.8s" repeatCount="indefinite"/>
      </path>
      <path d="M93 113 Q96 107 92 102 Q89 97 92 92" fill="none" stroke="#8cc5e3" stroke-width="1.4" stroke-linecap="round" opacity="0">
        <animate attributeName="opacity" values="0;0.62;0" dur="2.8s" begin="1.1s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 4;0 -10" dur="2.8s" begin="1.1s" repeatCount="indefinite"/>
      </path>
      <path d="M142 38 L144 43 L149 45 L144 47 L142 52 L140 47 L135 45 L140 43 Z" fill="#8cc5e3" opacity="0.85">
        <animate attributeName="opacity" values="0.2;0.95;0.2" dur="2.5s" repeatCount="indefinite"/>
      </path>
      <circle cx="38" cy="48" r="2.2" fill="#d8f0ff" opacity="0.75">
        <animate attributeName="opacity" values="0.15;0.88;0.15" dur="2.1s" begin="0.7s" repeatCount="indefinite"/>
      </circle>
    </g>"""
        return back, outer_anim, inner_anim, front

    if stage == 3:
        back = """
    <circle cx="90" cy="94" r="60" fill="url(#hachiwareGlow3)" opacity="0.44">
      <animate attributeName="r" values="57;63;57" dur="2.3s" repeatCount="indefinite"/>
    </circle>"""
        outer_anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 0;0 -2.2;0 0;0 -1.3;0 0" dur="1.3s" repeatCount="indefinite"/>"""
        inner_anim = """
        <animateTransform attributeName="transform" type="rotate"
          values="0 90 110;-1.2 90 110;0 90 110;1.2 90 110;0 90 110" dur="2.6s" repeatCount="indefinite"/>"""
        front = """
    <g fill="#68b8f0">
      <path d="M32 38 L34.5 44 L40.5 46.5 L34.5 49 L32 55 L29.5 49 L23.5 46.5 L29.5 44 Z">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.7s" repeatCount="indefinite"/>
      </path>
      <path d="M150 66 L151.8 70.2 L156 72 L151.8 73.8 L150 78 L148.2 73.8 L144 72 L148.2 70.2 Z" fill="#b7e2ff">
        <animate attributeName="opacity" values="0.2;0.95;0.2" dur="1.5s" begin="0.5s" repeatCount="indefinite"/>
      </path>
      <circle cx="144" cy="36" r="2.3" fill="#ffd166">
        <animate attributeName="opacity" values="0.2;1;0.2" dur="1.4s" begin="0.25s" repeatCount="indefinite"/>
      </circle>
      <circle cx="34" cy="116" r="1.9" fill="#8cc5e3">
        <animate attributeName="opacity" values="0;0.9;0" dur="1.8s" begin="0.4s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 4;0 -10" dur="1.8s" begin="0.4s" repeatCount="indefinite"/>
      </circle>
    </g>"""
        return back, outer_anim, inner_anim, front

    if stage == 4:
        back = """
    <circle cx="90" cy="92" r="66" fill="url(#hachiwareGlow4)" opacity="0.58">
      <animate attributeName="r" values="61;71;61" dur="1.25s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.44;0.70;0.44" dur="1.25s" repeatCount="indefinite"/>
    </circle>
    <circle cx="90" cy="92" r="68" fill="none" stroke="#52d1ff" stroke-width="1.6" stroke-dasharray="10 12" opacity="0.48">
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="9s" repeatCount="indefinite"/>
    </circle>"""
        outer_anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 1.2;-1.8 -3.2;1.8 -2.2;0 1.2" dur="0.95s" repeatCount="indefinite"/>"""
        inner_anim = """
        <animateTransform attributeName="transform" type="rotate"
          values="-2.0 90 102;2.0 90 102;-2.0 90 102" dur="1.1s" repeatCount="indefinite"/>"""
        front = """
    <g>
      <circle cx="28" cy="118" r="2.7" fill="#52d1ff">
        <animate attributeName="opacity" values="0;1;0" dur="1.15s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 12;-4 -20" dur="1.15s" repeatCount="indefinite"/>
      </circle>
      <circle cx="154" cy="112" r="2.9" fill="#8bb4ff">
        <animate attributeName="opacity" values="0;1;0" dur="1.05s" begin="0.35s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 14;4 -22" dur="1.05s" begin="0.35s" repeatCount="indefinite"/>
      </circle>
      <circle cx="42" cy="54" r="2.0" fill="#d8f0ff">
        <animate attributeName="opacity" values="0;0.95;0" dur="1.0s" begin="0.6s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 8;-3 -16" dur="1.0s" begin="0.6s" repeatCount="indefinite"/>
      </circle>
      <path d="M148 26 L150.5 32 L156.5 34.5 L150.5 37 L148 43 L145.5 37 L139.5 34.5 L145.5 32 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.2;1;0.2" dur="0.85s" repeatCount="indefinite"/>
      </path>
    </g>"""
        return back, outer_anim, inner_anim, front

    # Stage 5: ULTRA-FLASHY AWAKENED — iconic 8-frame animated puking Hachiware in Divine Emperor Awakening!
    rays = []
    for angle in range(0, 360, 15):
        if angle % 45 == 0:
            y1, y2, color, width, op = 4, 24, "#ffd166", "2.6", "0.95"
        elif angle % 30 == 0:
            y1, y2, color, width, op = 9, 25, "#52d1ff", "1.9", "0.88"
        else:
            y1, y2, color, width, op = 14, 26, "#ff99d6", "1.4", "0.75"
        rays.append(
            f'      <line x1="90" y1="{y1}" x2="90" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" opacity="{op}" transform="rotate({angle} 90 92)"/>'
        )
    rays_markup = "\n".join(rays)
    orbit_gems = []
    for angle, gem_color in ((0, "#ffd166"), (45, "#ffffff"), (90, "#52d1ff"), (135, "#ff99d6"),
                             (180, "#ffd166"), (225, "#ffffff"), (270, "#52d1ff"), (315, "#ff99d6")):
        orbit_gems.append(
            f'      <polygon points="90,15 93,19 90,23 87,19" fill="{gem_color}" transform="rotate({angle} 90 92)"/>'
        )
    orbit_gems_markup = "\n".join(orbit_gems)
    back = f"""
    <circle cx="90" cy="92" r="82" fill="url(#hachiwareGlow5)" opacity="0.90">
      <animate attributeName="r" values="76;85;76" dur="1.9s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.74;0.96;0.74" dur="1.9s" repeatCount="indefinite"/>
    </circle>
    <circle cx="90" cy="92" r="56" fill="url(#hachiwareCoreGlow5)" opacity="0.78">
      <animate attributeName="r" values="50;60;50" dur="1.3s" repeatCount="indefinite"/>
    </circle>
    <g opacity="0.92">
{rays_markup}
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="24s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.95">
      <circle cx="90" cy="92" r="73" fill="none" stroke="#ffd166" stroke-width="1.6" stroke-dasharray="18 7 4 7"/>
{orbit_gems_markup}
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="14s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.92">
      <circle cx="90" cy="92" r="63" fill="none" stroke="#52d1ff" stroke-width="2.4" stroke-dasharray="26 8 6 8"/>
      <circle cx="90" cy="92" r="59" fill="none" stroke="#ffd166" stroke-width="1.0" stroke-dasharray="6 10" opacity="0.82"/>
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="18s" repeatCount="indefinite"/>
    </g>"""
    outer_anim = """
      <animateTransform attributeName="transform" type="translate"
        values="0 0.9;0 -1.9;0 0.9" dur="0.56s" repeatCount="indefinite"/>"""
    inner_anim = """
        <animateTransform attributeName="transform" type="rotate"
          values="-1.0 90 104;1.0 90 104;-1.0 90 104" dur="1.12s" repeatCount="indefinite"/>"""
    front = """
    <g>
      <!-- Big twinkling celestial stars -->
      <path d="M22 30 L25.5 38.5 L34 42 L25.5 45.5 L22 54 L18.5 45.5 L10 42 L18.5 38.5 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.2s" repeatCount="indefinite"/>
      </path>
      <path d="M158 28 L161.5 36.5 L170 40 L161.5 43.5 L158 52 L154.5 43.5 L146 40 L154.5 36.5 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.2s" begin="0.6s" repeatCount="indefinite"/>
      </path>
      <path d="M20 132 L22.8 138.2 L29 141 L22.8 143.8 L20 150 L17.2 143.8 L11 141 L17.2 138.2 Z" fill="#52d1ff">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.4s" begin="0.3s" repeatCount="indefinite"/>
      </path>
      <path d="M160 130 L162.8 136.2 L169 139 L162.8 141.8 L160 148 L157.2 141.8 L151 139 L157.2 136.2 Z" fill="#ff99d6">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.4s" begin="0.9s" repeatCount="indefinite"/>
      </path>
      <path d="M44 16 L46 21 L51 23 L46 25 L44 30 L42 25 L37 23 L42 21 Z" fill="#ffffff">
        <animate attributeName="opacity" values="0.15;1;0.15" dur="1.0s" begin="0.2s" repeatCount="indefinite"/>
      </path>
      <path d="M136 16 L138 21 L143 23 L138 25 L136 30 L134 25 L129 23 L134 21 Z" fill="#ffffff">
        <animate attributeName="opacity" values="0.15;1;0.15" dur="1.0s" begin="0.7s" repeatCount="indefinite"/>
      </path>
      <!-- Rising golden & ice-cyan stardust motes -->
      <circle cx="30" cy="116" r="2.4" fill="#ffd166">
        <animate attributeName="opacity" values="0;1;0" dur="1.5s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 16;-4 -26" dur="1.5s" repeatCount="indefinite"/>
      </circle>
      <circle cx="152" cy="114" r="2.4" fill="#52d1ff">
        <animate attributeName="opacity" values="0;1;0" dur="1.4s" begin="0.5s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 16;4 -28" dur="1.4s" begin="0.5s" repeatCount="indefinite"/>
      </circle>
      <circle cx="48" cy="154" r="2.0" fill="#ff99d6">
        <animate attributeName="opacity" values="0;0.95;0" dur="1.6s" begin="0.25s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 10;-3 -22" dur="1.6s" begin="0.25s" repeatCount="indefinite"/>
      </circle>
      <circle cx="132" cy="154" r="2.0" fill="#ffd166">
        <animate attributeName="opacity" values="0;0.95;0" dur="1.5s" begin="0.85s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 10;3 -22" dur="1.5s" begin="0.85s" repeatCount="indefinite"/>
      </circle>
    </g>"""
    return back, outer_anim, inner_anim, front


def stage5_defs_svg() -> str:
    return """
    <radialGradient id="hachiwareGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4b8" stop-opacity="0.92"/>
      <stop offset="35%" stop-color="#ffd166" stop-opacity="0.72"/>
      <stop offset="68%" stop-color="#52d1ff" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hachiwareCoreGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.76"/>
      <stop offset="50%" stop-color="#52d1ff" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="hachiwareFlameOuter5" x1="50%" y1="100%" x2="50%" y2="0%">
      <stop offset="0%" stop-color="#4e7bff" stop-opacity="0.88"/>
      <stop offset="50%" stop-color="#52d1ff" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#ffd166" stop-opacity="0.95"/>
    </linearGradient>
    <linearGradient id="hachiwareFlameInner5" x1="50%" y1="100%" x2="50%" y2="0%">
      <stop offset="0%" stop-color="#8fe8ff" stop-opacity="0.78"/>
      <stop offset="55%" stop-color="#ffd166" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="#fff8d6" stop-opacity="0.94"/>
    </linearGradient>
    <linearGradient id="hachiwareWingGrad5" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="62%" stop-color="#e1f6ff"/>
      <stop offset="100%" stop-color="#ffe599"/>
    </linearGradient>
    <linearGradient id="hachiwareCapeGrad5" x1="50%" y1="0%" x2="50%" y2="100%">
      <stop offset="0%" stop-color="#3c82c4"/>
      <stop offset="55%" stop-color="#52b5eb"/>
      <stop offset="100%" stop-color="#2e5fa8"/>
    </linearGradient>"""


def sprite_layer_svg(webp_uri: str, inner_anim: str, strip_frames: int = 1, frame_size: int = 180) -> str:
    """Render either a static sprite or the ultra-flashy LV.5 8-frame puking Emperor Hachiware."""
    if strip_frames <= 1:
        return f"""      <g>
        <image x="10" y="10" width="160" height="160" xlink:href="{webp_uri}"/>{inner_anim}
      </g>"""

    offsets = ";".join(f"{-frame_size * idx} 0" for idx in range(strip_frames))
    dur = f"{strip_frames * 0.14:.2f}s"
    total_w = frame_size * strip_frames
    # Flashy divine attachments behind the fixed 8-frame puking Hachiware sprite!
    behind = """
        <!-- Blazing golden & electric sky-blue divine aura flames (twin sweeping flame tongues framing the crown) -->
        <g opacity="0.95">
          <path d="M36 154 Q18 124 32 96 Q18 72 40 50 Q42 26 62 42 Q76 32 90 36 Q104 32 118 42 Q138 26 140 50 Q162 72 148 96 Q162 124 144 154 Q116 166 90 163 Q64 166 36 154 Z"
            fill="url(#hachiwareFlameOuter5)" stroke="#ffd166" stroke-width="1.6" stroke-linejoin="round" opacity="0.84">
            <animateTransform attributeName="transform" type="translate"
              values="0 2;0 -3;0 1;0 -2;0 2" dur="1.25s" repeatCount="indefinite"/>
            <animate attributeName="opacity" values="0.74;0.95;0.80;0.94;0.74" dur="1.25s" repeatCount="indefinite"/>
          </path>
          <path d="M50 151 Q34 126 46 100 Q38 80 54 62 Q64 44 76 54 Q90 46 104 54 Q116 44 126 62 Q142 80 134 100 Q146 126 130 151 Q108 160 90 159 Q72 160 50 151 Z"
            fill="url(#hachiwareFlameInner5)" opacity="0.88">
            <animateTransform attributeName="transform" type="translate"
              values="0 1;0 -4;0 2;0 1" dur="0.95s" repeatCount="indefinite"/>
          </path>
        </g>
        <!-- Left & right flapping celestial angel wings -->
        <g>
          <g>
            <path d="M58 100 C40 84 18 74 11 84 C7 90 19 98 31 100 C17 102 13 112 21 116 C29 119 41 113 49 110 C39 117 35 125 43 127 C51 128 59 118 63 110 Z"
              fill="url(#hachiwareWingGrad5)" stroke="#1b1c22" stroke-width="2.2" stroke-linejoin="round"/>
            <path d="M54 101 C40 90 25 85 19 88" fill="none" stroke="#ffd166" stroke-width="1.4" stroke-linecap="round" opacity="0.92"/>
            <animateTransform attributeName="transform" type="rotate"
              values="0 58 104;-11 58 104;3 58 104;0 58 104" dur="1.5s" repeatCount="indefinite"/>
          </g>
          <g>
            <path d="M122 100 C140 84 162 74 169 84 C173 90 161 98 149 100 C163 102 167 112 159 116 C151 119 139 113 131 110 C141 117 145 125 137 127 C129 128 121 118 117 110 Z"
              fill="url(#hachiwareWingGrad5)" stroke="#1b1c22" stroke-width="2.2" stroke-linejoin="round"/>
            <path d="M126 101 C140 90 155 85 161 88" fill="none" stroke="#ffd166" stroke-width="1.4" stroke-linecap="round" opacity="0.92"/>
            <animateTransform attributeName="transform" type="rotate"
              values="0 122 104;11 122 104;-3 122 104;0 122 104" dur="1.5s" repeatCount="indefinite"/>
          </g>
        </g>
        <!-- Billowing royal sapphire-sky-blue & gold-trimmed velvet cape -->
        <g>
          <path d="M54 104 C40 120 28 138 30 153 C48 161 70 157 90 159 C110 157 132 161 150 153 C152 138 140 120 126 104 Z"
            fill="url(#hachiwareCapeGrad5)" stroke="#1b1c22" stroke-width="2.2" stroke-linejoin="round"/>
          <path d="M32 149 C50 157 70 153 90 155 C110 153 130 157 148 149"
            fill="none" stroke="#ffd166" stroke-width="2.6" stroke-linecap="round"/>
          <animateTransform attributeName="transform" type="rotate"
            values="-1.5 90 104;1.5 90 104;-1.5 90 104" dur="1.9s" repeatCount="indefinite"/>
        </g>"""
    # Ornate jeweled royal golden crown + rainbow-gold sparkles bursting from the puking waterfall & puddle!
    over = """
        <!-- Ornate jeweled royal golden crown between Hachiware's blue cat ears -->
        <g>
          <path d="M72 45 L69 27 L81 35 L90 21 L99 35 L111 27 L108 45 Z"
            fill="#ffd166" stroke="#000000" stroke-width="2.3" stroke-linejoin="round"/>
          <path d="M73 41 H107" stroke="#fff4b8" stroke-width="1.6" stroke-linecap="round"/>
          <circle cx="90" cy="37" r="2.6" fill="#ff5c9c" stroke="#000000" stroke-width="0.9"/>
          <circle cx="80.5" cy="39" r="1.9" fill="#52d1ff" stroke="#000000" stroke-width="0.8"/>
          <circle cx="99.5" cy="39" r="1.9" fill="#52d1ff" stroke="#000000" stroke-width="0.8"/>
          <circle cx="69" cy="26" r="1.9" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
          <circle cx="90" cy="20" r="2.2" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
          <circle cx="111" cy="26" r="1.9" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
          <path d="M103 15 L104.6 19.4 L109 21 L104.6 22.6 L103 27 L101.4 22.6 L97 21 L101.4 19.4 Z" fill="#ffffff">
            <animate attributeName="opacity" values="0.2;1;0.2" dur="1.1s" repeatCount="indefinite"/>
          </path>
        </g>
        <!-- Rainbow-gold starlight sparkles streaming down the puking waterfall & glowing magical puddle! -->
        <g>
          <ellipse cx="86" cy="154" rx="18" ry="5.5" fill="#ffd166" opacity="0.34">
            <animate attributeName="rx" values="15;21;15" dur="1.1s" repeatCount="indefinite"/>
            <animate attributeName="opacity" values="0.22;0.48;0.22" dur="1.1s" repeatCount="indefinite"/>
          </ellipse>
          <path d="M88 106 L89.5 110 L93.5 111.5 L89.5 113 L88 117 L86.5 113 L82.5 111.5 L86.5 110 Z" fill="#ffd166">
            <animate attributeName="opacity" values="0;1;0.9;0" dur="0.95s" repeatCount="indefinite"/>
            <animateTransform attributeName="transform" type="translate" values="0 -4;-4 38" dur="0.95s" repeatCount="indefinite"/>
          </path>
          <path d="M86 110 L87.2 113 L90.2 114.2 L87.2 115.4 L86 118.4 L84.8 115.4 L81.8 114.2 L84.8 113 Z" fill="#52d1ff">
            <animate attributeName="opacity" values="0;1;0.9;0" dur="0.95s" begin="0.45s" repeatCount="indefinite"/>
            <animateTransform attributeName="transform" type="translate" values="1 -4;-3 36" dur="0.95s" begin="0.45s" repeatCount="indefinite"/>
          </path>
          <circle cx="76" cy="151" r="2.1" fill="#ffd166">
            <animate attributeName="opacity" values="0;1;0" dur="0.9s" repeatCount="indefinite"/>
            <animateTransform attributeName="transform" type="translate" values="4 0;-8 -9" dur="0.9s" repeatCount="indefinite"/>
          </circle>
          <circle cx="95" cy="151" r="2.1" fill="#ff99d6">
            <animate attributeName="opacity" values="0;1;0" dur="0.9s" begin="0.3s" repeatCount="indefinite"/>
            <animateTransform attributeName="transform" type="translate" values="-4 0;9 -10" dur="0.9s" begin="0.3s" repeatCount="indefinite"/>
          </circle>
          <circle cx="85" cy="153" r="1.9" fill="#52d1ff">
            <animate attributeName="opacity" values="0;1;0" dur="0.85s" begin="0.6s" repeatCount="indefinite"/>
            <animateTransform attributeName="transform" type="translate" values="0 0;-2 -12" dur="0.85s" begin="0.6s" repeatCount="indefinite"/>
          </circle>
        </g>"""
    return f"""      <g>{behind}
        <svg x="10" y="10" width="160" height="160" viewBox="0 0 {frame_size} {frame_size}" overflow="hidden">
          <image width="{total_w}" height="{frame_size}" xlink:href="{webp_uri}">
            <animateTransform attributeName="transform" type="translate" calcMode="discrete"
              values="{offsets}" dur="{dur}" repeatCount="indefinite"/>
          </image>
        </svg>{over}{inner_anim}
      </g>"""


def render_stage_svg(stage: int, webp_uri: str, strip_frames: int = 1) -> str:
    meta = STAGE_META[stage]
    back, outer_anim, inner_anim, front = stage_effects_svg(stage)
    sprite_markup = sprite_layer_svg(webp_uri, inner_anim, strip_frames=strip_frames)
    if stage == 4:
        grad = """
    <radialGradient id="hachiwareGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#52d1ff" stop-opacity="0.78"/>
      <stop offset="55%" stop-color="#5c7cfa" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""
    elif stage == 5:
        grad = stage5_defs_svg()
    else:
        grad = f"""
    <radialGradient id="hachiwareGlow{stage}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{meta['glow']}" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="{meta['glow']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="Hachiware {meta['code']} {meta['title']}">
  <title>Hachiware {meta['code']} · {meta['title']} ({meta['ko']})</title>
  <defs>{grad}
  </defs>
  <g id="hachiware-stage-{stage}">{back}
    <g>{outer_anim}
{sprite_markup}
    </g>{front}
  </g>
</svg>
"""


def build_showcase_svg(stage_uris: dict[int, str], stage_strip_frames: dict[int, int]) -> str:
    width, height = 960, 274
    panels = []
    for stage in range(1, 6):
        meta = STAGE_META[stage]
        x = 20 + (stage - 1) * 186
        back, outer_anim, inner_anim, front = stage_effects_svg(stage)
        sprite_markup = sprite_layer_svg(
            stage_uris[stage], inner_anim, strip_frames=stage_strip_frames.get(stage, 1)
        )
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
        <g>{outer_anim}
{sprite_markup}
        </g>{front}
      </g>
    </svg>
    <text x="88" y="174" text-anchor="middle" fill="{meta['accent']}" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="11" font-weight="700">{meta['code']} · {meta['title']}</text>
    <text x="88" y="189" text-anchor="middle" fill="#afafb4" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="9.5">{meta['ko']}</text>
    <g>{dots_svg}</g>
  </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Hachiware 5-Stage Weekly Effort Evolution">
  <title>Hachiware 5-Stage Weekly Effort Evolution</title>
  <defs>
    <radialGradient id="hachiwareGlow2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#8cc5e3" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="#8cc5e3" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hachiwareGlow3" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#68b8f0" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="#68b8f0" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hachiwareGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#52d1ff" stop-opacity="0.78"/>
      <stop offset="55%" stop-color="#5c7cfa" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>{stage5_defs_svg()}
  </defs>
  <rect width="{width}" height="{height}" rx="12" fill="#242426"/>
  <path d="M0 32V12A12 12 0 0 1 12 0H{width - 12}A12 12 0 0 1 {width} 12V32Z" fill="#343437"/>
  <path d="M0 31.5H{width}" stroke="#4c4c50"/>
  <circle cx="18" cy="16" r="5" fill="#ff5f57"/>
  <circle cx="34" cy="16" r="5" fill="#febc2e"/>
  <circle cx="50" cy="16" r="5" fill="#28c840"/>
  <text x="{width // 2}" y="20" text-anchor="middle" fill="#d5d5d8" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="600">Hachiware 7-Day Effort Stages (LV.1 - LV.5)</text>
  {"".join(panels)}
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description="Convert Hachiware stage artwork into animated SVGs.")
    parser.add_argument("inputs", nargs="*", type=Path, help="5 source image paths for stages 1..5")
    parser.add_argument(
        "--stage5-codex-sheet",
        type=Path,
        default=None,
        help="Optional Codex Pets hachiware-svg spritesheet WebP to build an 8-frame animated puking LV.5 strip.",
    )
    parser.add_argument(
        "--from-existing-sprites",
        action="store_true",
        help="Rebuild stage SVGs and showcase SVG from existing assets/hachiware/sprites/stage-1..5.webp.",
    )
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "previews").mkdir(parents=True, exist_ok=True)

    stage_uris = {}
    stage_strip_frames = {}
    if args.from_existing_sprites:
        for stage in range(1, 6):
            sprite_path = SPRITES_DIR / f"stage-{stage}.webp"
            webp_bytes = sprite_path.read_bytes()
            webp_uri = "data:image/webp;base64," + base64.b64encode(webp_bytes).decode("ascii")
            with Image.open(sprite_path) as sp_img:
                strip_frames = max(1, sp_img.width // sp_img.height) if sp_img.height else 1
            stage_uris[stage] = webp_uri
            stage_strip_frames[stage] = strip_frames
            svg_out = ASSETS_DIR / f"stage-{stage}.svg"
            svg_out.write_text(render_stage_svg(stage, webp_uri, strip_frames=strip_frames), encoding="utf-8")
            print(
                f"Stage {stage}: frames={strip_frames}, sprite={len(webp_bytes):,}B, "
                f"svg={svg_out.stat().st_size:,}B -> {svg_out}"
            )
    else:
        if len(args.inputs) != 5:
            parser.error("Provide 5 input image paths (or --from-existing-sprites)")
        for stage, src_path in enumerate(args.inputs, start=1):
            meta = STAGE_META[stage]
            if stage == 5 and args.stage5_codex_sheet is not None:
                normalized = extract_animated_strip_from_codex_sheet(
                    args.stage5_codex_sheet,
                    row=5,
                    frame_count=8,
                    cell_size=180,
                    fill_ratio=meta["fill_ratio"],
                    y_offset=meta["y_offset"],
                )
                strip_frames = 8
            else:
                with Image.open(src_path) as img:
                    rgba = remove_chroma_green(img)
                normalized = normalize_sprite(
                    rgba,
                    canvas_size=320,
                    fill_ratio=meta["fill_ratio"],
                    y_offset=meta["y_offset"],
                )
                strip_frames = 1

            webp_bytes, webp_uri = to_webp_data_uri(normalized)
            stage_uris[stage] = webp_uri
            stage_strip_frames[stage] = strip_frames

            sprite_out = SPRITES_DIR / f"stage-{stage}.webp"
            sprite_out.write_bytes(webp_bytes)

            svg_out = ASSETS_DIR / f"stage-{stage}.svg"
            svg_out.write_text(render_stage_svg(stage, webp_uri, strip_frames=strip_frames), encoding="utf-8")
            print(
                f"Stage {stage}: frames={strip_frames}, sprite={len(webp_bytes):,}B, "
                f"svg={svg_out.stat().st_size:,}B -> {svg_out}"
            )

    showcase_path = ROOT / "docs" / "previews" / "hachiware-stages.svg"
    showcase_path.write_text(build_showcase_svg(stage_uris, stage_strip_frames), encoding="utf-8")
    print(f"Showcase SVG ({showcase_path.stat().st_size:,}B) -> {showcase_path}")


if __name__ == "__main__":
    main()
