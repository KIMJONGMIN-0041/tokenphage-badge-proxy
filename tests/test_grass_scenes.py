"""Unit and integration tests for selectable Chiikawa-world Grass play-space backgrounds."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import build_pages
from chiikawa import USAGI_MODE
from grass_scenes import (
    DEFAULT_GRASS_SCENE,
    GRASS_SCENES,
    SUPPORTED_GRASS_SCENES,
    UPSTREAM_SCENE,
    build_grass_scene_element,
    normalize_grass_scene,
)
from pets import resolve_pet
from server import customize_grass, render_badge
from tests.test_chiikawa import (
    SVG_NS,
    _make_mock_claude_svg,
    _make_mock_grass_svg,
    _make_mock_odometer_svg,
)


class GrassScenesTests(unittest.TestCase):
    def test_normalize_grass_scene(self):
        self.assertEqual(normalize_grass_scene(None), DEFAULT_GRASS_SCENE)
        self.assertEqual(normalize_grass_scene(""), DEFAULT_GRASS_SCENE)
        self.assertEqual(normalize_grass_scene("default"), DEFAULT_GRASS_SCENE)
        self.assertEqual(normalize_grass_scene("MEADOW"), "meadow")
        self.assertEqual(normalize_grass_scene("ramen"), "ramen")
        self.assertEqual(normalize_grass_scene("sakura"), "sakura")
        self.assertEqual(normalize_grass_scene("camping"), UPSTREAM_SCENE)
        self.assertEqual(normalize_grass_scene("upstream"), UPSTREAM_SCENE)
        with self.assertRaises(ValueError):
            normalize_grass_scene("nonexistent-scene")

    def test_all_three_scene_svgs_load_and_have_unique_ids(self):
        self.assertEqual(set(GRASS_SCENES.keys()), {"meadow", "ramen", "sakura"})
        seen_ids: set[str] = set()
        for key in GRASS_SCENES:
            el = build_grass_scene_element(key)
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            self.assertEqual(el.get("viewBox"), "0 0 348 58")
            self.assertEqual(el.get("width"), "348")
            self.assertEqual(el.get("height"), "58")
            self.assertEqual(el.get("id"), f"grass-scene-{key}")

            xml_text = ET.tostring(el, encoding="unicode")
            # Keep scene titles character-neutral so character-specific test assertions never collide
            self.assertNotIn("Hachiware", xml_text)

            anims = list(el.iter(f"{{{SVG_NS}}}animate")) + list(el.iter(f"{{{SVG_NS}}}animateTransform"))
            self.assertGreaterEqual(len(anims), 2, f"Scene {key} should have subtle ambient SMIL animation")

            for node in el.iter():
                node_id = node.get("id")
                if node_id and node is not el:
                    self.assertTrue(
                        node_id.startswith(f"scene-{key}-"),
                        f"Scene {key} id {node_id!r} must be prefixed with 'scene-{key}-'",
                    )
                    self.assertNotIn(node_id, seen_ids)
                    seen_ids.add(node_id)

    def test_customize_grass_applies_each_scene_and_supports_camping_fallback(self):
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#f6c9a8"] * 7 + ["#1c2536"], streak=14)
        pet = resolve_pet(USAGI_MODE)

        for key in GRASS_SCENES:
            rendered = customize_grass(grass_payload, pet, scene=key)
            ET.fromstring(rendered)
            text = rendered.decode("utf-8")
            self.assertIn(f'id="grass-scene-{key}"', text)
            self.assertIn("usagi-grass-stage", text)
            self.assertIn("Usagi LV.5", text)

        # Default scene is meadow
        default_rendered = customize_grass(grass_payload, pet)
        self.assertIn(f'id="grass-scene-{DEFAULT_GRASS_SCENE}"', default_rendered.decode("utf-8"))

        # Camping keeps upstream scenery without local backdrop injection
        camping_rendered = customize_grass(grass_payload, pet, scene="camping")
        camping_text = camping_rendered.decode("utf-8")
        self.assertNotIn("grass-scene-meadow", camping_text)
        self.assertNotIn("grass-scene-ramen", camping_text)
        self.assertNotIn("grass-scene-sakura", camping_text)

    def test_build_site_generates_all_scene_badges(self):
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(22, "#d97757")] * 7 + [(1, "#1e293b")])
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#e58a5f"] * 7 + ["#1c2536"], streak=9)
        odometer_payload = _make_mock_odometer_svg("099")

        def fake_fetch(_username: str, theme: str) -> bytes:
            if theme == "claude":
                return claude_payload
            if theme == "grass-claude":
                return grass_payload
            if theme == "odometer-claude":
                return odometer_payload
            raise AssertionError(f"Unexpected theme: {theme}")

        with patch("server.fetch_badge", side_effect=fake_fetch):
            svg = render_badge("tester", resolve_pet(USAGI_MODE), theme="grass-claude", scene="ramen")
            ET.fromstring(svg)
            self.assertIn('id="grass-scene-ramen"', svg.decode("utf-8"))

            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                build_pages.build_site("tester", USAGI_MODE, None, out, scene="sakura")
                self.assertIn(
                    'id="grass-scene-sakura"',
                    (out / "badges/tester-grass-claude.svg").read_text(encoding="utf-8"),
                )
                for key in GRASS_SCENES:
                    path = out / f"badges/tester-grass-{key}.svg"
                    self.assertTrue(path.is_file(), f"Missing scene badge: {path}")
                    ET.fromstring(path.read_bytes())
                    self.assertIn(f'id="grass-scene-{key}"', path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
