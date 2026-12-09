"""Unit and integration tests for D-7..D-1 Hachiware effort stages and animated motion SVGs."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import build_pages
from chiikawa import (
    HACHIWARE_MODE,
    HACHIWARE_STAGES,
    build_stage_svg_element,
    effort_for_stage,
    parse_character_spec,
    parse_hachiware_spec,
    render_hachiware_weekly_card,
    render_weekly_card,
)
from pets import resolve_pet
from server import BADGE_FONT, HACHIWARE_BLUE, SUPPORTED_THEMES, customize_grass, customize_svg, render_badge
from tests.test_chiikawa import (
    SVG_NS,
    _make_mock_claude_svg,
    _make_mock_grass_svg,
    _make_mock_odometer_svg,
)


class HachiwareTests(unittest.TestCase):
    def test_parse_hachiware_spec_and_resolve_pet(self):
        self.assertEqual(parse_hachiware_spec("hachiware-stages"), (True, None))
        self.assertEqual(parse_hachiware_spec("hachiware"), (True, None))
        self.assertEqual(parse_hachiware_spec("hachiware-weekly"), (True, None))
        self.assertEqual(parse_hachiware_spec("hachiware-1"), (True, 1))
        self.assertEqual(parse_hachiware_spec("hachiware-stage-5"), (True, 5))
        self.assertEqual(parse_hachiware_spec("chiikawa-stages"), (False, None))
        self.assertEqual(parse_hachiware_spec("https://codex-pets.net/#/pets/hachiware-svg"), (False, None))

        self.assertEqual(parse_character_spec("hachiware-3"), ("hachiware", 3))
        self.assertEqual(parse_character_spec("chiikawa-2"), ("chiikawa", 2))
        self.assertEqual(resolve_pet(HACHIWARE_MODE), ("hachiware", None))
        self.assertEqual(resolve_pet("hachiware"), ("hachiware", None))
        self.assertEqual(resolve_pet("hachiware-4"), ("hachiware", 4))
        self.assertEqual(resolve_pet("hachiware-classic")[0], "hachiware-classic")

    def test_all_five_hachiware_stage_svgs_load_and_animate(self):
        for stage in range(1, 6):
            el = build_stage_svg_element(stage, 0, 0, 160, 160, character="hachiware")
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            xml_text = ET.tostring(el, encoding="unicode")
            self.assertIn(f"hachiware-stage-{stage}", xml_text)
            anim_transforms = list(el.iter(f"{{{SVG_NS}}}animateTransform"))
            anims = list(el.iter(f"{{{SVG_NS}}}animate"))
            self.assertGreaterEqual(len(anim_transforms), 2, f"Stage {stage} missing motion animateTransform")
            self.assertGreaterEqual(len(anims), 2, f"Stage {stage} missing effect animate")
            if stage == 5:
                # LV.5 uses the brand-new pure-vector animated puking Emperor illustration (no recycled sprite image)
                self.assertIn("hachiware-puke-waterfall", xml_text)
                self.assertEqual(list(el.iter(f"{{{SVG_NS}}}image")), [])

            effort = effort_for_stage(stage)
            card_bytes = render_hachiware_weekly_card("tester", effort, BADGE_FONT)
            root = ET.fromstring(card_bytes)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            decoded = card_bytes.decode("utf-8")
            self.assertIn("TokenPhage · Hachiware 7-Day Effort", decoded)
            self.assertIn("hachiware-effort-panel", decoded)
            self.assertIn("hachiware-level-badge", decoded)
            self.assertIn("D-7 ~ D-1", decoded)
            self.assertNotIn("7D ", decoded)
            self.assertIn(HACHIWARE_STAGES[stage].code, decoded)
            self.assertIn(HACHIWARE_STAGES[stage].accent, decoded)
            self.assertEqual(card_bytes, render_weekly_card("tester", effort, BADGE_FONT, character="hachiware"))

    def test_customize_svg_and_grass_with_hachiware_mode(self):
        self.assertIn("hachiware", SUPPORTED_THEMES)
        pet = resolve_pet(HACHIWARE_MODE)
        self.assertEqual(pet, ("hachiware", None))

        # 22 prior L0 + 7 completed days L5 + today L0 (excluded!) => LV.5
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(28, "#ffb38d")] * 7 + [(1, "#1e293b")])
        rendered_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"))
        text_claude = rendered_claude.decode("utf-8")
        root_claude = ET.fromstring(rendered_claude)
        badge_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='hachiware-level-badge']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(badge_texts, ["LV.5"])
        panel_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='hachiware-effort-panel']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(panel_texts, [])
        self.assertIn("hachiware-stage-5", text_claude)
        self.assertIn(HACHIWARE_BLUE, text_claude)

        # Pinned stage via hachiware-2 pet spec
        pinned_pet = resolve_pet("hachiware-2")
        pinned_claude = customize_svg(claude_payload, pinned_pet, _make_mock_odometer_svg("120"))
        self.assertIn(">LV.2<", pinned_claude.decode("utf-8"))
        self.assertIn("hachiware-stage-2", pinned_claude.decode("utf-8"))

        # Stage override takes precedence over pet pin
        override_claude = customize_svg(
            claude_payload, pinned_pet, _make_mock_odometer_svg("120"), stage_override=4
        )
        self.assertIn(">LV.4<", override_claude.decode("utf-8"))

        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#f6c9a8"] * 7 + ["#1c2536"], streak=15)
        rendered_grass = customize_grass(grass_payload, pet)
        text_grass = rendered_grass.decode("utf-8")
        ET.fromstring(rendered_grass)
        self.assertIn("hachiware-grass-stage", text_grass)
        self.assertIn("hachiware-level-badge", text_grass)
        self.assertIn("hachiware-stage-5", text_grass)

    def test_render_badge_hachiware_theme_and_build_site(self):
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(16, "#a55733")] * 7 + [(1, "#1e293b")])
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#c05a30"] * 7 + ["#1c2536"], streak=7)
        odometer_payload = _make_mock_odometer_svg("088")

        def fake_fetch(_username: str, theme: str) -> bytes:
            if theme == "claude":
                return claude_payload
            if theme == "grass-claude":
                return grass_payload
            if theme == "odometer-claude":
                return odometer_payload
            raise AssertionError(f"Unexpected theme: {theme}")

        with patch("server.fetch_badge", side_effect=fake_fetch):
            svg = render_badge("tester", resolve_pet(HACHIWARE_MODE), theme="hachiware")
            ET.fromstring(svg)
            self.assertIn("TokenPhage · Hachiware 7-Day Effort", svg.decode("utf-8"))

            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                build_pages.build_site("tester", HACHIWARE_MODE, None, out)
                expected_files = [
                    "index.html",
                    "badges/tester.svg",
                    "badges/tester-chiikawa.svg",
                    "badges/tester-momonga.svg",
                    "badges/tester-momonga-claude.svg",
                    "badges/tester-grass-claude.svg",
                    "badges/tester-hachiware.svg",
                    "badges/tester-hachiware-claude.svg",
                    "badges/tester-hachiware-grass-claude.svg",
                ]
                for rel in expected_files:
                    path = out / rel
                    self.assertTrue(path.is_file(), f"Missing generated file: {rel}")
                    if rel.endswith(".svg"):
                        ET.fromstring(path.read_bytes())
                html = (out / "index.html").read_text(encoding="utf-8")
                self.assertIn("badges/tester-hachiware.svg", html)
                self.assertIn("badges/tester-hachiware-claude.svg", html)
                self.assertIn("badges/tester-hachiware-grass-claude.svg", html)


if __name__ == "__main__":
    unittest.main()
