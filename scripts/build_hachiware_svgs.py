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

    # Stage 5: ULTRA-FLASHY AWAKENED — brand-new pure-vector Divine Emperor Puking Hachiware!
    rays = []
    for angle in range(0, 360, 15):
        if angle % 45 == 0:
            y1, y2, color, width, op = 7, 25, "#ffd166", "2.4", "0.95"
        elif angle % 30 == 0:
            y1, y2, color, width, op = 11, 26, "#52d1ff", "1.8", "0.88"
        else:
            y1, y2, color, width, op = 15, 27, "#ff99d6", "1.35", "0.76"
        rays.append(
            f'      <line x1="90" y1="{y1}" x2="90" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" opacity="{op}" transform="rotate({angle} 90 92)"/>'
        )
    rays_markup = "\n".join(rays)
    orbit_gems = []
    for angle, gem_color in ((0, "#ffd166"), (45, "#ffffff"), (90, "#52d1ff"), (135, "#ff99d6"),
                             (180, "#ffd166"), (225, "#ffffff"), (270, "#52d1ff"), (315, "#ff99d6")):
        orbit_gems.append(
            f'      <polygon points="90,15 93,19.2 90,23.4 87,19.2" fill="{gem_color}" transform="rotate({angle} 90 92)"/>'
        )
    orbit_gems_markup = "\n".join(orbit_gems)
    back = f"""
    <circle cx="90" cy="92" r="80" fill="url(#hachiwareGlow5)" opacity="0.90">
      <animate attributeName="r" values="75;83;75" dur="1.9s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.74;0.96;0.74" dur="1.9s" repeatCount="indefinite"/>
    </circle>
    <circle cx="90" cy="92" r="55" fill="url(#hachiwareCoreGlow5)" opacity="0.78">
      <animate attributeName="r" values="49;59;49" dur="1.3s" repeatCount="indefinite"/>
    </circle>
    <g opacity="0.92">
{rays_markup}
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="24s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.95">
      <circle cx="90" cy="92" r="71" fill="none" stroke="#ffd166" stroke-width="1.6" stroke-dasharray="18 7 4 7"/>
{orbit_gems_markup}
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="14s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.92">
      <circle cx="90" cy="92" r="61" fill="none" stroke="#52d1ff" stroke-width="2.3" stroke-dasharray="26 8 6 8"/>
      <circle cx="90" cy="92" r="57" fill="none" stroke="#ffd166" stroke-width="1.0" stroke-dasharray="6 10" opacity="0.82"/>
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
      <stop offset="100%" stop-color="#2c5ca4"/>
    </linearGradient>
    <linearGradient id="hachiwarePukeGrad5" x1="50%" y1="0%" x2="50%" y2="100%">
      <stop offset="0%" stop-color="#fff6d6"/>
      <stop offset="32%" stop-color="#ffe9c8"/>
      <stop offset="65%" stop-color="#e9f6ff"/>
      <stop offset="100%" stop-color="#fff3cc"/>
    </linearGradient>
    <clipPath id="hwHeadClip5">
      <path d="M50 86 C47 68 53 54 59 48 C61 34 69 31 76 42 C81 47 85 48 90 48 C95 48 99 47 104 42 C111 31 119 34 121 48 C127 54 133 68 130 86 Z"/>
    </clipPath>"""


