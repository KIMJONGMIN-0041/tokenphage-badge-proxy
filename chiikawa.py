"""7-day (D-7..D-1) TokenPhage usage analyzer and Chiikawa / Momonga / Hachiware / Usagi / Rakko SVG renderers."""

from __future__ import annotations

import base64
import copy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import random
import re
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_ROOT = ROOT_DIR / "assets"
ASSETS_DIR = ASSETS_ROOT / "chiikawa"
ATLAS_DIR = ASSETS_DIR / "atlas"
HACHIWARE_DIR = ASSETS_ROOT / "hachiware"
MOMONGA_DIR = ASSETS_ROOT / "momonga"

CHIIKAWA_MODE = "chiikawa-stages"
MOMONGA_MODE = "momonga-stages"
HACHIWARE_MODE = "hachiware-stages"
USAGI_MODE = "usagi-stages"
RAKKO_MODE = "rakko-stages"
STAGE_MODE_RE = re.compile(r"^chiikawa(?:-stages?)?(?:-([1-5]))?$")
CHARACTER_MODE_RE = re.compile(r"^(chiikawa|momonga|hachiware|usagi|rakko)(?:-stages?)?(?:-([1-5]))?$")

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

HACHIWARE_LEVEL_BAR_COLORS = (
    "#3a3a40",  # 0: inactive
    "#445d6e",  # 1: light
    "#557f9c",  # 2: steady
    "#68a6cc",  # 3: focused
    "#52d1ff",  # 4: overdrive
    "#ffd166",  # 5: peak
)

USAGI_LEVEL_BAR_COLORS = (
    "#3a3a40",  # 0: inactive
    "#6e6140",  # 1: light
    "#998242",  # 2: steady
    "#c7a33e",  # 3: focused
    "#f5c842",  # 4: overdrive
    "#ffd166",  # 5: peak
)

# Phase boundaries in ms for grass patrol: pause, run right, pause, run left.
GRASS_PHASE_MS = (0, 2400, 10800, 13200, 21600)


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
    1: StageInfo(1, "LV.1", "RESTING", "꼬리 뒹굴기", "Lounging on fluffy blue tail", "#9ec5e8", 0, 24),
    2: StageInfo(2, "LV.2", "WARMING UP", "귀여운 척 어필", "Shameless cute pose charm", "#9fd5ff", 25, 44),
    3: StageInfo(3, "LV.3", "FOCUSED", "카니 머리띠·간식", "Kani crab headband & peach snack", "#b6a6ff", 45, 64),
    4: StageInfo(4, "LV.4", "OVERDRIVE", "다크 매지컬 폭주", "Dark Magical skull-wing wand", "#e88cf5", 65, 81),
    5: StageInfo(5, "LV.5", "AWAKENED", "하늘다람쥐 활강", "Full-spread flying-squirrel glide", "#ffd166", 82, 100),
}

HACHIWARE_STAGES: dict[int, StageInfo] = {
    1: StageInfo(1, "LV.1", "RESTING", "휴식 중", "Recharging energy", "#75a2b7", 0, 24),
    2: StageInfo(2, "LV.2", "WARMING UP", "워밍업", "Steady warm-up pace", "#8cc5e3", 25, 44),
    3: StageInfo(3, "LV.3", "FOCUSED", "집중 코딩", "Diligent coding flow", "#68b8f0", 45, 64),
    4: StageInfo(4, "LV.4", "OVERDRIVE", "풀파워 몰입", "High-intensity grind", "#52d1ff", 65, 81),
    5: StageInfo(5, "LV.5", "AWAKENED", "전설의 각성", "Legendary weekly streak", "#ffd166", 82, 100),
}

