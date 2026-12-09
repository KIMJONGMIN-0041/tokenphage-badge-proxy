#!/usr/bin/env python3
"""Build transparent 5-frame walk+stage atlases and animated SVGs for Rakko LV.1-5."""

from __future__ import annotations

import argparse
import base64
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "rakko"
SPRITES_DIR = ASSETS_DIR / "sprites"
ATLAS_DIR = ASSETS_DIR / "atlas"

CELL_PX = 240  # High-DPI retina cell size inside each 5-frame atlas (5 * 240 = 1200x240)
STAGE_VIEW = 180  # Logical SVG coordinate cell size (5 * 180 = 900x180)

STAGE_META = {
    1: {
        "code": "LV.1",
        "title": "RESTING",
        "ko": "휴식 중",
        "accent": "#9b8ec4",
        "glow": "#9b8ec4",
        "fill_ratio": 0.86,
        "y_offset": 8,
        "walk_fill": 0.80,
        "walk_y": 6,
    },
    2: {
        "code": "LV.2",
        "title": "WARMING UP",
        "ko": "워밍업",
        "accent": "#b89ce8",
        "glow": "#b89ce8",
        "fill_ratio": 0.80,
        "y_offset": 4,
        "walk_fill": 0.80,
        "walk_y": 6,
    },
    3: {
        "code": "LV.3",
        "title": "FOCUSED",
        "ko": "집중 코딩",
        "accent": "#D08BF5",
        "glow": "#D08BF5",
        "fill_ratio": 0.86,
        "y_offset": 4,
        "walk_fill": 0.82,
        "walk_y": 6,
    },
    4: {
        "code": "LV.4",
        "title": "OVERDRIVE",
        "ko": "풀파워 몰입",
        "accent": "#f082c8",
        "glow": "#D08BF5",
        "fill_ratio": 0.90,
        "y_offset": 2,
        "walk_fill": 0.88,
        "walk_y": 6,
    },
    5: {
        "code": "LV.5",
        "title": "AWAKENED",
        "ko": "최강의 1위 용사",
        "accent": "#ffd166",
        "glow": "#ffd166",
        "fill_ratio": 0.90,
        "y_offset": 2,
        "walk_fill": 0.90,
        "walk_y": 4,
    },
}