def stage5_pure_vector_hachiware_svg() -> str:
    """Return brand-new pure-vector Divine Emperor Puking Hachiware (zero recycled sprites)."""
    return """
    <g>
      <animateTransform attributeName="transform" type="translate"
        values="0 1.5;0 -3.5;0 1.5" dur="1.8s" repeatCount="indefinite"/>
      <!-- Sharp dynamic anime aura flame licks surging behind Hachiware -->
      <g opacity="0.94">
        <path d="M40 150 C26 135 20 116 32 98 C22 86 24 68 38 56 C34 40 44 26 56 38 C56 26 66 24 74 36 C82 32 98 32 106 36 C114 24 124 26 124 38 C136 26 146 40 142 56 C156 68 158 86 148 98 C160 116 154 135 140 150 C120 160 60 160 40 150 Z"
          fill="url(#hachiwareFlameOuter5)" stroke="#ffd166" stroke-width="1.6" stroke-linejoin="round" opacity="0.86">
          <animateTransform attributeName="transform" type="translate"
            values="0 2;0 -3;0 1;0 -2;0 2" dur="1.15s" repeatCount="indefinite"/>
        </path>
        <path d="M52 146 C40 132 38 114 48 98 C40 84 44 68 56 58 C56 44 66 38 76 48 C85 44 95 44 104 48 C114 38 124 44 124 58 C136 68 140 84 132 98 C142 114 140 132 128 146 C112 154 68 154 52 146 Z"
          fill="url(#hachiwareFlameInner5)" opacity="0.88">
          <animateTransform attributeName="transform" type="translate"
            values="0 1;0 -4;0 2;0 1" dur="0.92s" repeatCount="indefinite"/>
        </path>
      </g>
      <!-- Flapping 3-feathered angelic wings -->
      <g>
        <g>
          <path d="M58 98 C44 77 20 62 11 71 C7 76 17 87 30 92 C16 91 10 99 17 104 C24 108 36 105 44 104 C29 109 25 117 33 120 C41 122 50 115 56 111 C49 119 48 126 55 126 C61 126 65 116 66 108 Z"
            fill="url(#hachiwareWingGrad5)" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
          <path d="M54 96 C41 83 26 74 18 76 M51 101 C37 98 26 98 21 100"
            fill="none" stroke="#ffd166" stroke-width="1.4" stroke-linecap="round"/>
          <animateTransform attributeName="transform" type="rotate"
            values="0 58 102;-13 58 102;4 58 102;0 58 102" dur="1.45s" repeatCount="indefinite"/>
        </g>
        <g>
          <path d="M122 98 C136 77 160 62 169 71 C173 76 163 87 150 92 C164 91 170 99 163 104 C156 108 144 105 136 104 C151 109 155 117 147 120 C139 122 130 115 124 111 C131 119 132 126 125 126 C119 126 115 116 114 108 Z"
            fill="url(#hachiwareWingGrad5)" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
          <path d="M126 96 C139 83 154 74 162 76 M129 101 C143 98 154 98 159 100"
            fill="none" stroke="#ffd166" stroke-width="1.4" stroke-linecap="round"/>
          <animateTransform attributeName="transform" type="rotate"
            values="0 122 102;13 122 102;-4 122 102;0 122 102" dur="1.45s" repeatCount="indefinite"/>
        </g>
      </g>
      <!-- Billowing royal sapphire-blue & gold velvet cape -->
      <g>
        <path d="M56 103 C41 119 27 137 31 151 C49 160 70 156 90 158 C110 156 131 160 149 151 C153 137 139 119 124 103 Z"
          fill="url(#hachiwareCapeGrad5)" stroke="#000000" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M33 147 C51 156 70 152 90 154 C110 152 129 156 147 147"
          fill="none" stroke="#ffd166" stroke-width="3.0" stroke-linecap="round"/>
        <animateTransform attributeName="transform" type="rotate"
          values="-1.8 90 103;1.8 90 103;-1.8 90 103" dur="1.8s" repeatCount="indefinite"/>
      </g>
      <!-- Wagging authentic dusty sky-blue Hachiware cat tail -->
      <g>
        <path d="M118 128 C129 127 138 122 140 116 C141 112 135 111 130 116 C126 120 122 122 118 122 Z"
          fill="#75a2b7" stroke="#000000" stroke-width="2.8" stroke-linejoin="round"/>
        <animateTransform attributeName="transform" type="rotate"
          values="-5 119 125;8 119 125;-5 119 125" dur="1.2s" repeatCount="indefinite"/>
      </g>
      <!-- Brand-new floating Hachiware body & pointed cat ears -->
      <g stroke="#000000" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round">
        <path d="M59 49 C61 35 69 31 76 42 C81 47 85 48 90 48 C95 48 99 47 104 42 C111 31 119 35 121 49 C129 57 133 70 131 85 C130 95 125 103 118 107 C126 109 134 114 132 119 C130 123 123 120 118 118 L118 131 C118 137 115 144 110 144 C105 144 104 138 104 134 C96 136 84 136 76 134 C76 138 75 144 70 144 C65 144 62 137 62 131 L62 118 C57 120 50 123 48 119 C46 114 54 109 62 107 C55 103 50 95 49 85 C47 70 51 57 59 49 Z"
          fill="#ffffff"/>
        <path d="M50 67 C63 70 76 68 90 56 C104 68 117 70 130 67 L130 28 L50 28 Z"
          fill="#75a2b7" stroke="none" clip-path="url(#hwHeadClip5)"/>
        <path d="M52 67 C64 70 76 67 90 56 C104 67 116 70 128 67" fill="none" stroke="#000000" stroke-width="2.9"/>
        <path d="M52 67 C54 58 56 52 59 49 C61 35 69 31 76 42 C81 47 85 48 90 48 C95 48 99 47 104 42 C111 31 119 35 121 49 C124 52 126 58 128 67"
          fill="none" stroke="#000000" stroke-width="3.0"/>
        <path d="M62 108 Q71 116 81 111 Q90 117 99 111 Q109 116 118 108"
          fill="none" stroke="#000000" stroke-width="2.1"/>
        <path d="M63 107 Q71 114 81 110 Q90 115 99 110 Q109 114 117 107"
          fill="none" stroke="#ffd166" stroke-width="1.6"/>
      </g>
      <!-- 100% authentic original hachiware-svg eyes, dot brows & /// cheeks -->
      <g>
        <ellipse cx="75.5" cy="81.0" rx="5.6" ry="6.2" fill="#000000"/>
        <ellipse cx="76.2" cy="79.3" rx="1.9" ry="2.5" fill="#ffffff"/>
        <rect x="73.2" y="83.5" width="4.8" height="1.5" rx="0.75" fill="#ffffff"/>
        <circle cx="75.5" cy="71.8" r="1.4" fill="#000000"/>
        <ellipse cx="104.5" cy="81.0" rx="5.6" ry="6.2" fill="#000000"/>
        <ellipse cx="105.2" cy="79.3" rx="1.9" ry="2.5" fill="#ffffff"/>
        <rect x="102.2" y="83.5" width="4.8" height="1.5" rx="0.75" fill="#ffffff"/>
        <circle cx="104.5" cy="71.8" r="1.4" fill="#000000"/>
        <ellipse cx="62.5" cy="90.5" rx="7.6" ry="4.8" fill="#fdbec7"/>
        <path d="M58.8 92.7 L60.3 88.3 M62.2 92.7 L63.7 88.3 M65.6 92.7 L67.1 88.3"
          stroke="#000000" stroke-width="1.65" stroke-linecap="round"/>
        <ellipse cx="117.5" cy="90.5" rx="7.6" ry="4.8" fill="#fdbec7"/>
        <path d="M113.8 92.7 L115.3 88.3 M117.2 92.7 L118.7 88.3 M120.6 92.7 L122.1 88.3"
          stroke="#000000" stroke-width="1.65" stroke-linecap="round"/>
      </g>
      <!-- Brand-new animated shimmering puking waterfall & glowing magical puddle -->
      <g id="hachiware-puke-waterfall">
        <ellipse cx="87" cy="156" rx="22" ry="6.2" fill="#ffd166" opacity="0.40">
          <animate attributeName="rx" values="19;25;19" dur="1.1s" repeatCount="indefinite"/>
          <animate attributeName="opacity" values="0.26;0.54;0.26" dur="1.1s" repeatCount="indefinite"/>
        </ellipse>
        <path d="M85.5 93.5 C84.2 111 81.8 131 79.6 150 C74.5 151 71.5 154 74.5 156.5 C79.5 159.5 95.5 159.5 100.5 156.2 C103.5 154 100.2 151 95.2 150 C94.2 131 94.0 111 94.2 93.5 Z"
          fill="url(#hachiwarePukeGrad5)" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
        <g stroke="#8a7a5c" stroke-width="1.35" stroke-linecap="round" opacity="0.72">
          <path d="M87.5 100 L86.7 107 M90.2 101 L89.5 106">
            <animateTransform attributeName="transform" type="translate" values="0 0;-2 42" dur="0.9s" repeatCount="indefinite"/>
            <animate attributeName="opacity" values="0;0.85;0.85;0" dur="0.9s" repeatCount="indefinite"/>
          </path>
          <path d="M88.8 100 L88.0 107 M91.4 102 L90.8 107">
            <animateTransform attributeName="transform" type="translate" values="0 0;-2 42" dur="0.9s" begin="0.45s" repeatCount="indefinite"/>
            <animate attributeName="opacity" values="0;0.85;0.85;0" dur="0.9s" begin="0.45s" repeatCount="indefinite"/>
          </path>
        </g>
        <path d="M89 102 L90.5 106 L94.5 107.5 L90.5 109 L89 113 L87.5 109 L83.5 107.5 L87.5 106 Z" fill="#ffd166">
          <animate attributeName="opacity" values="0;1;0.9;0" dur="0.95s" repeatCount="indefinite"/>
          <animateTransform attributeName="transform" type="translate" values="0 -2;-3 40" dur="0.95s" repeatCount="indefinite"/>
        </path>
        <path d="M87 104 L88.2 107 L91.2 108.2 L88.2 109.4 L87 112.4 L85.8 109.4 L82.8 108.2 L85.8 107 Z" fill="#52d1ff">
          <animate attributeName="opacity" values="0;1;0.9;0" dur="0.95s" begin="0.48s" repeatCount="indefinite"/>
          <animateTransform attributeName="transform" type="translate" values="1 -2;-3 38" dur="0.95s" begin="0.48s" repeatCount="indefinite"/>
        </path>
        <circle cx="74" cy="153" r="2.2" fill="#ffd166">
          <animate attributeName="opacity" values="0;1;0" dur="0.88s" repeatCount="indefinite"/>
          <animateTransform attributeName="transform" type="translate" values="4 0;-9 -10" dur="0.88s" repeatCount="indefinite"/>
        </circle>
        <circle cx="100" cy="153" r="2.2" fill="#ff99d6">
          <animate attributeName="opacity" values="0;1;0" dur="0.88s" begin="0.3s" repeatCount="indefinite"/>
          <animateTransform attributeName="transform" type="translate" values="-4 0;9 -11" dur="0.88s" begin="0.3s" repeatCount="indefinite"/>
        </circle>
        <circle cx="87" cy="155" r="2.0" fill="#52d1ff">
          <animate attributeName="opacity" values="0;1;0" dur="0.82s" begin="0.6s" repeatCount="indefinite"/>
          <animateTransform attributeName="transform" type="translate" values="0 0;-1 -13" dur="0.82s" begin="0.6s" repeatCount="indefinite"/>
        </circle>
        <path d="M81.5 91.0 C82.2 95.8 88.2 95.8 90 90.8 C91.8 95.8 97.8 95.8 98.5 91.0 M90 88.0 L90 91.0"
          fill="none" stroke="#000000" stroke-width="2.9" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
      <!-- Ornate jeweled royal golden crown -->
      <g>
        <path d="M73 46 L70 28 L81.5 36 L90 21 L98.5 36 L110 28 L107 46 Z"
          fill="#ffd166" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
        <path d="M74.5 42 H105.5" stroke="#fff4b8" stroke-width="1.6" stroke-linecap="round"/>
        <circle cx="90" cy="37.5" r="2.6" fill="#ff5c9c" stroke="#000000" stroke-width="0.9"/>
        <circle cx="81" cy="39.5" r="1.9" fill="#52d1ff" stroke="#000000" stroke-width="0.8"/>
        <circle cx="99" cy="39.5" r="1.9" fill="#52d1ff" stroke="#000000" stroke-width="0.8"/>
        <circle cx="70" cy="27" r="1.9" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
        <circle cx="90" cy="20" r="2.2" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
        <circle cx="110" cy="27" r="1.9" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
        <path d="M104 15 L105.6 19.4 L110 21 L105.6 22.6 L104 27 L102.4 22.6 L98 21 L102.4 19.4 Z" fill="#ffffff">
          <animate attributeName="opacity" values="0.2;1;0.2" dur="1.1s" repeatCount="indefinite"/>
        </path>
      </g>
    </g>"""


