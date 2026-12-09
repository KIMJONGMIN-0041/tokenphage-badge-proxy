"""Unit and integration tests for D-7..D-1 Usagi effort analysis, 5-frame walking atlases, and SVG rendering."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from chiikawa import (
    STAGES,
    USAGI_MODE,
    add_usagi_panel,
    build_stage_svg_element,
    build_usagi_grass_sprite,
    effort_for_stage,
    parse_character_spec,
    parse_usagi_spec,
    render_usagi_weekly_card,
    stage_info_for,
)
from pets import resolve_pet
from server import BADGE_FONT, USAGI_GOLD, customize_grass, customize_svg
from tests.test_chiikawa import (
    SVG_NS,
    _make_mock_claude_svg,
    _make_mock_grass_svg,
    _make_mock_odometer_svg,
)


class UsagiTests(unittest.TestCase):
    def test_parse_usagi_spec(self):
        self.assertEqual(parse_usagi_spec("usagi-stages"), (True, None))
        self.assertEqual(parse_usagi_spec("usagi"), (True, None))
        self.assertEqual(parse_usagi_spec("usagi-weekly"), (True, None))
        self.assertEqual(parse_usagi_spec("usagi-1"), (True, 1))
        self.assertEqual(parse_usagi_spec("usagi-stage-5"), (True, 5))
        self.assertEqual(parse_usagi_spec("chiikawa-stages"), (False, None))
        self.assertEqual(parse_usagi_spec("https://codex-pets.net/#/pets/usagi-spencer"), (False, None))
        self.assertEqual(parse_character_spec("usagi-4"), ("usagi", 4))
        self.assertEqual(parse_character_spec("chiikawa-2"), ("chiikawa", 2))

    def test_all_five_usagi_stage_svgs_and_walkers_render(self):
        for stage in range(1, 6):
            el = build_stage_svg_element(stage, 0, 0, 160, 160, character="usagi")
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            xml_text = ET.tostring(el, encoding="unicode")
            self.assertIn(f"usagi-stage-{stage}", xml_text)
            self.assertIn('width="900"', xml_text)  # 5-frame walking atlas

            grass_sprite = build_usagi_grass_sprite(stage, 330, 10, 48)
            self.assertEqual(grass_sprite.tag, f"{{{SVG_NS}}}svg")
            self.assertIn(f"Usagi LV.{stage}", ET.tostring(grass_sprite, encoding="unicode"))

            effort = effort_for_stage(stage)
            card_bytes = render_usagi_weekly_card("tester", effort, BADGE_FONT)
            root = ET.fromstring(card_bytes)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            text = card_bytes.decode("utf-8")
            self.assertIn("TokenPhage · Usagi 7-Day Effort", text)
            self.assertIn("usagi-effort-panel", text)
            self.assertIn("usagi-level-badge", text)
            self.assertIn(STAGES[stage].code, text)
            self.assertIn("D-7 ~ D-1", text)
            self.assertNotIn("7D ", text)  # Clean character-only left panel
            self.assertIn(stage_info_for(stage, "usagi").accent, text)

    def test_add_usagi_panel_is_clean_character_only(self):
        parent = ET.Element(f"{{{SVG_NS}}}g")
        effort = effort_for_stage(4)
        elements = add_usagi_panel(parent, effort)
        self.assertTrue(elements)
        xml_text = ET.tostring(parent, encoding="unicode")
        self.assertIn("usagi-effort-panel", xml_text)
        self.assertIn("usagi-stage-4", xml_text)
        panel_texts = [
            el.text for el in parent.findall(f".//{{{SVG_NS}}}g[@id='usagi-effort-panel']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(panel_texts, [])

    def test_customize_svg_and_grass_with_usagi_mode(self):
        pet = resolve_pet(USAGI_MODE)
        self.assertEqual(pet, ("usagi", None))

        pinned_pet = resolve_pet("usagi-3")
        self.assertEqual(pinned_pet, ("usagi", 3))

        # 22 prior L0 + 7 completed days L5 + today L0 (excluded!) => LV.5
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(28, "#ffb38d")] * 7 + [(1, "#1e293b")])
        rendered_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"))
        text_claude = rendered_claude.decode("utf-8")
        root_claude = ET.fromstring(rendered_claude)
        badge_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='usagi-level-badge']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(badge_texts, ["LV.5"])
        panel_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='usagi-effort-panel']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(panel_texts, [])
        self.assertIn("usagi-stage-5", text_claude)
        self.assertIn(USAGI_GOLD, text_claude)
        self.assertNotIn("7D ", text_claude)

        # Stage override pins LV.1 even when usage is high
        pinned_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"), stage_override=1)
        pinned_text = pinned_claude.decode("utf-8")
        self.assertIn(">LV.1<", pinned_text)
        self.assertIn("usagi-stage-1", pinned_text)

        # Pinned spec (`usagi-3`) works without explicit stage_override
        spec_pinned = customize_svg(claude_payload, pinned_pet, _make_mock_odometer_svg("120"))
        self.assertIn(">LV.3<", spec_pinned.decode("utf-8"))

        # Grass badge includes walking Usagi + golden heatmap + Usagi LV badge
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 29 + ["#e58a5f"], streak=0)
        rendered_grass = customize_grass(grass_payload, pet)
        ET.fromstring(rendered_grass)
        grass_text = rendered_grass.decode("utf-8")
        self.assertIn("usagi-grass-stage", grass_text)
        self.assertIn("usagi-level-badge", grass_text)
        self.assertIn("Usagi LV.1", grass_text)
        self.assertIn(USAGI_GOLD, grass_text)


if __name__ == "__main__":
    unittest.main()