def remove_chroma_green(image: Image.Image) -> Image.Image:
    """Remove pure #00FF00 chroma-key background with smooth alpha & green-spill unmixing."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    max_rb = np.maximum(r, b)
    green_excess = g - max_rb

    raw_bg = (green_excess > 45.0) & (g > 110.0)
    raw_bg = ndimage.binary_opening(raw_bg, iterations=1) | (green_excess > 90.0)
    # Keep exterior border-connected green AND bright pure-chroma enclosed holes (g>200, green_excess>120),
    # while protecting natural muted green accents (e.g. strawberry calyx leaves) inside the sprite!
    labeled_bg, num_bg = ndimage.label(raw_bg)
    border_labels = set(np.unique(np.concatenate([
        labeled_bg[0, :], labeled_bg[-1, :], labeled_bg[:, 0], labeled_bg[:, -1],
    ]))) - {0}
    exterior_bg = np.isin(labeled_bg, list(border_labels))
    pure_chroma_hole = (green_excess > 120.0) & (g > 200.0)
    definite_bg = exterior_bg | pure_chroma_hole

    dist_from_bg = ndimage.distance_transform_edt(~definite_bg)
    edge_band = (~definite_bg) & (dist_from_bg <= 3.5)

    alpha = np.where(definite_bg, 0.0, 1.0).astype(np.float32)
    fringe_alpha = np.clip(1.0 - (green_excess - 8.0) / 52.0, 0.0, 1.0)
    alpha = np.where(edge_band & (green_excess > 8.0), fringe_alpha, alpha)

    safe_a = np.maximum(alpha, 0.08)
    unmix_mask = edge_band & (alpha > 0.0) & (alpha < 0.999)
    r_out = np.where(unmix_mask, np.clip(r / safe_a, 0.0, 255.0), r)
    b_out = np.where(unmix_mask, np.clip(b / safe_a, 0.0, 255.0), b)
    g_unmixed = (g - 255.0 * (1.0 - alpha)) / safe_a
    g_out = np.where(unmix_mask, np.clip(np.minimum(g_unmixed, np.maximum(r_out, b_out)), 0.0, 255.0), g)
    inner_despill = (dist_from_bg <= 4.5) & (green_excess > 4.0) & (~definite_bg)
    g_out = np.where(inner_despill, np.minimum(g_out, np.maximum(r_out, b_out)), g_out)

    transparent = alpha < 0.04
    alpha = np.where(transparent, 0.0, alpha)
    r_out = np.where(transparent, 0.0, r_out)
    g_out = np.where(transparent, 0.0, g_out)
    b_out = np.where(transparent, 0.0, b_out)

    rgba = np.stack([r_out, g_out, b_out, alpha * 255.0], axis=-1).round().astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def normalize_sprite(
    rgba: Image.Image,
    canvas_size: int = CELL_PX,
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


def split_walk_strip(strip_path: Path, fill_ratio: float, y_offset: int) -> tuple[Image.Image, Image.Image]:
    """Split a 2-frame horizontal chroma-green walk strip into normalized Frame A and Frame B."""
    with Image.open(strip_path) as img:
        w, h = img.size
        left = remove_chroma_green(img.crop((0, 0, w // 2, h)))
        right = remove_chroma_green(img.crop((w // 2, 0, w, h)))
    frame_a = normalize_sprite(left, canvas_size=CELL_PX, fill_ratio=fill_ratio, y_offset=y_offset)
    frame_b = normalize_sprite(right, canvas_size=CELL_PX, fill_ratio=fill_ratio, y_offset=y_offset)
    return frame_a, frame_b


def build_stage_atlas(front: Image.Image, walk_a: Image.Image, walk_b: Image.Image) -> Image.Image:
    """Assemble 5-frame horizontal atlas: [0: front, 1: walkR-A, 2: walkR-B, 3: walkL-A, 4: walkL-B]."""
    walk_l_a = ImageOps.mirror(walk_a)
    walk_l_b = ImageOps.mirror(walk_b)
    atlas = Image.new("RGBA", (CELL_PX * 5, CELL_PX), (0, 0, 0, 0))
    for idx, frame in enumerate((front, walk_a, walk_b, walk_l_a, walk_l_b)):
        atlas.paste(frame, (idx * CELL_PX, 0), frame)
    return atlas


def to_webp_data_uri(image: Image.Image, quality: int = 90) -> tuple[bytes, str]:
    buf = BytesIO()
    image.save(buf, format="WEBP", quality=quality, method=6)
    raw = buf.getvalue()
    return raw, "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")


def build_card_patrol_animation() -> tuple[str, str]:
    """Return SMIL <animateTransform> markup for (outer_patrol_translate, inner_atlas_frame_switch)."""
    total_ms = 14400
    outer_pts = [
        (0, "0 0"),
        (1000, "0 -2"),
        (2000, "0 0"),
        (3000, "0 -2"),
        (4000, "0 0"),
        (5600, "14 0"),
        (6600, "14 -2"),
        (7600, "14 0"),
        (10800, "-14 0"),
        (11800, "-14 -2"),
        (12800, "-14 0"),
        (14400, "0 0"),
    ]
    outer_vals = ";".join(v for _, v in outer_pts)
    outer_times = ";".join(f"{t / total_ms:.6f}" for t, _ in outer_pts)
    outer_anim = (
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="{outer_vals}" keyTimes="{outer_times}" dur="{total_ms}ms" repeatCount="indefinite"/>'
    )

    frame_events: list[tuple[int, int]] = [(0, 0)]
    for step, ms in enumerate(range(4000, 5600, 240)):
        frame_events.append((ms, 1 if step % 2 == 0 else 2))
    frame_events.append((5600, 0))
    for step, ms in enumerate(range(7600, 10800, 240)):
        frame_events.append((ms, 3 if step % 2 == 0 else 4))
    frame_events.append((10800, 0))
    for step, ms in enumerate(range(12800, 14400, 240)):
        frame_events.append((ms, 1 if step % 2 == 0 else 2))

    frame_vals = ";".join(f"{-STAGE_VIEW * f} 0" for _, f in frame_events)
    frame_times = ";".join(f"{t / total_ms:.6f}" for t, _ in frame_events)
    inner_anim = (
        f'<animateTransform attributeName="transform" type="translate" calcMode="discrete" '
        f'values="{frame_vals}" keyTimes="{frame_times}" dur="{total_ms}ms" repeatCount="indefinite"/>'
    )
    return outer_anim, inner_anim


def stage_effects_svg(stage: int) -> tuple[str, str]:
    """Return (back_layer_svg, front_layer_svg) in 180x180 coordinates."""
    if stage == 1:
        back = """
    <ellipse cx="90" cy="128" rx="54" ry="18" fill="#9b8ec4" opacity="0.16">
      <animate attributeName="opacity" values="0.10;0.20;0.10" dur="4.2s" repeatCount="indefinite"/>
      <animate attributeName="rx" values="52;56;52" dur="4.2s" repeatCount="indefinite"/>
    </ellipse>"""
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
        return back, front

    if stage == 2:
        back = """
    <circle cx="90" cy="96" r="56" fill="url(#rakkoGlow2)" opacity="0.30">
      <animate attributeName="r" values="53;58;53" dur="3.4s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.22;0.36;0.22" dur="3.4s" repeatCount="indefinite"/>
    </circle>"""
        front = """
    <g fill="#D08BF5">
      <path d="M142 38 L144 43 L149 45 L144 47 L142 52 L140 47 L135 45 L140 43 Z" opacity="0.8">
        <animate attributeName="opacity" values="0.2;0.95;0.2" dur="2.6s" repeatCount="indefinite"/>
      </path>
      <circle cx="38" cy="48" r="2.2" fill="#f3d9ff" opacity="0.7">
        <animate attributeName="opacity" values="0.15;0.85;0.15" dur="2.2s" begin="0.8s" repeatCount="indefinite"/>
      </circle>
    </g>"""
        return back, front

    if stage == 3:
        back = """
    <circle cx="90" cy="94" r="60" fill="url(#rakkoGlow3)" opacity="0.40">
      <animate attributeName="r" values="57;63;57" dur="2.4s" repeatCount="indefinite"/>
    </circle>"""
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
        return back, front

    if stage == 4:
        back = """
    <circle cx="90" cy="92" r="66" fill="url(#rakkoGlow4)" opacity="0.52">
      <animate attributeName="r" values="61;70;61" dur="1.3s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.40;0.64;0.40" dur="1.3s" repeatCount="indefinite"/>
    </circle>
    <circle cx="90" cy="92" r="68" fill="none" stroke="#D08BF5" stroke-width="1.5" stroke-dasharray="10 12" opacity="0.42">
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="10s" repeatCount="indefinite"/>
    </circle>"""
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
        return back, front

    # LV.5 ULTRA-GLORIOUS SUPER MAGICAL PHANTOM #1 HUNTER EFFECTS:
    # 24-ray golden & rose-gold sunburst + double counter-rotating ornate magic circles +
    # orbiting golden crest diamonds + drifting crimson rose petals + 8 twinkling diamond stars!
    rays = []
    for angle in range(0, 360, 15):
        major = angle % 45 == 0
        medium = angle % 30 == 0
        y1 = 4 if major else (9 if medium else 14)
        y2 = 24 if major else (22 if medium else 23)
        color = "#ffd166" if major else ("#ff5c82" if medium else "#D08BF5")
        width = "2.4" if major else ("1.8" if medium else "1.2")
        rays.append(
            f'      <line x1="90" y1="{y1}" x2="90" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" transform="rotate({angle} 90 92)"/>'
        )
    rays_markup = "\n".join(rays)

    nodes = []
    for angle in range(0, 360, 45):
        fill = "#ffd166" if angle % 90 == 0 else "#ff5c82"
        nodes.append(
            f'      <polygon points="90,19 93.2,23 90,27 86.8,23" fill="{fill}" transform="rotate({angle} 90 92)"/>'
        )
    nodes_markup = "\n".join(nodes)

    back = f"""
    <circle cx="90" cy="92" r="82" fill="url(#rakkoGlow5)" opacity="0.82">
      <animate attributeName="r" values="76;85;76" dur="2.0s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.68;0.92;0.68" dur="2.0s" repeatCount="indefinite"/>
    </circle>
    <g opacity="0.92">
      <circle cx="90" cy="92" r="69" fill="none" stroke="#ffd166" stroke-width="2.2" stroke-dasharray="18 7 5 7"/>
{nodes_markup}
      <animateTransform attributeName="transform" type="rotate" from="0 90 92" to="360 90 92" dur="18s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.85">
      <circle cx="90" cy="92" r="59" fill="none" stroke="#ff5c82" stroke-width="1.8" stroke-dasharray="10 6 3 6"/>
      <circle cx="90" cy="92" r="53" fill="none" stroke="#D08BF5" stroke-width="1.3" stroke-dasharray="4 6" opacity="0.8"/>
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="13s" repeatCount="indefinite"/>
    </g>
    <g opacity="0.90">
{rays_markup}
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="26s" repeatCount="indefinite"/>
    </g>"""
    front = """
    <g>
      <path d="M22 64 C26 62 28 67 23 71 C19 68 19 64 22 64 Z" fill="#ff5c82" opacity="0.9">
        <animate attributeName="opacity" values="0;0.95;0" dur="3.0s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 -14;10 26" dur="3.0s" repeatCount="indefinite"/>
      </path>
      <path d="M158 58 C162 56 164 61 159 65 C155 62 155 58 158 58 Z" fill="#ff3b6b" opacity="0.9">
        <animate attributeName="opacity" values="0;0.95;0" dur="2.8s" begin="1.1s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 -12;-12 28" dur="2.8s" begin="1.1s" repeatCount="indefinite"/>
      </path>
      <path d="M148 118 C151 116 153 120 149 124 C146 121 146 118 148 118 Z" fill="#ff85a2" opacity="0.85">
        <animate attributeName="opacity" values="0;0.9;0" dur="3.2s" begin="0.5s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 -10;-8 22" dur="3.2s" begin="0.5s" repeatCount="indefinite"/>
      </path>
      <path d="M24 30 L27.5 38 L35.5 41.5 L27.5 45 L24 53 L20.5 45 L12.5 41.5 L20.5 38 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.3s" repeatCount="indefinite"/>
      </path>
      <path d="M156 28 L159.5 36 L167.5 39.5 L159.5 43 L156 51 L152.5 43 L144.5 39.5 L152.5 36 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.3s" begin="0.65s" repeatCount="indefinite"/>
      </path>
      <path d="M20 134 L22.5 140 L28.5 142.5 L22.5 145 L20 151 L17.5 145 L11.5 142.5 L17.5 140 Z" fill="#fff2b2">
        <animate attributeName="opacity" values="0.2;1;0.2" dur="1.5s" begin="0.3s" repeatCount="indefinite"/>
      </path>
      <path d="M160 132 L162.5 138 L168.5 140.5 L162.5 143 L160 149 L157.5 143 L151.5 140.5 L157.5 138 Z" fill="#ff5c82">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.5s" begin="0.95s" repeatCount="indefinite"/>
      </path>
      <circle cx="42" cy="22" r="2.2" fill="#ffffff">
        <animate attributeName="opacity" values="0.15;1;0.15" dur="1.1s" begin="0.2s" repeatCount="indefinite"/>
      </circle>
      <circle cx="138" cy="20" r="2.4" fill="#ffd166">
        <animate attributeName="opacity" values="0.2;1;0.2" dur="1.2s" begin="0.8s" repeatCount="indefinite"/>
      </circle>
    </g>"""
    return back, front


def render_stage_svg(stage: int, atlas_uri: str) -> str:
    meta = STAGE_META[stage]
    back, front = stage_effects_svg(stage)
    outer_anim, inner_anim = build_card_patrol_animation()
    if stage == 4:
        grad = """
    <radialGradient id="rakkoGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="#ff6b8b" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""
    elif stage == 5:
        grad = """
    <radialGradient id="rakkoGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd166" stop-opacity="0.82"/>
      <stop offset="38%" stop-color="#ff5c82" stop-opacity="0.48"/>
      <stop offset="72%" stop-color="#D08BF5" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""
    else:
        grad = f"""
    <radialGradient id="rakkoGlow{stage}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{meta['glow']}" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="{meta['glow']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="Rakko {meta['code']} {meta['title']}">
  <title>Rakko {meta['code']} · {meta['title']} ({meta['ko']})</title>
  <defs>{grad}
  </defs>
  <g id="rakko-stage-{stage}">{back}
    <g>
      {outer_anim}
      <svg x="0" y="0" width="180" height="180" viewBox="0 0 180 180" overflow="hidden">
        <image width="900" height="180" xlink:href="{atlas_uri}">
          {inner_anim}
        </image>
      </svg>
    </g>{front}
  </g>
