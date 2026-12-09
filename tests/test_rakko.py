"""Unit and integration tests for Rakko LV.1-5 walking SVGs, themes, and static page generation."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import build_pages
from chiikawa import (
    RAKKO_MODE,
    STAGES,
    build_rakko_grass_sprite,
    build_stage_svg_element,
    effort_for_stage,
    parse_rakko_spec,
    render_rakko_weekly_card,
)
from pets import resolve_pet
import server
from server import BADGE_FONT, SUPPORTED_THEMES, customize_grass, customize_svg, render_badge

from tests.test_chiikawa import _make_mock_claude_svg, _make_mock_grass_svg, _make_mock_odometer_svg

SVG_NS = "http://www.w3.org/2000/svg"


class RakkoTests(unittest.TestCase):
    def test_parse_rakko_specs(self):
        self.assertEqual(parse_rakko_spec("rakko-stages"), (True, None))
        self.assertEqual(parse_rakko_spec("rakko"), (True, None))
        self.assertEqual(parse_rakko_spec("rakko-weekly"), (True, None))
        self.assertEqual(parse_rakko_spec("rakko-1"), (True, 1))
        self.assertEqual(parse_rakko_spec("rakko-stage-4"), (True, 4))
        self.assertEqual(parse_rakko_spec("RAKKO-5"), (True, 5))
        self.assertEqual(parse_rakko_spec("https://codex-pets.net/#/pets/rakko"), (False, None))
        self.assertEqual(parse_rakko_spec("chiikawa-stages"), (False, None))
        self.assertEqual(resolve_pet(RAKKO_MODE), ("rakko", None))
        self.assertEqual(resolve_pet("rakko-4"), ("rakko", 4))

    def test_all_five_rakko_stage_svgs_and_walkers_render(self):
        for stage in range(1, 6):
            el = build_stage_svg_element(stage, 0, 0, 160, 160, character="rakko")
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            xml_text = ET.tostring(el, encoding="unicode")
            self.assertIn(f"rakko-stage-{stage}", xml_text)

            grass_sprite = build_rakko_grass_sprite(stage, 334, 10, 48)
            self.assertEqual(grass_sprite.tag, f"{{{SVG_NS}}}svg")
            self.assertIn(f"Rakko {STAGES[stage].code}", ET.tostring(grass_sprite, encoding="unicode"))

            effort = effort_for_stage(stage)
            card_bytes = render_rakko_weekly_card("tester", effort, BADGE_FONT)
            root = ET.fromstring(card_bytes)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            text = card_bytes.decode("utf-8")
            self.assertIn("TokenPhage · Rakko 7-Day Effort", text)
            self.assertIn(STAGES[stage].code, text)
            self.assertIn("D-7 ~ D-1", text)
            self.assertNotIn("7D ", text)

    def test_rakko_customize_svg_and_grass_layout(self):
        pet = resolve_pet(RAKKO_MODE)
        self.assertEqual(pet, ("rakko", None))

        # 22 prior L0 + 7 completed days L5 + today L0 (excluded) => LV.5
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(28, "#ffb38d")] * 7 + [(1, "#1e293b")])
        rendered_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"))
        text_claude = rendered_claude.decode("utf-8")
        root_claude = ET.fromstring(rendered_claude)
        badge_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='rakko-level-badge']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(badge_texts, ["LV.5"])
        panel_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='rakko-effort-panel']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(panel_texts, [])
        self.assertIn("rakko-stage-5", text_claude)

        # Stage override pins LV.4 (canonical sword overdrive)
        pinned_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"), stage_override=4)
        pinned_text = pinned_claude.decode("utf-8")
        self.assertIn(">LV.4<", pinned_text)
        self.assertIn("rakko-stage-4", pinned_text)

        # Grass badge renders walking Rakko + avatar pill + LV badge
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#e58a5f"] * 7 + ["#1c2536"], streak=15)
        rendered_grass = customize_grass(grass_payload, pet)
        grass_text = rendered_grass.decode("utf-8")
        ET.fromstring(rendered_grass)
        self.assertIn("rakko-grass-stage", grass_text)
        self.assertIn("rakko-level-badge", grass_text)
        self.assertIn("Rakko LV.", grass_text)

    def test_rakko_themes_and_build_pages(self):
        self.assertTrue({"rakko", "rakko-claude", "rakko-grass"}.issubset(SUPPORTED_THEMES))
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(24, "#d97757")] * 7 + [(1, "#1e293b")])
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#e58a5f"] * 7 + ["#1c2536"], streak=9)
        odometer_payload = _make_mock_odometer_svg("088")

        def fake_fetch(_username, theme):
            if theme == "claude":
                return claude_payload
            if theme == "grass-claude":
                return grass_payload
            if theme == "odometer-claude":
                return odometer_payload
            raise AssertionError(f"Unexpected upstream theme: {theme}")

        with patch.object(server, "fetch_badge", side_effect=fake_fetch):
            for theme, marker in (
                ("rakko", "TokenPhage · Rakko 7-Day Effort"),
                ("rakko-claude", "rakko-effort-panel"),
                ("rakko-grass", "rakko-grass-stage"),
            ):
                svg = render_badge("tester", ("chiikawa", None), theme, stage_override=4)
                ET.fromstring(svg)
                self.assertIn(marker, svg.decode("utf-8"))

            with tempfile.TemporaryDirectory() as tmpdir:
                out = Path(tmpdir)
                with patch("sys.argv", ["build_pages.py", "tester", "--output", str(out)]):
                    build_pages.main()
                expected = [
                    "badges/tester.svg",
                    "badges/tester-hachiware-claude.svg",
                    "badges/tester-momonga-claude.svg",
                    "badges/tester-rakko-claude.svg",
                    "badges/tester-chiikawa.svg",
                    "badges/tester-hachiware.svg",
                    "badges/tester-momonga.svg",
                    "badges/tester-rakko.svg",
                    "badges/tester-grass-claude.svg",
                    "badges/tester-hachiware-grass-claude.svg",
                    "badges/tester-rakko-grass-claude.svg",
                    "index.html",
                ]
                for rel in expected:
                    path = out / rel
                    self.assertTrue(path.is_file(), f"Missing generated file: {rel}")
                    if rel.endswith(".svg"):
                        ET.fromstring(path.read_bytes())


if __name__ == "__main__":
    unittest.main()
