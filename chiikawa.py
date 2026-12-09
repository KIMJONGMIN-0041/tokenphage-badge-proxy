"""7-day TokenPhage usage analyzer and 5-stage Chiikawa / Momonga SVG renderer."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"

ASSETS_ROOT = Path(__file__).resolve().parent / "assets"
ASSETS_DIR = ASSETS_ROOT / "chiikawa"
CHIIKAWA_MODE = "chiikawa-stages"
MOMONGA_MODE = "momonga-stages"
STAGE_MODE_RE = re.compile(r"^chiikawa(?:-stages?)?(?:-([1-5]))?$")
CHARACTER_MODE_RE = re.compile(r"^(chiikawa|momonga)(?:-stages?)?(?:-([1-5]))?$")

# Upstream TokenPhage color -> daily activity level (0 = inactive, 1..5 = intensity).
CLAUDE_BAR_LEVELS = {
    "#1e293b": 0,
    "#3a1e10": 1,
    "#6b3a1f": 2,
    "#a55733": 3,
    "#d97757": 4,
    "#ffb38d": 5,
}

GRASS_CELL_LEVELS = {
    "#1c2536": 0,
    "#5a2f1e": 1,
    "#8a3a1f": 2,
    "#c05a30": 3,
    "#e58a5f": 4,
    "#f6c9a8": 5,
}

LEVEL_BAR_COLORS = (
    "#3a3a40",  # 0: inactive
    "#615475",  # 1: light
    "#8366a8",  # 2: steady
    "#a875d4",  # 3: focused
    "#d08bf5",  # 4: overdrive
    "#ffd166",  # 5: peak
)


@dataclass(frozen=True)
class StageInfo:
    stage: int
    code: str
    title: str
    ko_label: str
    description: str
    accent: str
    min_score: int
    max_score: int


STAGES: dict[int, StageInfo] = {
    1: StageInfo(1, "LV.1", "RESTING", "휴식 중", "Recharging energy", "#9b8ec4", 0, 24),
    2: StageInfo(2, "LV.2", "WARMING UP", "워밍업", "Steady warm-up pace", "#b89ce8", 25, 44),
    3: StageInfo(3, "LV.3", "FOCUSED", "집중 코딩", "Diligent coding flow", "#D08BF5", 45, 64),
    4: StageInfo(4, "LV.4", "OVERDRIVE", "풀파워 몰입", "High-intensity grind", "#f082c8", 65, 81),
    5: StageInfo(5, "LV.5", "AWAKENED", "전설의 각성", "Legendary weekly streak", "#ffd166", 82, 100),
}

MOMONGA_STAGES: dict[int, StageInfo] = {
    1: StageInfo(1, "LV.1", "RESTING", "휴식 중", "Recharging energy", "#9ec5e8", 0, 24),
    2: StageInfo(2, "LV.2", "WARMING UP", "워밍업", "Steady warm-up pace", "#9fd5ff", 25, 44),
    3: StageInfo(3, "LV.3", "FOCUSED", "집중 코딩", "Diligent coding flow", "#b6a6ff", 45, 64),
    4: StageInfo(4, "LV.4", "OVERDRIVE", "풀파워 몰입", "High-intensity grind", "#e88cf5", 65, 81),
    5: StageInfo(5, "LV.5", "AWAKENED", "전설의 각성", "Legendary weekly streak", "#ffd166", 82, 100),
}


@dataclass(frozen=True)
class CharacterSpec:
    key: str
    display_name: str
    mode: str
    assets_dir: Path
    panel_id: str
    grass_id: str
    stages: dict[int, StageInfo]


CHARACTERS: dict[str, CharacterSpec] = {
    "chiikawa": CharacterSpec(
        key="chiikawa",
        display_name="Chiikawa",
        mode=CHIIKAWA_MODE,
        assets_dir=ASSETS_ROOT / "chiikawa",
        panel_id="chiikawa-effort-panel",
        grass_id="chiikawa-grass-stage",
        stages=STAGES,
    ),
    "momonga": CharacterSpec(
        key="momonga",
        display_name="Momonga",
        mode=MOMONGA_MODE,
        assets_dir=ASSETS_ROOT / "momonga",
        panel_id="momonga-effort-panel",
        grass_id="momonga-grass-stage",
        stages=MOMONGA_STAGES,
    ),
}


def get_character(character: str = "chiikawa") -> CharacterSpec:
    key = character.strip().lower()
    if key not in CHARACTERS:
        raise ValueError(f"Unsupported stage character: {character}")
    return CHARACTERS[key]


def stage_info_for(stage: int, character: str = "chiikawa") -> StageInfo:
    clamped = max(1, min(5, int(stage)))
    return get_character(character).stages[clamped]


@dataclass(frozen=True)
class WeeklyEffort:
    daily_levels: tuple[int, ...]
    active_days: int
    level_sum: int
    peak_level: int
    score: int
    stage: int
    momentum: str = "STEADY"
    streak_days: int | None = None
    pinned: bool = False

    @property
    def info(self) -> StageInfo:
        return STAGES[self.stage]

    @property
    def next_stage_gap(self) -> int | None:
        if self.stage >= 5:
            return None
        return max(0, STAGES[self.stage + 1].min_score - self.score)


def _svg_tag(name: str) -> str:
    return f"{{{SVG}}}{name}"


def parse_character_spec(spec: str | None) -> tuple[str | None, int | None]:
    """Return (character_key_or_none, pinned_stage_or_none) for a built-in stage character."""
    if not spec:
        return None, None
    value = spec.strip().lower()
    if value in {CHIIKAWA_MODE, "chiikawa", "chiikawa-weekly"}:
        return "chiikawa", None
    if value in {MOMONGA_MODE, "momonga", "momonga-weekly"}:
        return "momonga", None
    match = CHARACTER_MODE_RE.fullmatch(value)
    if match:
        return match.group(1), int(match.group(2)) if match.group(2) else None
    return None, None


def parse_chiikawa_spec(spec: str | None) -> tuple[bool, int | None]:
    """Return (is_chiikawa, pinned_stage_or_none) for a pet parameter."""
    character, stage = parse_character_spec(spec)
    if character == "chiikawa":
        return True, stage
    return False, None


def parse_momonga_spec(spec: str | None) -> tuple[bool, int | None]:
    """Return (is_momonga, pinned_stage_or_none) for a pet parameter."""
    character, stage = parse_character_spec(spec)
    if character == "momonga":
        return True, stage
    return False, None


def stage_from_score(score: int) -> int:
    clamped = max(0, min(100, int(score)))
    for stage in range(5, 0, -1):
        if clamped >= STAGES[stage].min_score:
            return stage
    return 1


def score_weekly_levels(
    levels: list[int] | tuple[int, ...],
    prior_levels: list[int] | tuple[int, ...] | None = None,
    streak_days: int | None = None,
) -> WeeklyEffort:
    """Compute a 0-100 weekly effort score and Stage 1..5 from 7 daily levels (0..5)."""
    window = tuple(max(0, min(5, int(v))) for v in levels[-7:])
    if len(window) < 7:
        window = (0,) * (7 - len(window)) + window

    active_days = sum(1 for v in window if v > 0)
    level_sum = sum(window)
    peak_level = max(window) if window else 0

    intensity_ratio = level_sum / 35.0
    consistency_ratio = active_days / 7.0
    peak_ratio = peak_level / 5.0
    score = round(100.0 * (0.70 * intensity_ratio + 0.20 * consistency_ratio + 0.10 * peak_ratio))
    score = max(0, min(100, score))

    momentum = "STEADY"
    if prior_levels:
        recent_avg = level_sum / 7.0
        prior_avg = sum(prior_levels) / len(prior_levels)
        if recent_avg >= prior_avg + 0.45:
            momentum = "RISING"
        elif recent_avg <= prior_avg - 0.45:
            momentum = "COOLING"

    return WeeklyEffort(
        daily_levels=window,
        active_days=active_days,
        level_sum=level_sum,
        peak_level=peak_level,
        score=score,
        stage=stage_from_score(score),
        momentum=momentum,
        streak_days=streak_days,
    )


def effort_for_stage(stage: int) -> WeeklyEffort:
    """Create a representative WeeklyEffort for a pinned/preview stage (1..5)."""
    stage = max(1, min(5, int(stage)))
    presets = {
        1: (0, 0, 1, 0, 0, 1, 0),
        2: (0, 1, 2, 1, 0, 2, 1),
        3: (1, 2, 2, 3, 2, 3, 2),
        4: (2, 3, 3, 4, 3, 5, 3),
        5: (4, 4, 5, 4, 5, 5, 4),
    }
    base = score_weekly_levels(presets[stage])
    return WeeklyEffort(
        daily_levels=base.daily_levels,
        active_days=base.active_days,
        level_sum=base.level_sum,
        peak_level=base.peak_level,
        score=base.score,
        stage=stage,
        momentum="RISING" if stage >= 4 else "STEADY",
        pinned=True,
    )


def analyze_weekly_from_claude(payload: bytes) -> WeeklyEffort:
    """Analyze the last 7 days from the upstream TokenPhage `claude` SVG 30-day bar chart."""
    root = ET.fromstring(payload)
    activity = root.find(f".//{_svg_tag('g')}[@transform='translate(30, 164)']")
    if activity is None:
        raise ValueError("Missing 30-day activity chart in upstream Claude badge")

    levels: list[int] = []
    for bar in activity.findall(_svg_tag("rect")):
        fill = (bar.get("fill") or "").strip().lower()
        try:
            height = float(bar.get("height") or "0")
        except ValueError:
            height = 0.0
        if fill == "#1e293b" or height <= 1.0:
            levels.append(0)
        elif fill in CLAUDE_BAR_LEVELS:
            levels.append(CLAUDE_BAR_LEVELS[fill])
        else:
            # Fallback from bar height (1..30) if upstream palette ever changes.
            levels.append(min(5, max(1, int((height - 1) // 6) + 1)))

    if not levels:
        raise ValueError("No daily activity bars found in upstream Claude badge")
    return score_weekly_levels(levels[-7:], prior_levels=levels[:-7] or None)


def analyze_weekly_from_grass(payload: bytes) -> WeeklyEffort:
    """Analyze the last 7 days from the upstream TokenPhage `grass-claude` annual heatmap SVG."""
    root = ET.fromstring(payload)
    cells = [
        el
        for el in root.iter(_svg_tag("rect"))
        if el.get("width") == "9" and el.get("height") == "9"
    ]
    if not cells:
        raise ValueError("No heatmap cells found in upstream grass badge")

    levels = [GRASS_CELL_LEVELS.get((cell.get("fill") or "").strip().lower(), 0) for cell in cells]
    streak_days = None
    for text in root.iter(_svg_tag("text")):
        match = re.fullmatch(r"(\d+)-day", (text.text or "").strip())
        if match:
            streak_days = int(match.group(1))
            break

    prior = levels[-30:-7] if len(levels) > 7 else None
    return score_weekly_levels(levels[-7:], prior_levels=prior, streak_days=streak_days)


@lru_cache(maxsize=16)
def _load_stage_svg_template(stage: int, character: str = "chiikawa") -> ET.Element:
    spec = get_character(character)
    path = spec.assets_dir / f"stage-{stage}.svg"
    if not path.is_file():
        raise FileNotFoundError(f"Missing {spec.display_name} stage SVG: {path}")
    return ET.fromstring(path.read_text(encoding="utf-8"))


def build_stage_svg_element(
    stage: int,
    x: int | float,
    y: int | float,
    width: int | float,
    height: int | float,
    character: str = "chiikawa",
) -> ET.Element:
    """Return a cloned nested <svg> element for a built-in character stage 1..5."""
    stage = max(1, min(5, int(stage)))
    element = copy.deepcopy(_load_stage_svg_template(stage, character))
    element.set("x", str(x))
    element.set("y", str(y))
    element.set("width", str(width))
    element.set("height", str(height))
    element.set("overflow", "visible")
    return element


def add_stage_panel(
    parent: ET.Element,
    effort: WeeklyEffort,
    character: str = "chiikawa",
) -> set[ET.Element]:
    """Render the animated character stage + 7-day effort footer in the 182x210 left panel."""
    spec = get_character(character)
    group = ET.SubElement(parent, _svg_tag("g"), {"id": spec.panel_id})
    info = stage_info_for(effort.stage, spec.key)

    # Animated stage illustration
    group.append(build_stage_svg_element(effort.stage, x=19, y=4, width=144, height=144, character=spec.key))

    # Stage headline (e.g. LV.4 · OVERDRIVE)
    ET.SubElement(group, _svg_tag("text"), {
        "x": "91", "y": "162", "text-anchor": "middle",
        "font-size": "10.5", "font-weight": "700", "fill": info.accent,
        "letter-spacing": "0.3",
    }).text = f"{info.code} · {info.title}"

    # 7-day score & active day summary
    ET.SubElement(group, _svg_tag("text"), {
        "x": "91", "y": "176", "text-anchor": "middle",
        "font-size": "8.5", "font-weight": "500", "fill": "#afafb4",
    }).text = f"7D {effort.score}/100 · {effort.active_days}/7 DAYS"

    # 5-stage progress segments
    seg_w, seg_gap = 18, 4
    total_w = 5 * seg_w + 4 * seg_gap
    start_x = (182 - total_w) / 2
    for idx in range(1, 6):
        ET.SubElement(group, _svg_tag("rect"), {
            "x": f"{start_x + (idx - 1) * (seg_w + seg_gap):.1f}",
            "y": "186",
            "width": str(seg_w),
            "height": "4.5",
            "rx": "2.25",
            "fill": info.accent if idx <= effort.stage else "#3d3d44",
        })

    return set(group.iter())


def add_chiikawa_panel(parent: ET.Element, effort: WeeklyEffort) -> set[ET.Element]:
    """Render the animated Chiikawa stage + 7-day effort footer in the 182x210 left panel."""
    return add_stage_panel(parent, effort, character="chiikawa")


def render_weekly_card(
    username: str,
    effort: WeeklyEffort,
    badge_font: str,
    character: str = "chiikawa",
) -> bytes:
    """Render a standalone 560x242 Weekly Effort visualization SVG card for a built-in character."""
    spec = get_character(character)
    info = stage_info_for(effort.stage, spec.key)
    width, height = 560, 242
    root = ET.Element(_svg_tag("svg"), {
        "width": str(width),
        "height": str(height),
        "viewBox": f"0 0 {width} {height}",
        "role": "img",
        "aria-label": f"@{username} 7-day {spec.display_name} effort {info.code} {info.title}",
    })
    ET.SubElement(root, _svg_tag("title")).text = (
        f"@{username} · {spec.display_name} {info.code} {info.title} ({effort.score}/100)"
    )

    # Outer dark macOS card frame
    ET.SubElement(root, _svg_tag("rect"), {
        "width": str(width), "height": str(height), "rx": "12", "fill": "#242426",
    })
    # Title bar
    header = ET.SubElement(root, _svg_tag("g"), {"aria-hidden": "true"})
    ET.SubElement(header, _svg_tag("path"), {
        "d": f"M0 32V12A12 12 0 0 1 12 0H{width - 12}A12 12 0 0 1 {width} 12V32Z",
        "fill": "#343437",
    })
    ET.SubElement(header, _svg_tag("path"), {
        "d": f"M0 31.5H{width}", "stroke": "#4c4c50",
    })
    for cx, color in ((18, "#ff5f57"), (34, "#febc2e"), (50, "#28c840")):
        ET.SubElement(header, _svg_tag("circle"), {
            "cx": str(cx), "cy": "16", "r": "5", "fill": color,
        })
    title = ET.SubElement(header, _svg_tag("text"), {
        "x": str(width // 2), "y": "20", "text-anchor": "middle",
        "fill": "#d5d5d8", "font-size": "12", "font-weight": "600",
    })
    title.text = f"TokenPhage · {spec.display_name} 7-Day Effort"

    body = ET.SubElement(root, _svg_tag("g"), {"transform": "translate(0 32)"})
    # Left panel
    ET.SubElement(body, _svg_tag("path"), {
        "d": "M0 0H182V210H12Q0 210 0 198Z", "fill": "#29292c",
    })
    ET.SubElement(body, _svg_tag("path"), {
        "d": "M182.5 0V210", "stroke": "#414145",
    })
    add_stage_panel(body, effort, character=spec.key)

    # Right analytics panel
    right = ET.SubElement(body, _svg_tag("g"), {"transform": "translate(204 0)"})
    user_label = ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "34", "font-size": "17", "font-weight": "700", "fill": "#ffffff",
    })
    at_span = ET.SubElement(user_label, _svg_tag("tspan"), {"fill": "#D08BF5"})
    at_span.text = "@"
    at_span.tail = username

    # Score badge on top-right
    ET.SubElement(right, _svg_tag("text"), {
        "x": "334", "y": "24", "text-anchor": "end",
        "font-size": "9.5", "font-weight": "600", "fill": "#afafb4", "letter-spacing": "0.6",
    }).text = "7-DAY EFFORT"
    score_el = ET.SubElement(right, _svg_tag("text"), {
        "x": "334", "y": "48", "text-anchor": "end",
        "font-size": "24", "font-weight": "700", "fill": info.accent,
    })
    score_el.text = f"{effort.score}"
    score_unit = ET.SubElement(score_el, _svg_tag("tspan"), {
        "font-size": "12", "fill": "#afafb4", "font-weight": "500",
    })
    score_unit.text = "/100"

    ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "52", "font-size": "10.5", "font-weight": "600", "fill": info.accent,
    }).text = f"{info.code} · {info.title} ({info.ko_label})"

    ET.SubElement(right, _svg_tag("line"), {
        "x1": "0", "y1": "64", "x2": "334", "y2": "64", "stroke": "#3c3c42",
    })

    # 7-day daily bars
    ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "82", "font-size": "10", "font-weight": "600",
        "fill": "#afafb4", "letter-spacing": "0.5",
    }).text = "LAST 7 DAYS ACTIVITY"
    meta_note = f"ACTIVE {effort.active_days}/7d · PEAK L{effort.peak_level}"
    if effort.streak_days:
        meta_note = f"{effort.streak_days}d STREAK · {effort.active_days}/7d"
    ET.SubElement(right, _svg_tag("text"), {
        "x": "334", "y": "82", "text-anchor": "end",
        "font-size": "9.5", "font-weight": "500", "fill": "#D08BF5",
    }).text = meta_note

    chart_y = 140
    day_labels = ("D-6", "D-5", "D-4", "D-3", "D-2", "D-1", "NOW")
    bar_w, bar_gap = 36, 13.6
    for idx, (lvl, lbl) in enumerate(zip(effort.daily_levels, day_labels)):
        bx = idx * (bar_w + bar_gap)
        # Track background
        ET.SubElement(right, _svg_tag("rect"), {
            "x": f"{bx:.1f}", "y": "92", "width": str(bar_w), "height": "48",
            "rx": "5", "fill": "#2d2d32",
        })
        bar_h = 6 if lvl == 0 else int(round(10 + (lvl / 5.0) * 38))
        ET.SubElement(right, _svg_tag("rect"), {
            "x": f"{bx:.1f}", "y": str(chart_y - bar_h),
            "width": str(bar_w), "height": str(bar_h),
            "rx": "5", "fill": LEVEL_BAR_COLORS[lvl],
        })
        ET.SubElement(right, _svg_tag("text"), {
            "x": f"{bx + bar_w / 2:.1f}", "y": "153", "text-anchor": "middle",
            "font-size": "8.5", "fill": "#ffffff" if idx == 6 else "#9a9aa2",
            "font-weight": "700" if idx == 6 else "500",
        }).text = lbl

    # Evolution progress bar LV.1 -> LV.5
    gap = effort.next_stage_gap
    if gap is None:
        status_text = "MAX STAGE REACHED · LEGENDARY WEEK!"
    else:
        nxt = spec.stages[effort.stage + 1]
        status_text = f"+{gap} PTS TO {nxt.code} {nxt.title}"
    ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "176", "font-size": "9.5", "font-weight": "600", "fill": "#afafb4",
    }).text = "EVOLUTION PROGRESS"
    ET.SubElement(right, _svg_tag("text"), {
        "x": "334", "y": "176", "text-anchor": "end",
        "font-size": "9.5", "font-weight": "600", "fill": info.accent,
    }).text = status_text

    ET.SubElement(right, _svg_tag("rect"), {
        "x": "0", "y": "184", "width": "334", "height": "8", "rx": "4", "fill": "#34343b",
    })
    fill_w = max(8, round(334 * effort.score / 100.0))
    ET.SubElement(right, _svg_tag("rect"), {
        "x": "0", "y": "184", "width": str(fill_w), "height": "8", "rx": "4", "fill": info.accent,
    })

    for label in root.iter(_svg_tag("text")):
        label.set("font-family", badge_font)

    return ET.tostring(root, encoding="utf-8")


def render_chiikawa_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Chiikawa Effort visualization SVG card."""
    return render_weekly_card(username, effort, badge_font, character="chiikawa")


def render_momonga_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Momonga Effort visualization SVG card."""
    return render_weekly_card(username, effort, badge_font, character="momonga")