</svg>
"""


def build_showcase_svg(stage_atlas_uris: dict[int, str]) -> str:
    width, height = 960, 274
    outer_anim, inner_anim = build_card_patrol_animation()
    panels = []
    for stage in range(1, 6):
        meta = STAGE_META[stage]
        x = 20 + (stage - 1) * 186
        back, front = stage_effects_svg(stage)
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
          {outer_anim}
          <svg x="0" y="0" width="180" height="180" viewBox="0 0 180 180" overflow="hidden">
            <image width="900" height="180" xlink:href="{stage_atlas_uris[stage]}">
              {inner_anim}
            </image>
          </svg>
        </g>{front}
      </g>
    </svg>
    <text x="88" y="174" text-anchor="middle" fill="{meta['accent']}" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="11" font-weight="700">{meta['code']} · {meta['title']}</text>
    <text x="88" y="189" text-anchor="middle" fill="#afafb4" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="9.5">{meta['ko']}</text>
    <g>{dots_svg}</g>
  </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Rakko 5-Stage Weekly Effort Evolution">
  <title>Rakko 5-Stage Weekly Effort Evolution (with walking motion)</title>
  <defs>
    <radialGradient id="rakkoGlow2" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#b89ce8" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="#b89ce8" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="rakkoGlow3" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="#D08BF5" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="rakkoGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="#ff6b8b" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="rakkoGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffd166" stop-opacity="0.82"/>
      <stop offset="38%" stop-color="#ff5c82" stop-opacity="0.48"/>
      <stop offset="72%" stop-color="#D08BF5" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="{width}" height="{height}" rx="12" fill="#242426"/>
  <path d="M0 32V12A12 12 0 0 1 12 0H{width - 12}A12 12 0 0 1 {width} 12V32Z" fill="#343437"/>
  <path d="M0 31.5H{width}" stroke="#4c4c50"/>
  <circle cx="18" cy="16" r="5" fill="#ff5f57"/>
  <circle cx="34" cy="16" r="5" fill="#febc2e"/>
  <circle cx="50" cy="16" r="5" fill="#28c840"/>
  <text x="{width // 2}" y="20" text-anchor="middle" fill="#d5d5d8" font-family="'SF Mono',Menlo,Consolas,monospace" font-size="12" font-weight="600">Rakko 7-Day Effort Stages (LV.1 - LV.5)</text>
  {"".join(panels)}
</svg>
"""