def sprite_layer_svg(webp_uri: str, inner_anim: str, strip_frames: int = 1, frame_size: int = 180) -> str:
    """Render an animated sprite image layer for stages 1..4."""
    return f"""      <g>
        <image x="10" y="10" width="160" height="160" xlink:href="{webp_uri}"/>{inner_anim}
      </g>"""


def render_stage_svg(stage: int, webp_uri: str, strip_frames: int = 1) -> str:
    meta = STAGE_META[stage]
    back, outer_anim, inner_anim, front = stage_effects_svg(stage)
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

    if stage == 5:
        character_layer = stage5_pure_vector_hachiware_svg()
    else:
        sprite_markup = sprite_layer_svg(webp_uri, inner_anim, strip_frames=strip_frames)
        character_layer = f"""
    <g>{outer_anim}
{sprite_markup}
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="Hachiware {meta['code']} {meta['title']}">
  <title>Hachiware {meta['code']} · {meta['title']} ({meta['ko']})</title>
  <defs>{grad}
  </defs>
  <g id="hachiware-stage-{stage}">{back}{character_layer}{front}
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
        if stage == 5:
            character_layer = stage5_pure_vector_hachiware_svg()
        else:
            sprite_markup = sprite_layer_svg(
                stage_uris[stage], inner_anim, strip_frames=stage_strip_frames.get(stage, 1)
            )
            character_layer = f"""
        <g>{outer_anim}
{sprite_markup}
        </g>"""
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
      <g>{back}{character_layer}{front}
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
