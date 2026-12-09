#!/usr/bin/env python3
"""Build transparent 5-frame walk+stage atlases and animated SVGs for Chiikawa LV.1-5 and Hachiware."""

from __future__ import annotations

import argparse
import base64
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets" / "chiikawa"
SPRITES_DIR = ASSETS_DIR / "sprites"
ATLAS_DIR = ASSETS_DIR / "atlas"
HACHIWARE_DIR = ROOT / "assets" / "hachiware"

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
        "walk_fill": 0.78,
        "walk_y": 8,
    },
    2: {
        "code": "LV.2",
        "title": "WARMING UP",
        "ko": "워밍업",
        "accent": "#b89ce8",
        "glow": "#b89ce8",
        "fill_ratio": 0.78,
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
        "fill_ratio": 0.84,
        "y_offset": 4,
        "walk_fill": 0.78,
        "walk_y": 6,
    },
    4: {
        "code": "LV.4",
        "title": "OVERDRIVE",
        "ko": "풀파워 몰입",
        "accent": "#f082c8",
        "glow": "#D08BF5",
        "fill_ratio": 0.88,
        "y_offset": 2,
        "walk_fill": 0.86,
        "walk_y": 6,
    },
    5: {
        "code": "LV.5",
        "title": "AWAKENED",
        "ko": "전설의 각성",
        "accent": "#ffd166",
        "glow": "#D08BF5",
        "fill_ratio": 0.72,
        "y_offset": 4,
        "walk_fill": 0.80,
        "walk_y": 4,
    },
}