USAGI_STAGES: dict[int, StageInfo] = {
    1: StageInfo(1, "LV.1", "RESTING", "휴식 중", "Recharging energy", "#c8b478", 0, 24),
    2: StageInfo(2, "LV.2", "WARMING UP", "워밍업", "Steady warm-up pace", "#e6c86e", 25, 44),
    3: StageInfo(3, "LV.3", "FOCUSED", "집중 코딩", "Diligent coding flow", "#f5c842", 45, 64),
    4: StageInfo(4, "LV.4", "OVERDRIVE", "풀파워 몰입", "High-intensity grind", "#ff9f43", 65, 81),
    5: StageInfo(5, "LV.5", "AWAKENED", "전설의 각성", "Legendary weekly streak", "#ffd166", 82, 100),
}

RAKKO_STAGES: dict[int, StageInfo] = {
    1: StageInfo(1, "LV.1", "RESTING", "휴식 중", "Recharging on a cozy pillow", "#9b8ec4", 0, 24),
    2: StageInfo(2, "LV.2", "WARMING UP", "워밍업", "Sipping a whipped-cream sweet drink", "#b89ce8", 25, 44),
    3: StageInfo(3, "LV.3", "FOCUSED", "집중 코딩", "Glasses on, diligent laptop coding", "#D08BF5", 45, 64),
    4: StageInfo(4, "LV.4", "OVERDRIVE", "풀파워 몰입", "Wielding the Top-1 Hunter broadsword", "#f082c8", 65, 81),
    5: StageInfo(5, "LV.5", "AWAKENED", "전설의 각성", "Crowned #1 Hunter legendary streak", "#ffd166", 82, 100),
}


@dataclass(frozen=True)
class CharacterSpec:
    key: str
    display_name: str
    mode: str
    assets_dir: Path
    panel_id: str
    grass_id: str
    level_badge_id: str
    stages: dict[int, StageInfo]
    brand_accent: str = "#D08BF5"
    level_bar_colors: tuple[str, ...] = LEVEL_BAR_COLORS


