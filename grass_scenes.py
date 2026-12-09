"""Selectable animated Chiikawa-world play-space backgrounds for the TokenPhage Grass badge."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
GRASS_SCENES_DIR = Path(__file__).resolve().parent / "assets" / "grass_scenes"

UPSTREAM_SCENE = "camping"
DEFAULT_GRASS_SCENE = "meadow"


@dataclass(frozen=True)
class GrassSceneSpec:
    key: str
    title: str
    ko_label: str
    description: str
    accent: str


GRASS_SCENES: dict[str, GrassSceneSpec] = {
    "meadow": GrassSceneSpec(
        key="meadow",
        title="Starry Meadow",
        ko_label="별빛 제초 초원",
        description="Twilight weeding meadow & cozy Muchauma house with drifting fireflies",
        accent="#7dd3a8",
    ),
    "ramen": GrassSceneSpec(
        key="ramen",
        title="Ramen Rou Alley",
        ko_label="심야 라멘 로우",
        description="Lantern-lit midnight Ramen Rou storefront with noren & rising steam",
        accent="#ffb85c",
    ),
    "sakura": GrassSceneSpec(
        key="sakura",
        title="Moonlit Sakura Cave",
        ko_label="달빛 벚꽃 동굴",
        description="Moonlit blooming sakura hill & warm lantern cave with drifting petals",
        accent="#f7a8c4",
    ),
}

SUPPORTED_GRASS_SCENES = (*GRASS_SCENES.keys(), UPSTREAM_SCENE)


def _svg_tag(name: str) -> str:
    return f"{{{SVG}}}{name}"


def normalize_grass_scene(raw: str | None) -> str:
    """Normalize a grass scene name; defaults to `meadow`, allows `camping` for upstream tent."""
    if not raw or not raw.strip():
        return DEFAULT_GRASS_SCENE
    value = raw.strip().lower()
    if value == "default":
        return DEFAULT_GRASS_SCENE
    if value in {UPSTREAM_SCENE, "upstream", "classic"}:
        return UPSTREAM_SCENE
    if value in GRASS_SCENES:
        return value
    supported = ", ".join(SUPPORTED_GRASS_SCENES)
    raise ValueError(f"Unsupported grass scene {raw!r}; expected one of: {supported}")


@lru_cache(maxsize=8)
def _load_scene_template(scene_key: str) -> ET.Element:
    if scene_key not in GRASS_SCENES:
        raise ValueError(f"Unknown grass scene: {scene_key}")
    path = GRASS_SCENES_DIR / f"{scene_key}.svg"
    if not path.is_file():
        raise FileNotFoundError(f"Missing grass scene SVG: {path}")
    return ET.fromstring(path.read_text(encoding="utf-8"))


def build_grass_scene_element(
    scene_key: str,
    x: int | float = 321,
    y: int | float = 8,
    width: int | float = 348,
    height: int | float = 58,
) -> ET.Element:
    """Return a cloned nested <svg> backdrop for the 348x58 grass play-space."""
    key = normalize_grass_scene(scene_key)
    if key == UPSTREAM_SCENE:
        raise ValueError("Upstream camping scene has no local backdrop template")
    element = copy.deepcopy(_load_scene_template(key))
    element.set("id", f"grass-scene-{key}")
    element.set("x", str(x))
    element.set("y", str(y))
    element.set("width", str(width))
    element.set("height", str(height))
    element.set("overflow", "hidden")
    return element


def apply_grass_scene(scene_group: ET.Element, scene_name: str | None = None) -> set[ET.Element]:
    """Replace the upstream grass play-space scenery inside `<g clip-path>` with a custom backdrop."""
    key = normalize_grass_scene(scene_name)
    if key == UPSTREAM_SCENE:
        return set()
    for child in list(scene_group):
        scene_group.remove(child)
    backdrop = build_grass_scene_element(key)
    scene_group.append(backdrop)
    return set(backdrop.iter())