def remove_chroma_green(image: Image.Image) -> Image.Image:
    """Remove pure #00FF00 chroma-key background with smooth alpha & green-spill unmixing."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    max_rb = np.maximum(r, b)
    green_excess = g - max_rb

    definite_bg = (green_excess > 45.0) & (g > 110.0)
    definite_bg = ndimage.binary_opening(definite_bg, iterations=1) | (green_excess > 90.0)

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
    # 14.4s loop:
    # 0.0..4.0s: center front pose (frame 0)
    # 4.0..5.6s: walk right (0 -> +14px, alternating frames 1,2)
    # 5.6..7.6s: right pause front pose (frame 0)
    # 7.6..10.8s: walk left (+14px -> -14px, alternating frames 3,4)
    # 10.8..12.8s: left pause front pose (frame 0)
    # 12.8..14.4s: walk right back to center (-14px -> 0, alternating frames 1,2)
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
    # Walk right: 4000..5600
    for step, ms in enumerate(range(4000, 5600, 240)):
        frame_events.append((ms, 1 if step % 2 == 0 else 2))
    frame_events.append((5600, 0))
    # Walk left: 7600..10800
    for step, ms in enumerate(range(7600, 10800, 240)):
        frame_events.append((ms, 3 if step % 2 == 0 else 4))
    frame_events.append((10800, 0))
    # Walk right back to center: 12800..14400
    for step, ms in enumerate(range(12800, 14400, 240)):
        frame_events.append((ms, 1 if step % 2 == 0 else 2))

    frame_vals = ";".join(f"{-STAGE_VIEW * f} 0" for _, f in frame_events)
    frame_times = ";".join(f"{t / total_ms:.6f}" for t, _ in frame_events)
    inner_anim = (
        f'<animateTransform attributeName="transform" type="translate" calcMode="discrete" '
        f'values="{frame_vals}" keyTimes="{frame_times}" dur="{total_ms}ms" repeatCount="indefinite"/>'
    )
    return outer_anim, inner_anim


def stage5_pure_vector_character_svg() -> str:
    """Return brand-new pure-vector Awakened Celestial Royal King Chiikawa (zero recycled sprites)."""
    return """
    <g>
      <animateTransform attributeName="transform" type="translate"
        values="0 2.5;0 -5.0;0 2.5" dur="2.0s" repeatCount="indefinite"/>
      <!-- Sharp dynamic anime aura flame licks surging behind Chiikawa -->
      <g opacity="0.94">
        <path d="M40 150 C26 135 20 116 32 98 C22 86 24 68 38 56 C34 40 44 26 56 38 C56 26 66 24 74 36 C82 32 98 32 106 36 C114 24 124 26 124 38 C136 26 146 40 142 56 C156 68 158 86 148 98 C160 116 154 135 140 150 C120 160 60 160 40 150 Z"
          fill="url(#chiikawaFlameOuter5)" stroke="#ffd166" stroke-width="1.6" stroke-linejoin="round" opacity="0.86">
          <animateTransform attributeName="transform" type="translate"
            values="0 2;0 -3;0 1;0 -2;0 2" dur="1.25s" repeatCount="indefinite"/>
        </path>
        <path d="M52 146 C40 132 38 114 48 98 C40 84 44 68 56 58 C56 44 66 38 76 48 C85 44 95 44 104 48 C114 38 124 44 124 58 C136 68 140 84 132 98 C142 114 140 132 128 146 C112 154 68 154 52 146 Z"
          fill="url(#chiikawaFlameInner5)" opacity="0.88">
          <animateTransform attributeName="transform" type="translate"
            values="0 1;0 -4;0 2;0 1" dur="0.98s" repeatCount="indefinite"/>
        </path>
      </g>
      <!-- Flapping 3-feathered angelic wings -->
      <g>
        <g>
          <path d="M59 98 C45 77 21 62 12 71 C8 76 18 87 31 92 C17 91 11 99 18 104 C25 108 37 105 45 104 C30 109 26 117 34 120 C42 122 51 115 57 111 C50 119 49 126 56 126 C62 126 66 116 67 108 Z"
            fill="url(#chiikawaWingGrad5)" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
          <path d="M55 96 C42 83 27 74 19 76 M52 101 C38 98 27 98 22 100"
            fill="none" stroke="#ffd166" stroke-width="1.4" stroke-linecap="round"/>
          <animateTransform attributeName="transform" type="rotate"
            values="0 59 102;-14 59 102;4 59 102;0 59 102" dur="1.45s" repeatCount="indefinite"/>
        </g>
        <g>
          <path d="M121 98 C135 77 159 62 168 71 C172 76 162 87 149 92 C163 91 169 99 162 104 C155 108 143 105 135 104 C150 109 154 117 146 120 C138 122 129 115 123 111 C130 119 131 126 124 126 C118 126 114 116 113 108 Z"
            fill="url(#chiikawaWingGrad5)" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
          <path d="M125 96 C138 83 153 74 161 76 M128 101 C142 98 153 98 158 100"
            fill="none" stroke="#ffd166" stroke-width="1.4" stroke-linecap="round"/>
          <animateTransform attributeName="transform" type="rotate"
            values="0 121 102;14 121 102;-4 121 102;0 121 102" dur="1.45s" repeatCount="indefinite"/>
        </g>
      </g>
      <!-- Billowing royal lavender-purple & gold velvet cape -->
      <g>
        <path d="M56 103 C41 119 27 137 31 151 C49 160 70 156 90 158 C110 156 131 160 149 151 C153 137 139 119 124 103 Z"
          fill="url(#chiikawaCapeGrad5)" stroke="#000000" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M33 147 C51 156 70 152 90 154 C110 152 129 156 147 147"
          fill="none" stroke="#ffd166" stroke-width="3.0" stroke-linecap="round"/>
        <animateTransform attributeName="transform" type="rotate"
          values="-2.0 90 103;2.0 90 103;-2.0 90 103" dur="1.8s" repeatCount="indefinite"/>
      </g>
      <!-- Brand-new heroic leaping Chiikawa body -->
      <g stroke="#000000" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="121" cy="130" r="5.5" fill="#ffffff"/>
        <path d="M62 55 C59 45 67 42 71 50 C77 48 84 47 90 47 C96 47 103 48 109 50 C113 42 121 45 118 55 C128 62 134 74 132 88 C131 97 126 104 119 108 C127 104 136 98 139 103 C142 108 131 117 121 118 L119 133 C122 139 125 145 119 147 C114 149 110 143 108 139 C98 142 82 142 73 139 C70 144 65 149 60 146 C55 143 60 137 62 133 L61 118 C52 117 41 108 44 103 C47 98 55 104 62 108 C54 104 49 97 48 88 C46 74 52 62 62 55 Z"
          fill="#ffffff"/>
        <path d="M62 108 Q71 116 81 111 Q90 117 99 111 Q109 116 118 108"
          fill="none" stroke="#000000" stroke-width="2.1"/>
        <path d="M63 107 Q71 114 81 110 Q90 115 99 110 Q109 114 117 107"
          fill="none" stroke="#ffd166" stroke-width="1.6"/>
        <path d="M90 110 L92 114.5 L96.8 115.2 L93.2 118.4 L94.2 123 L90 120.6 L85.8 123 L86.8 118.4 L83.2 115.2 L88 114.5 Z"
          fill="#ffd166" stroke="#000000" stroke-width="1.4" stroke-linejoin="round"/>
      </g>
      <!-- Radiant Golden-Sakura Awakened Sasumata Scepter held in Chiikawa's right paw -->
      <g>
        <g transform="rotate(14 132 104)">
          <line x1="133" y1="138" x2="133" y2="66" stroke="#000000" stroke-width="6.8" stroke-linecap="round"/>
          <line x1="133" y1="138" x2="133" y2="66" stroke="url(#chiikawaStaffGrad5)" stroke-width="3.4" stroke-linecap="round"/>
          <path d="M123 50 C121 61 126 68 133 68 C140 68 145 61 143 50"
            fill="none" stroke="#000000" stroke-width="6.5" stroke-linecap="round"/>
          <path d="M123 50 C121 61 126 68 133 68 C140 68 145 61 143 50"
            fill="none" stroke="#ffd166" stroke-width="3.2" stroke-linecap="round"/>
          <path d="M133 44 L135.2 50 L141.2 52.2 L135.2 54.4 L133 60.4 L130.8 54.4 L124.8 52.2 L130.8 50 Z"
            fill="#ffd166" stroke="#000000" stroke-width="1.4" stroke-linejoin="round">
            <animate attributeName="opacity" values="0.75;1;0.75" dur="1.0s" repeatCount="indefinite"/>
          </path>
        </g>
        <ellipse cx="131.5" cy="107.5" rx="5.0" ry="4.0" transform="rotate(-18 131.5 107.5)"
          fill="#ffffff" stroke="#000000" stroke-width="2.6"/>
      </g>
      <!-- Authentic Chiikawa ecstatic golden-star eyes, //// blush & joyful open :3 smile -->
      <g>
        <ellipse cx="75.5" cy="80.5" rx="6.0" ry="6.6" fill="#000000"/>
        <path d="M75.5 75.5 L77.0 79.0 L80.5 80.5 L77.0 82.0 L75.5 85.5 L74.0 82.0 L70.5 80.5 L74.0 79.0 Z" fill="#ffd166"/>
        <circle cx="77.8" cy="77.5" r="1.2" fill="#ffffff"/>
        <circle cx="75.5" cy="71.2" r="1.35" fill="#000000"/>
        <ellipse cx="104.5" cy="80.5" rx="6.0" ry="6.6" fill="#000000"/>
        <path d="M104.5 75.5 L106.0 79.0 L109.5 80.5 L106.0 82.0 L104.5 85.5 L103.0 82.0 L99.5 80.5 L103.0 79.0 Z" fill="#ffd166"/>
        <circle cx="106.8" cy="77.5" r="1.2" fill="#ffffff"/>
        <circle cx="104.5" cy="71.2" r="1.35" fill="#000000"/>
        <ellipse cx="62.0" cy="90.0" rx="8.0" ry="4.8" fill="#fdbec7"/>
        <path d="M57.2 92.1 L58.6 87.9 M60.1 92.1 L61.5 87.9 M63.0 92.1 L64.4 87.9 M65.9 92.1 L67.3 87.9"
          stroke="#000000" stroke-width="1.45" stroke-linecap="round"/>
        <ellipse cx="118.0" cy="90.0" rx="8.0" ry="4.8" fill="#fdbec7"/>
        <path d="M113.2 92.1 L114.6 87.9 M116.1 92.1 L117.5 87.9 M119.0 92.1 L120.4 87.9 M121.9 92.1 L123.3 87.9"
          stroke="#000000" stroke-width="1.45" stroke-linecap="round"/>
        <path d="M84.5 92.5 C85.2 101.2 94.8 101.2 95.5 92.5 Z" fill="#ff8fab" stroke="#000000" stroke-width="2.4" stroke-linejoin="round"/>
        <path d="M82.0 90.0 C83.0 94.6 88.2 94.4 90.0 90.2 C91.8 94.4 97.0 94.6 98.0 90.0"
          fill="none" stroke="#000000" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
        <line x1="88.2" y1="102.8" x2="91.8" y2="102.8" stroke="#000000" stroke-width="2.0" stroke-linecap="round"/>
      </g>
      <!-- Ornate jeweled royal golden crown -->
      <g>
        <path d="M73 46 L70 28 L81.5 36 L90 21 L98.5 36 L110 28 L107 46 Z"
          fill="#ffd166" stroke="#000000" stroke-width="2.5" stroke-linejoin="round"/>
        <path d="M74.5 42 H105.5" stroke="#fff4b8" stroke-width="1.6" stroke-linecap="round"/>
        <circle cx="90" cy="37.5" r="2.6" fill="#ff5c9c" stroke="#000000" stroke-width="0.9"/>
        <circle cx="81" cy="39.5" r="1.9" fill="#d08bf5" stroke="#000000" stroke-width="0.8"/>
        <circle cx="99" cy="39.5" r="1.9" fill="#d08bf5" stroke="#000000" stroke-width="0.8"/>
        <circle cx="70" cy="27" r="1.9" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
        <circle cx="90" cy="20" r="2.2" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
        <circle cx="110" cy="27" r="1.9" fill="#fff4b8" stroke="#000000" stroke-width="0.9"/>
        <path d="M104 15 L105.6 19.4 L110 21 L105.6 22.6 L104 27 L102.4 22.6 L98 21 L102.4 19.4 Z" fill="#ffffff">
          <animate attributeName="opacity" values="0.2;1;0.2" dur="1.1s" repeatCount="indefinite"/>
        </path>
      </g>
    </g>"""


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
    <circle cx="90" cy="96" r="56" fill="url(#chiikawaGlow2)" opacity="0.30">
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
    <circle cx="90" cy="94" r="60" fill="url(#chiikawaGlow3)" opacity="0.40">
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
    <circle cx="90" cy="92" r="66" fill="url(#chiikawaGlow4)" opacity="0.52">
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

    # Stage 5: ULTRA-FLASHY AWAKENED — dual celestial magic-circle halo, 24 god-rays, orbiting gems, star shower!
    rays = []
    for angle in range(0, 360, 15):
        if angle % 45 == 0:
            y1, y2, color, width, op = 7, 25, "#ffd166", "2.4", "0.95"
        elif angle % 30 == 0:
            y1, y2, color, width, op = 11, 26, "#ff82c8", "1.8", "0.88"
        else:
            y1, y2, color, width, op = 15, 27, "#D08BF5", "1.35", "0.75"
        rays.append(
            f'      <line x1="90" y1="{y1}" x2="90" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" opacity="{op}" transform="rotate({angle} 90 92)"/>'
        )
    rays_markup = "\n".join(rays)
    orbit_gems = []
    for angle, gem_color in ((0, "#ffd166"), (45, "#ffffff"), (90, "#ff82c8"), (135, "#D08BF5"),
                             (180, "#ffd166"), (225, "#ffffff"), (270, "#ff82c8"), (315, "#D08BF5")):
        orbit_gems.append(
            f'      <polygon points="90,15 93,19.2 90,23.4 87,19.2" fill="{gem_color}" transform="rotate({angle} 90 92)"/>'
        )
    orbit_gems_markup = "\n".join(orbit_gems)
    back = f"""
    <circle cx="90" cy="92" r="80" fill="url(#chiikawaGlow5)" opacity="0.90">
      <animate attributeName="r" values="75;83;75" dur="1.9s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.74;0.96;0.74" dur="1.9s" repeatCount="indefinite"/>
    </circle>
    <circle cx="90" cy="92" r="55" fill="url(#chiikawaCoreGlow5)" opacity="0.78">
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
      <circle cx="90" cy="92" r="61" fill="none" stroke="#D08BF5" stroke-width="2.3" stroke-dasharray="26 8 6 8"/>
      <circle cx="90" cy="92" r="57" fill="none" stroke="#ff82c8" stroke-width="1.0" stroke-dasharray="6 10" opacity="0.82"/>
      <animateTransform attributeName="transform" type="rotate" from="360 90 92" to="0 90 92" dur="18s" repeatCount="indefinite"/>
    </g>"""
    front = """
    <g>
      <!-- Big twinkling 4-point celestial stars -->
      <path d="M22 30 L25.5 38.5 L34 42 L25.5 45.5 L22 54 L18.5 45.5 L10 42 L18.5 38.5 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.2s" repeatCount="indefinite"/>
      </path>
      <path d="M158 28 L161.5 36.5 L170 40 L161.5 43.5 L158 52 L154.5 43.5 L146 40 L154.5 36.5 Z" fill="#ffd166">
        <animate attributeName="opacity" values="0.3;1;0.3" dur="1.2s" begin="0.6s" repeatCount="indefinite"/>
      </path>
      <path d="M20 132 L22.8 138.2 L29 141 L22.8 143.8 L20 150 L17.2 143.8 L11 141 L17.2 138.2 Z" fill="#ff82c8">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.4s" begin="0.3s" repeatCount="indefinite"/>
      </path>
      <path d="M160 130 L162.8 136.2 L169 139 L162.8 141.8 L160 148 L157.2 141.8 L151 139 L157.2 136.2 Z" fill="#D08BF5">
        <animate attributeName="opacity" values="0.25;1;0.25" dur="1.4s" begin="0.9s" repeatCount="indefinite"/>
      </path>
      <path d="M44 16 L46 21 L51 23 L46 25 L44 30 L42 25 L37 23 L42 21 Z" fill="#ffffff">
        <animate attributeName="opacity" values="0.15;1;0.15" dur="1.0s" begin="0.2s" repeatCount="indefinite"/>
      </path>
      <path d="M136 16 L138 21 L143 23 L138 25 L136 30 L134 25 L129 23 L134 21 Z" fill="#ffffff">
        <animate attributeName="opacity" values="0.15;1;0.15" dur="1.0s" begin="0.7s" repeatCount="indefinite"/>
      </path>
      <!-- Rising golden & sakura stardust motes -->
      <circle cx="30" cy="116" r="2.4" fill="#ffd166">
        <animate attributeName="opacity" values="0;1;0" dur="1.5s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 16;-4 -26" dur="1.5s" repeatCount="indefinite"/>
      </circle>
      <circle cx="152" cy="114" r="2.4" fill="#ff82c8">
        <animate attributeName="opacity" values="0;1;0" dur="1.4s" begin="0.5s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 16;4 -28" dur="1.4s" begin="0.5s" repeatCount="indefinite"/>
      </circle>
      <circle cx="48" cy="154" r="2.0" fill="#ffffff">
        <animate attributeName="opacity" values="0;0.95;0" dur="1.6s" begin="0.25s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 10;-3 -22" dur="1.6s" begin="0.25s" repeatCount="indefinite"/>
      </circle>
      <circle cx="132" cy="154" r="2.0" fill="#ffd166">
        <animate attributeName="opacity" values="0;0.95;0" dur="1.5s" begin="0.85s" repeatCount="indefinite"/>
        <animateTransform attributeName="transform" type="translate" values="0 10;3 -22" dur="1.5s" begin="0.85s" repeatCount="indefinite"/>
      </circle>
    </g>"""
    return back, front


def stage5_defs_svg() -> str:
    return """
    <radialGradient id="chiikawaGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4b8" stop-opacity="0.92"/>
      <stop offset="35%" stop-color="#ffd166" stop-opacity="0.72"/>
      <stop offset="68%" stop-color="#D08BF5" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="chiikawaCoreGlow5" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.75"/>
      <stop offset="50%" stop-color="#ff82c8" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="chiikawaFlameOuter5" x1="50%" y1="100%" x2="50%" y2="0%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.88"/>
      <stop offset="50%" stop-color="#ff75b5" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#ffd166" stop-opacity="0.95"/>
    </linearGradient>
    <linearGradient id="chiikawaFlameInner5" x1="50%" y1="100%" x2="50%" y2="0%">
      <stop offset="0%" stop-color="#ff9ed2" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="#ffd166" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#fff8d6" stop-opacity="0.92"/>
    </linearGradient>
    <linearGradient id="chiikawaWingGrad5" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="65%" stop-color="#fff0c2"/>
      <stop offset="100%" stop-color="#f3c4ff"/>
    </linearGradient>
    <linearGradient id="chiikawaCapeGrad5" x1="50%" y1="0%" x2="50%" y2="100%">
      <stop offset="0%" stop-color="#9e5cf6"/>
      <stop offset="58%" stop-color="#cc76f8"/>
      <stop offset="100%" stop-color="#7635e0"/>
    </linearGradient>
    <linearGradient id="chiikawaStaffGrad5" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffe57f"/>
      <stop offset="55%" stop-color="#ff8bc2"/>
      <stop offset="100%" stop-color="#ffd166"/>
    </linearGradient>"""


def render_stage_svg(stage: int, atlas_uri: str) -> str:
    meta = STAGE_META[stage]
    back, front = stage_effects_svg(stage)
    outer_anim, inner_anim = build_card_patrol_animation()
    if stage == 4:
        grad = """
    <radialGradient id="chiikawaGlow4" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#D08BF5" stop-opacity="0.75"/>
      <stop offset="55%" stop-color="#ff6b8b" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""
    elif stage == 5:
        grad = stage5_defs_svg()
    else:
        grad = f"""
    <radialGradient id="chiikawaGlow{stage}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{meta['glow']}" stop-opacity="0.65"/>
      <stop offset="65%" stop-color="{meta['glow']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#29292c" stop-opacity="0"/>
    </radialGradient>"""

    if stage == 5:
        character_layer = stage5_pure_vector_character_svg()
    else:
        character_layer = f"""
    <g>
      {outer_anim}
      <svg x="0" y="0" width="180" height="180" viewBox="0 0 180 180" overflow="hidden">
        <image width="900" height="180" xlink:href="{atlas_uri}">
          {inner_anim}
        </image>
      </svg>
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="Chiikawa {meta['code']} {meta['title']}">
  <title>Chiikawa {meta['code']} · {meta['title']} ({meta['ko']})</title>
  <defs>{grad}
  </defs>
  <g id="chiikawa-stage-{stage}">{back}{character_layer}{front}
  </g>
</svg>
"""