CHARACTERS: dict[str, CharacterSpec] = {
    "chiikawa": CharacterSpec(
        key="chiikawa",
        display_name="Chiikawa",
        mode=CHIIKAWA_MODE,
        assets_dir=ASSETS_ROOT / "chiikawa",
        panel_id="chiikawa-effort-panel",
        grass_id="chiikawa-grass-stage",
        level_badge_id="chiikawa-level-badge",
        stages=STAGES,
    ),
    "momonga": CharacterSpec(
        key="momonga",
        display_name="Momonga",
        mode=MOMONGA_MODE,
        assets_dir=ASSETS_ROOT / "momonga",
        panel_id="momonga-effort-panel",
        grass_id="momonga-grass-stage",
        level_badge_id="momonga-level-badge",
        stages=MOMONGA_STAGES,
    ),
    "hachiware": CharacterSpec(
        key="hachiware",
        display_name="Hachiware",
        mode=HACHIWARE_MODE,
        assets_dir=ASSETS_ROOT / "hachiware",
        panel_id="hachiware-effort-panel",
        grass_id="hachiware-grass-stage",
        level_badge_id="hachiware-level-badge",
        stages=HACHIWARE_STAGES,
        brand_accent="#68b8f0",
        level_bar_colors=HACHIWARE_LEVEL_BAR_COLORS,
    ),
    "usagi": CharacterSpec(
        key="usagi",
        display_name="Usagi",
        mode=USAGI_MODE,
        assets_dir=ASSETS_ROOT / "usagi",
        panel_id="usagi-effort-panel",
        grass_id="usagi-grass-stage",
        level_badge_id="usagi-level-badge",
        stages=USAGI_STAGES,
        brand_accent="#f5c842",
        level_bar_colors=USAGI_LEVEL_BAR_COLORS,
    ),
    "rakko": CharacterSpec(
        key="rakko",
        display_name="Rakko",
        mode=RAKKO_MODE,
        assets_dir=ASSETS_ROOT / "rakko",
        panel_id="rakko-effort-panel",
        grass_id="rakko-grass-stage",
        level_badge_id="rakko-level-badge",
        stages=RAKKO_STAGES,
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

    @property
    def next_stage_target(self) -> int:
        if self.stage >= 5:
            return 100
        return STAGES[self.stage + 1].min_score

    def level_up_plan(self) -> tuple[int, int, str] | None:
        """Estimate minimum days to upgrade in the 7-day window to reach the next stage.

        Returns (points_needed, days_needed, target_level_label) or None at LV.5.
        """
        if self.stage >= 5:
            return None
        target_score = STAGES[self.stage + 1].min_score
        gap = max(1, target_score - self.score)
        sim_target = 3 if self.stage <= 2 else 5
        sim_label = "L3+" if sim_target == 3 else "L5"
        levels = sorted(self.daily_levels)
        for days in range(1, 8):
            trial = list(levels)
            changed = 0
            for idx in range(len(trial)):
                if changed >= days:
                    break
                if trial[idx] < sim_target:
                    trial[idx] = sim_target
                    changed += 1
            if score_weekly_levels(trial).score >= target_score:
                return (gap, days, sim_label)
        for days in range(1, 8):
            trial = list(levels)
            for idx in range(min(days, len(trial))):
                trial[idx] = 5
            if score_weekly_levels(trial).score >= target_score:
                return (gap, days, "L5")
        return (gap, 7, "L5")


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
    if value in {HACHIWARE_MODE, "hachiware", "hachiware-weekly"}:
        return "hachiware", None
    if value in {USAGI_MODE, "usagi", "usagi-weekly"}:
        return "usagi", None
    if value in {RAKKO_MODE, "rakko", "rakko-weekly"}:
        return "rakko", None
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


def parse_hachiware_spec(spec: str | None) -> tuple[bool, int | None]:
    """Return (is_hachiware, pinned_stage_or_none) for a pet parameter."""
    character, stage = parse_character_spec(spec)
    if character == "hachiware":
        return True, stage
    return False, None


def parse_usagi_spec(spec: str | None) -> tuple[bool, int | None]:
    """Return (is_usagi, pinned_stage_or_none) for a pet parameter."""
    character, stage = parse_character_spec(spec)
    if character == "usagi":
        return True, stage
    return False, None


def parse_rakko_spec(spec: str | None) -> tuple[bool, int | None]:
    """Return (is_rakko, pinned_stage_or_none) for a pet parameter."""
    character, stage = parse_character_spec(spec)
    if character == "rakko":
        return True, stage
    return False, None


def is_local_hachiware_spec(spec: str | None) -> bool:
    if not spec:
        return False
    return spec.strip().lower() in {"hachiware-svg", "hachiware-local", "hachiware-classic"}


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


def _select_completed_week(levels: list[int]) -> tuple[list[int], list[int] | None]:
    """Select the 7 completed days excluding today: slice [-8:-1] (D-7 through D-1)."""
    if len(levels) >= 8:
        return levels[-8:-1], (levels[:-8] or None)
    if len(levels) >= 2:
        # Exclude today (-1) even on shorter series when possible.
        return levels[:-1], None
    return levels, None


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
    """Analyze the previous 7 completed days ([-8:-1], excluding today) from upstream `claude` SVG."""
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
            levels.append(min(5, max(1, int((height - 1) // 6) + 1)))

    if not levels:
        raise ValueError("No daily activity bars found in upstream Claude badge")
    window, prior = _select_completed_week(levels)
    return score_weekly_levels(window, prior_levels=prior)


def analyze_weekly_from_grass(payload: bytes) -> WeeklyEffort:
    """Analyze the previous 7 completed days ([-8:-1], excluding today) from upstream `grass-claude` SVG."""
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

    window, prior = _select_completed_week(levels)
    prior_30 = prior[-23:] if prior else None
    return score_weekly_levels(window, prior_levels=prior_30, streak_days=streak_days)


@lru_cache(maxsize=32)
def _load_stage_svg_template(stage: int, character: str = "chiikawa") -> ET.Element:
    spec = get_character(character)
    path = spec.assets_dir / f"stage-{stage}.svg"
    if not path.is_file():
        raise FileNotFoundError(f"Missing {spec.display_name} stage SVG: {path}")
    return ET.fromstring(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=32)
def _load_stage_atlas_uri(stage: int, character: str = "chiikawa") -> str:
    spec = get_character(character)
    path = spec.assets_dir / "atlas" / f"stage-{stage}.webp"
    if not path.is_file():
        raise FileNotFoundError(f"Missing {spec.display_name} stage atlas: {path}")
    return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


@lru_cache(maxsize=2)
def load_local_hachiware_atlas(compact: bool = False) -> tuple[str, str, int, int, int]:
    """Return (name, data_uri, cell_w, cell_h, sheet_h) for local Hachiware spritesheet."""
    if compact:
        path = HACHIWARE_DIR / "grass-sheet.webp"
        if path.is_file():
            uri = "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
            return ("Hachiware", uri, 96, 104, 520)
    path = HACHIWARE_DIR / "spritesheet.webp"
    if not path.is_file():
        raise FileNotFoundError(f"Missing local Hachiware spritesheet: {path}")
    uri = "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return ("Hachiware", uri, 192, 208, 1872)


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


def build_stage_grass_sprite(
    stage: int,
    x: int | float,
    y: int | float,
    size: int | float = 48,
    character: str = "chiikawa",
) -> ET.Element:
    """Build a synchronized grass-walking character stage sprite with stepping hop motion."""
    spec = get_character(character)
    stage = max(1, min(5, int(stage)))
    uri = _load_stage_atlas_uri(stage, character=spec.key)
    portrait = ET.Element(_svg_tag("svg"), {
        "x": str(x), "y": str(y), "width": str(size), "height": str(size),
        "viewBox": "0 -12 180 192", "overflow": "hidden",
    })
    ET.SubElement(portrait, _svg_tag("title")).text = f"{spec.display_name} {spec.stages[stage].code}"
    image = ET.SubElement(portrait, _svg_tag("image"), {
        "width": "900", "height": "180",
        f"{{{XLINK}}}href": uri,
    })

    cycle_ms = GRASS_PHASE_MS[-1]
    values, times = [], []
    phases = (
        (GRASS_PHASE_MS[0], GRASS_PHASE_MS[1], (0,), False),
        (GRASS_PHASE_MS[1], GRASS_PHASE_MS[2], (1, 2), True),
        (GRASS_PHASE_MS[2], GRASS_PHASE_MS[3], (0,), False),
        (GRASS_PHASE_MS[3], GRASS_PHASE_MS[4], (3, 4), True),
    )
    for start, end, seq, walking in phases:
        for step, ms in enumerate(range(start, end, 240)):
            frame = seq[step % len(seq)]
            if walking:
                dy = -10 if step % 2 == 0 else 0
            else:
                dy = -4 if (step // 2) % 2 == 1 else 0
            values.append(f"{-180 * frame} {dy}")
            times.append(f"{ms / cycle_ms:.8f}")

    ET.SubElement(image, _svg_tag("animateTransform"), {
        "attributeName": "transform", "type": "translate", "calcMode": "discrete",
        "values": ";".join(values), "keyTimes": ";".join(times),
        "dur": f"{cycle_ms}ms", "repeatCount": "indefinite",
    })
    return portrait


def build_gliding_grass_sprite(
    stage: int,
    x: int | float,
    y: int | float,
    size: int | float = 52,
    character: str = "momonga",
) -> ET.Element:
    """Build a synchronized gliding/hopping grass walker for characters without a 5-frame walk atlas."""
    cycle_ms = GRASS_PHASE_MS[-1]
    wrapper = ET.Element(_svg_tag("g"))
    hop_values, hop_times = [], []
    phases = (
        (GRASS_PHASE_MS[0], GRASS_PHASE_MS[1], False),
        (GRASS_PHASE_MS[1], GRASS_PHASE_MS[2], True),
        (GRASS_PHASE_MS[2], GRASS_PHASE_MS[3], False),
        (GRASS_PHASE_MS[3], GRASS_PHASE_MS[4], True),
    )
    for start, end, moving in phases:
        for step, ms in enumerate(range(start, end, 280)):
            if moving:
                dy = "-4.5" if step % 2 == 0 else "0.5"
            else:
                dy = "-1.5" if (step // 2) % 2 == 1 else "0"
            hop_values.append(f"0 {dy}")
            hop_times.append(f"{ms / cycle_ms:.8f}")
    hop_values.append("0 0")
    hop_times.append("1.00000000")

    ET.SubElement(wrapper, _svg_tag("animateTransform"), {
        "attributeName": "transform", "type": "translate",
        "values": ";".join(hop_values), "keyTimes": ";".join(hop_times),
        "dur": f"{cycle_ms}ms", "repeatCount": "indefinite",
    })
    wrapper.append(build_stage_svg_element(stage, x=x, y=y, width=size, height=size, character=character))
    return wrapper


def build_chiikawa_grass_sprite(
    stage: int,
    x: int | float,
    y: int | float,
    size: int | float = 48,
) -> ET.Element:
    """Build a synchronized grass-walking Chiikawa stage sprite (pauses front, runs right/left)."""
    return build_stage_grass_sprite(stage, x, y, size=size, character="chiikawa")


def build_usagi_grass_sprite(
    stage: int,
    x: int | float,
    y: int | float,
    size: int | float = 48,
) -> ET.Element:
    """Build a synchronized grass-walking Usagi stage sprite (pauses front, runs right/left)."""
    return build_stage_grass_sprite(stage, x, y, size=size, character="usagi")


def build_rakko_grass_sprite(
    stage: int,
    x: int | float,
    y: int | float,
    size: int | float = 48,
) -> ET.Element:
    """Build a synchronized grass-walking Rakko stage sprite (pauses front, runs right/left)."""
    return build_stage_grass_sprite(stage, x, y, size=size, character="rakko")


@lru_cache(maxsize=2)
def load_local_momonga_atlas() -> tuple[str, str, int, int, int]:
    """Return (name, data_uri, cell_w, cell_h, sheet_h) for compact local Momonga walking spritesheet."""
    path = MOMONGA_DIR / "grass-sheet.webp"
    if not path.is_file():
        raise FileNotFoundError(f"Missing local Momonga grass spritesheet: {path}")
    uri = "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return ("Momonga", uri, 96, 104, 520)


def build_momonga_grass_sprite(
    x: int | float,
    y: int | float,
    width: int | float = 48,
    height: int | float = 52,
) -> ET.Element:
    """Build a compact walking+emoting Momonga sprite synchronized with GRASS_PHASE_MS.

    In Momonga's spritesheet:
      row 0 = idle (7 frames), row 1 = run left (8 frames),
      row 2 = run right (8 frames), row 3 = wave (4 frames), row 4 = jump (5 frames).
    """
    name, uri, cell_w, cell_h, sheet_h = load_local_momonga_atlas()
    frame_counts = (7, 8, 8, 4, 5)
    portrait = ET.Element(_svg_tag("svg"), {
        "x": str(x), "y": str(y), "width": str(width), "height": str(height),
        "viewBox": f"0 0 {cell_w} {cell_h}", "overflow": "hidden",
    })
    ET.SubElement(portrait, _svg_tag("title")).text = name
    image = ET.SubElement(portrait, _svg_tag("image"), {
        "width": str(cell_w * 8), "height": str(sheet_h),
        f"{{{XLINK}}}href": uri,
    })

    trips = 6
    cycle_ms = GRASS_PHASE_MS[-1]
    values, times = [], []
    for trip in range(trips):
        left_pause, right_pause = random.sample((0, 3, 4), 2)
        # Travel right uses row 2 (facing right); travel left uses row 1 (facing left).
        phases = zip(GRASS_PHASE_MS, GRASS_PHASE_MS[1:], (left_pause, 2, right_pause, 1))
        for start, end, row in phases:
            for frame, ms in enumerate(range(start, end, 220)):
                col = frame % frame_counts[row]
                values.append(f"{-cell_w * col} {-cell_h * row}")
                times.append(f"{(trip * cycle_ms + ms) / (trips * cycle_ms):.8f}")

    ET.SubElement(image, _svg_tag("animateTransform"), {
        "attributeName": "transform", "type": "translate", "calcMode": "discrete",
        "values": ";".join(values), "keyTimes": ";".join(times),
        "dur": f"{trips * cycle_ms}ms", "repeatCount": "indefinite",
    })
    return portrait


def build_hachiware_grass_sprite(
    x: int | float,
    y: int | float,
    width: int | float = 48,
    height: int | float = 52,
) -> ET.Element:
    """Build a compact walking+emoting Hachiware (hachiware-svg) sprite synchronized with GRASS_PHASE_MS."""
    name, uri, cell_w, cell_h, sheet_h = load_local_hachiware_atlas(compact=True)
    frame_counts = (6, 8, 8, 4, 5)  # idle, run right, run left, wave, jump
    portrait = ET.Element(_svg_tag("svg"), {
        "x": str(x), "y": str(y), "width": str(width), "height": str(height),
        "viewBox": f"0 0 {cell_w} {cell_h}", "overflow": "hidden",
    })
    ET.SubElement(portrait, _svg_tag("title")).text = name
    image = ET.SubElement(portrait, _svg_tag("image"), {
        "width": str(cell_w * 8), "height": str(sheet_h),
        f"{{{XLINK}}}href": uri,
    })

    trips = 6
    cycle_ms = GRASS_PHASE_MS[-1]
    values, times = [], []
    for trip in range(trips):
        left_pause, right_pause = random.sample((0, 3, 4), 2)
        phases = zip(GRASS_PHASE_MS, GRASS_PHASE_MS[1:], (left_pause, 1, right_pause, 2))
        for start, end, row in phases:
            for frame, ms in enumerate(range(start, end, 260)):
                col = frame % frame_counts[row]
                values.append(f"{-cell_w * col} {-cell_h * row}")
                times.append(f"{(trip * cycle_ms + ms) / (trips * cycle_ms):.8f}")

    ET.SubElement(image, _svg_tag("animateTransform"), {
        "attributeName": "transform", "type": "translate", "calcMode": "discrete",
        "values": ";".join(values), "keyTimes": ";".join(times),
        "dur": f"{trips * cycle_ms}ms", "repeatCount": "indefinite",
    })
    return portrait


def add_level_tag(
    parent: ET.Element,
    effort: WeeklyEffort,
    x: int | float,
    y: int | float,
    character: str = "chiikawa",
    compact: bool = False,
) -> set[ET.Element]:
    """Render a compact `LV.X` badge plus next-level progress hint above the username."""
    spec = get_character(character)
    info = stage_info_for(effort.stage, spec.key)
    tag = ET.SubElement(parent, _svg_tag("g"), {"id": spec.level_badge_id})
    ET.SubElement(tag, _svg_tag("rect"), {
        "x": str(x), "y": str(y), "width": "34", "height": "15", "rx": "4",
        "fill": "#302a36", "stroke": info.accent, "stroke-width": "1",
    })
    ET.SubElement(tag, _svg_tag("text"), {
        "x": str(x + 17), "y": str(y + 10.5), "text-anchor": "middle",
        "font-size": "9", "font-weight": "700", "fill": info.accent,
        "letter-spacing": "0.4",
    }).text = info.code

    elements = set(tag.iter())
    progress = ET.SubElement(parent, _svg_tag("g"), {"id": f"{spec.key}-level-progress"})
    plan = effort.level_up_plan()

    if compact:
        hint = "MAX" if plan is None else f"+{plan[0]}pt → LV.{effort.stage + 1}"
        ET.SubElement(progress, _svg_tag("text"), {
            "x": str(x + 40), "y": str(y + 10.5),
            "font-size": "8.5", "font-weight": "600", "fill": "#afafb4",
        }).text = hint
        elements.update(progress.iter())
        return elements

    bar_x = x + 40
    bar_y = y + 5.5
    bar_w = 40
    target = effort.next_stage_target
    ratio = 1.0 if plan is None else min(1.0, max(0.08, effort.score / max(1, target)))
    ET.SubElement(progress, _svg_tag("rect"), {
        "x": str(bar_x), "y": str(bar_y), "width": str(bar_w), "height": "4",
        "rx": "2", "fill": "#3a3a42",
    })
    ET.SubElement(progress, _svg_tag("rect"), {
        "x": str(bar_x), "y": str(bar_y), "width": f"{bar_w * ratio:.1f}", "height": "4",
        "rx": "2", "fill": info.accent,
    })

    if plan is None:
        hint = f"MAX ({effort.score}/100)"
    else:
        gap, days, lvl_lbl = plan
        day_word = "day" if days == 1 else "days"
        hint = f"+{gap}pt → LV.{effort.stage + 1} ({days} {lvl_lbl} {day_word})"
    ET.SubElement(progress, _svg_tag("text"), {
        "x": str(bar_x + bar_w + 6), "y": str(y + 10.5),
        "font-size": "8.5", "font-weight": "600", "fill": "#afafb4",
    }).text = hint
    elements.update(progress.iter())
    return elements


def add_stage_panel(
    parent: ET.Element,
    effort: WeeklyEffort,
    character: str = "chiikawa",
) -> set[ET.Element]:
    """Render ONLY the animated character stage centered in the 182x210 left panel (no text underneath)."""
    spec = get_character(character)
    group = ET.SubElement(parent, _svg_tag("g"), {"id": spec.panel_id})
    group.append(build_stage_svg_element(effort.stage, x=11, y=25, width=160, height=160, character=spec.key))
    return set(group.iter())


def add_chiikawa_panel(parent: ET.Element, effort: WeeklyEffort) -> set[ET.Element]:
    """Render ONLY the animated walking Chiikawa stage centered in the 182x210 left panel (no text underneath)."""
    return add_stage_panel(parent, effort, character="chiikawa")


def add_usagi_panel(parent: ET.Element, effort: WeeklyEffort) -> set[ET.Element]:
    """Render ONLY the animated walking Usagi stage centered in the 182x210 left panel (no text underneath)."""
    return add_stage_panel(parent, effort, character="usagi")


def add_rakko_panel(parent: ET.Element, effort: WeeklyEffort) -> set[ET.Element]:
    """Render ONLY the animated walking Rakko stage centered in the 182x210 left panel (no text underneath)."""
    return add_stage_panel(parent, effort, character="rakko")


def render_weekly_card(
    username: str,
    effort: WeeklyEffort,
    badge_font: str,
    character: str = "chiikawa",
) -> bytes:
    """Render a standalone 560x242 Weekly Effort visualization SVG card (D-7..D-1)."""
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
        f"@{username} · {spec.display_name} {info.code} ({effort.score}/100)"
    )

    ET.SubElement(root, _svg_tag("rect"), {
        "width": str(width), "height": str(height), "rx": "12", "fill": "#242426",
    })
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
    # Left panel: clean character only (nothing below character)
    ET.SubElement(body, _svg_tag("path"), {
        "d": "M0 0H182V210H12Q0 210 0 198Z", "fill": "#29292c",
    })
    ET.SubElement(body, _svg_tag("path"), {
        "d": "M182.5 0V210", "stroke": "#414145",
    })
    add_stage_panel(body, effort, character=spec.key)

    # Right analytics panel
    right = ET.SubElement(body, _svg_tag("g"), {"transform": "translate(204 0)"})
    add_level_tag(right, effort, x=0, y=10, character=spec.key)

    user_label = ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "46", "font-size": "18", "font-weight": "700", "fill": "#ffffff",
    })
    at_span = ET.SubElement(user_label, _svg_tag("tspan"), {"fill": spec.brand_accent})
    at_span.text = "@"
    at_span.tail = username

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

    ET.SubElement(right, _svg_tag("line"), {
        "x1": "0", "y1": "62", "x2": "334", "y2": "62", "stroke": "#3c3c42",
    })

    ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "80", "font-size": "10", "font-weight": "600",
        "fill": "#afafb4", "letter-spacing": "0.5",
    }).text = "LAST 7 DAYS (D-7 ~ D-1)"
    meta_note = f"ACTIVE {effort.active_days}/7d · PEAK L{effort.peak_level}"
    if effort.streak_days:
        meta_note = f"{effort.streak_days}d STREAK · {effort.active_days}/7d"
    ET.SubElement(right, _svg_tag("text"), {
        "x": "334", "y": "80", "text-anchor": "end",
        "font-size": "9.5", "font-weight": "500", "fill": spec.brand_accent,
    }).text = meta_note

    chart_y = 140
    day_labels = ("D-7", "D-6", "D-5", "D-4", "D-3", "D-2", "D-1")
    bar_w, bar_gap = 36, 13.6
    for idx, (lvl, lbl) in enumerate(zip(effort.daily_levels, day_labels)):
        bx = idx * (bar_w + bar_gap)
        ET.SubElement(right, _svg_tag("rect"), {
            "x": f"{bx:.1f}", "y": "90", "width": str(bar_w), "height": "50",
            "rx": "5", "fill": "#2d2d32",
        })
        bar_h = 6 if lvl == 0 else int(round(10 + (lvl / 5.0) * 40))
        ET.SubElement(right, _svg_tag("rect"), {
            "x": f"{bx:.1f}", "y": str(chart_y - bar_h),
            "width": str(bar_w), "height": str(bar_h),
            "rx": "5", "fill": spec.level_bar_colors[lvl],
        })
        ET.SubElement(right, _svg_tag("text"), {
            "x": f"{bx + bar_w / 2:.1f}", "y": "154", "text-anchor": "middle",
            "font-size": "8.5", "fill": "#ffffff" if idx == 6 else "#9a9aa2",
            "font-weight": "700" if idx == 6 else "500",
        }).text = lbl

    plan = effort.level_up_plan()
    if plan is None:
        left_label = "MAX LEVEL · LV.5"
        status_text = f"SCORE {effort.score}/100"
    else:
        gap, days, lvl_lbl = plan
        nxt = spec.stages[effort.stage + 1]
        day_word = "day" if days == 1 else "days"
        left_label = f"NEXT: {nxt.code} ({nxt.min_score}pt)"
        status_text = f"+{gap}pt · {days} more {lvl_lbl} {day_word}"
    ET.SubElement(right, _svg_tag("text"), {
        "x": "0", "y": "176", "font-size": "9.5", "font-weight": "600", "fill": "#afafb4",
    }).text = left_label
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
    if plan is not None:
        marker_x = round(334 * effort.next_stage_target / 100.0)
        ET.SubElement(right, _svg_tag("rect"), {
            "x": str(marker_x - 1), "y": "182", "width": "2", "height": "12",
            "rx": "1", "fill": "#ffffff", "opacity": "0.75",
        })

    for label in root.iter(_svg_tag("text")):
        label.set("font-family", badge_font)

    return ET.tostring(root, encoding="utf-8")


def render_chiikawa_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Chiikawa Effort visualization SVG card (D-7..D-1)."""
    return render_weekly_card(username, effort, badge_font, character="chiikawa")


def render_momonga_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Momonga Effort visualization SVG card (D-7..D-1)."""
    return render_weekly_card(username, effort, badge_font, character="momonga")


def render_hachiware_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Hachiware Effort visualization SVG card (D-7..D-1)."""
    return render_weekly_card(username, effort, badge_font, character="hachiware")


def render_usagi_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Usagi Effort visualization SVG card (D-7..D-1)."""
    return render_weekly_card(username, effort, badge_font, character="usagi")


def render_rakko_weekly_card(username: str, effort: WeeklyEffort, badge_font: str) -> bytes:
    """Render a standalone 560x242 Weekly Rakko Effort visualization SVG card (D-7..D-1)."""
    return render_weekly_card(username, effort, badge_font, character="rakko")
