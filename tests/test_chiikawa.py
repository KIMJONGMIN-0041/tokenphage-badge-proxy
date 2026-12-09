"""Unit and integration tests for 7-day Chiikawa effort analysis and SVG rendering."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from chiikawa import (
    CHIIKAWA_MODE,
    STAGES,
    analyze_weekly_from_claude,
    analyze_weekly_from_grass,
    build_stage_svg_element,
    effort_for_stage,
    parse_chiikawa_spec,
    render_chiikawa_weekly_card,
    score_weekly_levels,
)
from pets import resolve_pet
from server import BADGE_FONT, customize_grass, customize_svg

SVG_NS = "http://www.w3.org/2000/svg"


def _make_mock_claude_svg(bar_specs: list[tuple[int, str]]) -> bytes:
    bars = [f'<line x1="0" y1="30" x2="239" y2="30" stroke="#1e293b"/>']
    for i, (h, fill) in enumerate(bar_specs):
        bars.append(
            f'<rect x="{i * 8}" y="{30 - h}" width="7" height="{h}" fill="{fill}" rx="2"/>'
        )
    return f"""<svg xmlns="{SVG_NS}" viewBox="0 0 540 210" width="540" height="210">
  <a>
    <rect width="540" height="210" fill="#0f172a"/>
    <text x="102" y="44" font-size="16" fill="#ffffff">@tester</text>
    <text x="102" y="62" font-size="10" fill="#94a3b8">Bible 12권 꿀꺽</text>
    <text x="30" y="100" font-size="11" fill="#94a3b8">TOKEN 누적</text>
    <text x="30" y="132" font-size="32" fill="#ffffff">12.3M</text>
    <text x="30" y="157" font-size="10" fill="#94a3b8">최근 30일</text>
    <g transform="translate(30, 164)">{"".join(bars)}</g>
  </a>
</svg>""".encode("utf-8")


def _make_mock_odometer_svg(hours: str = "042") -> bytes:
    reels = "".join(
        f'<g clip-path="url(#c{i})"><g><text y="40">{d}</text></g></g>'
        for i, d in enumerate(hours)
    )
    return f'<svg xmlns="{SVG_NS}" viewBox="0 0 200 60">{reels}</svg>'.encode("utf-8")


def _make_mock_grass_svg(cell_fills: list[str], streak: int = 12) -> bytes:
    cells = "".join(
        f'<rect x="{50 + (i // 7) * 12}" y="{88 + (i % 7) * 12}" width="9" height="9" rx="2.5" fill="{fill}"/>'
        for i, fill in enumerate(cell_fills)
    )
    return f"""<svg xmlns="{SVG_NS}" viewBox="0 0 700 190" width="700" height="190">
  <a>
    <rect width="699" height="189" fill="#0f172a"/>
    <text x="68" y="27" fill="#e8e6f2">@tester</text>
    <text x="16" y="35" fill="#2ea043">{streak}-day</text>
    <g clip-path="url(#scene)"/>
    {cells}
  </a>
</svg>""".encode("utf-8")


class ChiikawaTests(unittest.TestCase):
    def test_parse_chiikawa_spec(self):
        self.assertEqual(parse_chiikawa_spec("chiikawa-stages"), (True, None))
        self.assertEqual(parse_chiikawa_spec("chiikawa"), (True, None))
        self.assertEqual(parse_chiikawa_spec("chiikawa-1"), (True, 1))
        self.assertEqual(parse_chiikawa_spec("chiikawa-stage-5"), (True, 5))
        self.assertEqual(parse_chiikawa_spec("https://codex-pets.net/#/pets/chiikawa-svg"), (False, None))

    def test_score_weekly_levels_boundaries(self):
        # Stage 1: inactive / minimal
        self.assertEqual(score_weekly_levels([0, 0, 0, 0, 0, 0, 0]).stage, 1)
        self.assertEqual(score_weekly_levels([0, 0, 1, 0, 0, 1, 0]).stage, 1)
        # Stage 2: light / warm-up
        self.assertEqual(score_weekly_levels([0, 1, 2, 0, 1, 2, 1]).stage, 2)
        # Stage 3: steady focused week
        self.assertEqual(score_weekly_levels([1, 2, 2, 3, 2, 2, 1]).stage, 3)
        # Stage 4: high-effort overdrive week
        self.assertEqual(score_weekly_levels([2, 1, 2, 3, 3, 5, 2]).stage, 4)
        # Stage 5: legendary awakened week
        self.assertEqual(score_weekly_levels([4, 4, 5, 4, 5, 5, 4]).stage, 5)

    def test_claude_and_grass_analyzers_agree(self):
        # 7 days: L2, L1, L2, L3, L3, L5, L2
        claude_bars = [(3, "#3a1e10")] * 23 + [
            (9, "#6b3a1f"),
            (5, "#3a1e10"),
            (10, "#6b3a1f"),
            (16, "#a55733"),
            (16, "#a55733"),
            (26, "#ffb38d"),
            (7, "#6b3a1f"),
        ]
        grass_cells = ["#5a2f1e"] * 23 + [
            "#8a3a1f",
            "#5a2f1e",
            "#8a3a1f",
            "#c05a30",
            "#c05a30",
            "#f6c9a8",
            "#8a3a1f",
        ]
        e_claude = analyze_weekly_from_claude(_make_mock_claude_svg(claude_bars))
        e_grass = analyze_weekly_from_grass(_make_mock_grass_svg(grass_cells, streak=32))
        self.assertEqual(e_claude.daily_levels, e_grass.daily_levels)
        self.assertEqual(e_claude.score, e_grass.score)
        self.assertEqual(e_claude.stage, e_grass.stage)
        self.assertEqual(e_grass.streak_days, 32)

    def test_all_five_stage_svgs_load_and_render(self):
        for stage in range(1, 6):
            el = build_stage_svg_element(stage, 0, 0, 144, 144)
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            effort = effort_for_stage(stage)
            card_bytes = render_chiikawa_weekly_card("tester", effort, BADGE_FONT)
            root = ET.fromstring(card_bytes)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            self.assertIn(STAGES[stage].title, card_bytes.decode("utf-8"))

    def test_customize_svg_and_grass_with_chiikawa_mode(self):
        pet = resolve_pet(CHIIKAWA_MODE)
        self.assertEqual(pet, ("chiikawa", None))

        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 23 + [(28, "#ffb38d")] * 7)
        rendered_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"))
        text_claude = rendered_claude.decode("utf-8")
        ET.fromstring(rendered_claude)
        self.assertIn("LV.5 · AWAKENED", text_claude)
        self.assertIn("chiikawa-effort-panel", text_claude)

        # Stage override pins Stage 1 even when usage is high
        pinned_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"), stage_override=1)
        self.assertIn("LV.1 · RESTING", pinned_claude.decode("utf-8"))

        grass_payload = _make_mock_grass_svg(["#1c2536"] * 30, streak=0)
        rendered_grass = customize_grass(grass_payload, pet)
        ET.fromstring(rendered_grass)
        self.assertIn("chiikawa-grass-stage", rendered_grass.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