def build_hachiware_standalone_svg() -> None:
    """Build standalone animated assets/hachiware/hachiware.svg from assets/hachiware/grass-sheet.webp."""
    sheet_path = HACHIWARE_DIR / "grass-sheet.webp"
    if not sheet_path.is_file():
        return
    uri = "data:image/webp;base64," + base64.b64encode(sheet_path.read_bytes()).decode("ascii")
    # 5 rows x 8 cols of 96x104: 0=idle(6), 1=runR(8), 2=runL(8), 3=wave(4), 4=jump(5)
    seq = [
        (0, 6, 2),  # idle
        (1, 8, 2),  # walk right
        (3, 4, 2),  # wave
        (2, 8, 2),  # walk left
        (4, 5, 2),  # jump
    ]
    frames = []
    for row, count, reps in seq:
        motion = [f"{-96 * col} {-104 * row}" for col in range(count)]
        frames.extend(motion * reps)
    dur = f"{len(frames) * 0.24:.2f}s"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 96 104" width="180" height="195" overflow="hidden" role="img" aria-label="Animated Hachiware">
  <title>Hachiware (hachiware-svg)</title>
  <image width="768" height="520" xlink:href="{uri}">
    <animateTransform attributeName="transform" type="translate" calcMode="discrete" values="{';'.join(frames)}" dur="{dur}" repeatCount="indefinite"/>
  </image>