def main():
    parser = argparse.ArgumentParser(description="Convert Rakko stage + walk images into animated SVGs.")
    parser.add_argument("--front", nargs=5, type=Path, help="5 front stage image paths (LV.1..LV.5)")
    parser.add_argument("--walk", nargs=5, type=Path, help="5 2-frame walk strip paths (LV.1..LV.5)")
    parser.add_argument(
        "--prebuilt-dir",
        type=Path,
        help="Directory containing pre-normalized 240x240 RGBA s{1..5}_front.png, s{1..5}_walk_a.png, s{1..5}_walk_b.png",
    )
    args = parser.parse_args()
    if not args.prebuilt_dir and (not args.front or not args.walk):
        parser.error("Provide either --prebuilt-dir or both --front and --walk.")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)
    ATLAS_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "previews").mkdir(parents=True, exist_ok=True)

    stage_atlas_uris: dict[int, str] = {}
    for stage in range(1, 6):
        meta = STAGE_META[stage]
        if args.prebuilt_dir:
            front_norm = Image.open(args.prebuilt_dir / f"s{stage}_front.png").convert("RGBA")
            walk_a = Image.open(args.prebuilt_dir / f"s{stage}_walk_a.png").convert("RGBA")
            walk_b = Image.open(args.prebuilt_dir / f"s{stage}_walk_b.png").convert("RGBA")
        else:
            front_path = args.front[stage - 1]
            walk_path = args.walk[stage - 1]
            with Image.open(front_path) as img:
                front_rgba = remove_chroma_green(img)
            front_norm = normalize_sprite(
                front_rgba, canvas_size=CELL_PX, fill_ratio=meta["fill_ratio"], y_offset=meta["y_offset"]
            )
            walk_a, walk_b = split_walk_strip(walk_path, fill_ratio=meta["walk_fill"], y_offset=meta["walk_y"])

        front_bytes, _ = to_webp_data_uri(front_norm)
        (SPRITES_DIR / f"stage-{stage}.webp").write_bytes(front_bytes)

        atlas = build_stage_atlas(front_norm, walk_a, walk_b)
        atlas_bytes, atlas_uri = to_webp_data_uri(atlas, quality=88)
        (ATLAS_DIR / f"stage-{stage}.webp").write_bytes(atlas_bytes)
        stage_atlas_uris[stage] = atlas_uri

        svg_out = ASSETS_DIR / f"stage-{stage}.svg"
        svg_out.write_text(render_stage_svg(stage, atlas_uri), encoding="utf-8")
        print(f"Rakko Stage {stage}: atlas={len(atlas_bytes):,}B, svg={svg_out.stat().st_size:,}B -> {svg_out}")

    showcase_path = ROOT / "docs" / "previews" / "rakko-stages.svg"
    showcase_path.write_text(build_showcase_svg(stage_atlas_uris), encoding="utf-8")
    print(f"Rakko Showcase SVG ({showcase_path.stat().st_size:,}B) -> {showcase_path}")


if __name__ == "__main__":
    main()
