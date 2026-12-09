"""Unit and integration tests for D-7..D-1 Momonga effort stages and multi-character support."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from chiikawa import (
    MOMONGA_MODE,
    MOMONGA_STAGES,
    build_momonga_grass_sprite,
    build_stage_svg_element,
    effort_for_stage,
    parse_character_spec,
    parse_momonga_spec,
    render_momonga_weekly_card,
    render_weekly_card,
)
from pets import resolve_pet
from server import BADGE_FONT, SUPPORTED_THEMES, customize_grass, customize_svg
from tests.test_chiikawa import (
    SVG_NS,
    _make_mock_claude_svg,
    _make_mock_grass_svg,
    _make_mock_odometer_svg,
)


class MomongaTests(unittest.TestCase):
    def test_parse_momonga_spec(self):
        self.assertEqual(parse_momonga_spec("momonga-stages"), (True, None))
        self.assertEqual(parse_momonga_spec("momonga"), (True, None))
        self.assertEqual(parse_momonga_spec("momonga-weekly"), (True, None))
        self.assertEqual(parse_momonga_spec("momonga-1"), (True, 1))
        self.assertEqual(parse_momonga_spec("momonga-stage-5"), (True, 5))
        self.assertEqual(parse_momonga_spec("chiikawa-stages"), (False, None))
        self.assertEqual(parse_momonga_spec("https://codex-pets.net/#/pets/momonga"), (False, None))

        self.assertEqual(parse_character_spec("momonga-3"), ("momonga", 3))
        self.assertEqual(parse_character_spec("chiikawa-2"), ("chiikawa", 2))
        self.assertEqual(parse_character_spec("https://codex-pets.net/#/pets/momonga"), (None, None))

    def test_all_five_momonga_stage_svgs_load_and_render(self):
        for stage in range(1, 6):
            el = build_stage_svg_element(stage, 0, 0, 160, 160, character="momonga")
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            serialized = ET.tostring(el, encoding="unicode")
            self.assertIn(f"momonga-stage-{stage}", serialized)

            effort = effort_for_stage(stage)
            card_bytes = render_momonga_weekly_card("tester", effort, BADGE_FONT)
            root = ET.fromstring(card_bytes)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            text = card_bytes.decode("utf-8")
            self.assertIn("Momonga 7-Day Effort", text)
            self.assertIn("momonga-effort-panel", text)
            self.assertIn("momonga-level-badge", text)
            self.assertIn("D-7 ~ D-1", text)
            self.assertNotIn("7D ", text)
            self.assertIn(MOMONGA_STAGES[stage].code, text)
            self.assertIn(MOMONGA_STAGES[stage].accent, text)

    def test_customize_svg_and_grass_with_momonga_mode(self):
        self.assertIn("momonga", SUPPORTED_THEMES)
        pet = resolve_pet(MOMONGA_MODE)
        self.assertEqual(pet, ("momonga", None))
        self.assertEqual(resolve_pet("momonga-4"), ("momonga", 4))

        # 22 prior L0 + 7 completed days L5 + today L0 (excluded!) => LV.5
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(28, "#ffb38d")] * 7 + [(1, "#1e293b")])
        rendered_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"))
        text_claude = rendered_claude.decode("utf-8")
        root_claude = ET.fromstring(rendered_claude)
        badge_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='momonga-level-badge']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(badge_texts, ["LV.5"])
        panel_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='momonga-effort-panel']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(panel_texts, [])
        self.assertIn("momonga-stage-5", text_claude)

        # Pinned pet spec overrides automatic score
        pinned_pet = resolve_pet("momonga-2")
        pinned_claude = customize_svg(claude_payload, pinned_pet, _make_mock_odometer_svg("120"))
        self.assertIn(">LV.2<", pinned_claude.decode("utf-8"))
        self.assertIn("momonga-stage-2", pinned_claude.decode("utf-8"))

        # Explicit stage_override wins over pinned pet spec
        override_claude = customize_svg(claude_payload, pinned_pet, _make_mock_odometer_svg("120"), stage_override=1)
        self.assertIn(">LV.1<", override_claude.decode("utf-8"))

        grass_payload = _make_mock_grass_svg(["#1c2536"] * 30, streak=0)
        rendered_grass = customize_grass(grass_payload, pet)
        ET.fromstring(rendered_grass)
        text_grass = rendered_grass.decode("utf-8")
        self.assertIn("momonga-grass-stage", text_grass)
        self.assertIn("momonga-level-badge", text_grass)
        self.assertIn("momonga-stage-1", text_grass)
        self.assertIn("viewBox=\"0 0 96 104\"", text_grass)

        walker = build_momonga_grass_sprite(330, 9, 48, 52)
        self.assertEqual(walker.tag, f"{{{SVG_NS}}}svg")
        walker_xml = ET.tostring(walker, encoding="unicode")
        # Verifies both run-right (row 2 -> -208) and run-left (row 1 -> -104) frames exist
        self.assertIn("-208", walker_xml)
        self.assertIn("-104", walker_xml)

    def test_weekly_card_dispatches_characters_cleanly(self):
        effort = effort_for_stage(4)
        chiikawa_card = render_weekly_card("tester", effort, BADGE_FONT, character="chiikawa").decode("utf-8")
        momonga_card = render_weekly_card("tester", effort, BADGE_FONT, character="momonga").decode("utf-8")
        self.assertIn("chiikawa-effort-panel", chiikawa_card)
        self.assertNotIn("momonga-effort-panel", chiikawa_card)
        self.assertIn("momonga-effort-panel", momonga_card)
        self.assertNotIn("chiikawa-effort-panel", momonga_card)


if __name__ == "__main__":
    unittest.main()