</svg>
"""
    out = HACHIWARE_DIR / "hachiware.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Hachiware standalone SVG ({out.stat().st_size:,}B) -> {out}")


def build_showcase_svg(stage_atlas_uris: dict[int, str]) -> str:
    width, height = 960, 274
    outer_anim, inner_anim = build_card_patrol_animation()
    panels = []
    for stage in range(1, 6):
        meta = STAGE_META[stage]
        x = 20 + (stage - 1) * 186
        back, front = stage_effects_svg(stage)
        if stage == 5:
            character_layer = stage5_pure_vector_character_svg()
        else:
            character_layer = f"""
        <g>
          {outer_anim}
          <svg x="0" y="0" width="180" height="180" viewBox="0 0 180 180" overflow="hidden">
            <image width="900" height="180" xlink:href="{stage_atlas_uris[stage]}">
              {inner_anim}
            </image>
          </svg>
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

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Chiikawa 5-Stage Weekly Effort Evolution">
  <title>Chiikawa 5-Stage Weekly Effort Evolution (with walking motion)</title>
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
    </radialGradient>{stage5_defs_svg()}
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
    parser = argparse.ArgumentParser(description="Convert Nano Banana Chiikawa stage + walk images into animated SVGs.")
    parser.add_argument("--front", nargs=5, type=Path, help="5 front stage image paths (LV.1..LV.5)")
    parser.add_argument("--walk", nargs=5, type=Path, help="5 2-frame walk strip paths (LV.1..LV.5)")
    parser.add_argument(
        "--from-existing-atlases",
        action="store_true",
        help="Rebuild stage SVGs and showcase SVG from existing assets/chiikawa/atlas/stage-1..5.webp.",
    )
    args = parser.parse_args()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    SPRITES_DIR.mkdir(parents=True, exist_ok=True)
    ATLAS_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "previews").mkdir(parents=True, exist_ok=True)

    stage_atlas_uris: dict[int, str] = {}
    if args.from_existing_atlases:
        for stage in range(1, 6):
            atlas_bytes = (ATLAS_DIR / f"stage-{stage}.webp").read_bytes()
            atlas_uri = "data:image/webp;base64," + base64.b64encode(atlas_bytes).decode("ascii")
            stage_atlas_uris[stage] = atlas_uri
            svg_out = ASSETS_DIR / f"stage-{stage}.svg"
            svg_out.write_text(render_stage_svg(stage, atlas_uri), encoding="utf-8")
            print(f"Stage {stage}: atlas={len(atlas_bytes):,}B, svg={svg_out.stat().st_size:,}B -> {svg_out}")
    else:
        if not args.front or not args.walk:
            parser.error("Provide --front and --walk (or --from-existing-atlases)")
        for stage, (front_path, walk_path) in enumerate(zip(args.front, args.walk), start=1):
            meta = STAGE_META[stage]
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
            print(f"Stage {stage}: atlas={len(atlas_bytes):,}B, svg={svg_out.stat().st_size:,}B -> {svg_out}")

    build_hachiware_standalone_svg()

    showcase_path = ROOT / "docs" / "previews" / "chiikawa-stages.svg"
    showcase_path.write_text(build_showcase_svg(stage_atlas_uris), encoding="utf-8")
    print(f"Showcase SVG ({showcase_path.stat().st_size:,}B) -> {showcase_path}")


if __name__ == "__main__":
    main()
