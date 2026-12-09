"""Unit and integration tests for D-7..D-1 Chiikawa effort analysis, walking SVGs, and Hachiware."""

from __future__ import annotations

import unittest
import xml.etree.ElementTree as ET

from chiikawa import (
    CHIIKAWA_MODE,
    HACHIWARE_MODE,
    STAGES,
    analyze_weekly_from_claude,
    analyze_weekly_from_grass,
    build_chiikawa_grass_sprite,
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
    def test_parse_chiikawa_and_hachiware_specs(self):
        self.assertEqual(parse_chiikawa_spec("chiikawa-stages"), (True, None))
        self.assertEqual(parse_chiikawa_spec("chiikawa"), (True, None))
        self.assertEqual(parse_chiikawa_spec("chiikawa-1"), (True, 1))
        self.assertEqual(parse_chiikawa_spec("chiikawa-stage-5"), (True, 5))
        self.assertEqual(parse_chiikawa_spec("https://codex-pets.net/#/pets/chiikawa-svg"), (False, None))
        self.assertEqual(resolve_pet(HACHIWARE_MODE)[0], "hachiware")

    def test_score_weekly_levels_boundaries(self):
        self.assertEqual(score_weekly_levels([0, 0, 0, 0, 0, 0, 0]).stage, 1)
        self.assertEqual(score_weekly_levels([0, 0, 1, 0, 0, 1, 0]).stage, 1)
        self.assertEqual(score_weekly_levels([0, 1, 2, 0, 1, 2, 1]).stage, 2)
        self.assertEqual(score_weekly_levels([1, 1, 2, 2, 1, 2, 1]).stage, 3)
        # 64/100 sits right below LV.5 (65+)
        e4_edge = score_weekly_levels([2, 2, 1, 2, 3, 2, 5])
        self.assertEqual(e4_edge.score, 64)
        self.assertEqual(e4_edge.stage, 4)
        # 66/100 (Thrillcrazyer live baseline) lands right on the lower edge of LV.5 (65..100)
        e5_edge = score_weekly_levels([2, 2, 1, 2, 3, 3, 5])
        self.assertEqual(e5_edge.score, 66)
        self.assertEqual(e5_edge.stage, 5)
        self.assertEqual(score_weekly_levels([4, 4, 5, 4, 5, 5, 4]).stage, 5)

    def test_effort_for_stage_presets_match_thresholds(self):
        for stage in range(1, 6):
            effort = effort_for_stage(stage)
            info = STAGES[stage]
            self.assertGreaterEqual(effort.score, info.min_score)
            self.assertLessEqual(effort.score, info.max_score)
            self.assertEqual(effort.stage, stage)

    def test_level_up_plan_and_progress_rendering(self):
        # LV.4 edge profile: 64/100 -> needs +1pt (65pt) for LV.5 via 1 L5 day
        e4 = score_weekly_levels([2, 2, 1, 2, 3, 2, 5])
        self.assertEqual(e4.stage, 4)
        self.assertEqual(e4.level_up_plan(), (1, 1, "L5"))

        # LV.1 inactive profile: 0/100 -> needs +20pt for LV.2 via L3+ days
        e1 = score_weekly_levels([0, 0, 0, 0, 0, 0, 0])
        plan1 = e1.level_up_plan()
        self.assertIsNotNone(plan1)
        self.assertEqual(plan1[0], 20)
        self.assertEqual(plan1[2], "L3+")
        self.assertGreaterEqual(plan1[1], 1)

        # LV.5 lower-edge profile (66/100) & high LV.5 profile -> None
        e5_edge = score_weekly_levels([2, 2, 1, 2, 3, 3, 5])
        self.assertEqual(e5_edge.stage, 5)
        self.assertIsNone(e5_edge.level_up_plan())
        e5 = score_weekly_levels([4, 4, 5, 4, 5, 5, 4])
        self.assertIsNone(e5.level_up_plan())

        # Verify SVG includes level-progress group and concrete next-level hint
        card_lv4 = render_chiikawa_weekly_card("tester", e4, BADGE_FONT).decode("utf-8")
        self.assertIn("chiikawa-level-progress", card_lv4)
        self.assertIn("+1pt → LV.5 (1 L5 day)", card_lv4)
        self.assertIn("NEXT: LV.5 (65pt)", card_lv4)
        self.assertIn("+1pt · 1 more L5 day", card_lv4)

        card_lv5 = render_chiikawa_weekly_card("tester", e5, BADGE_FONT).decode("utf-8")
        self.assertIn("MAX (92/100)", card_lv5)
        card_lv5_edge = render_chiikawa_weekly_card("tester", e5_edge, BADGE_FONT).decode("utf-8")
        self.assertIn("MAX (66/100)", card_lv5_edge)

    def test_excludes_today_uses_minus_8_to_minus_1(self):
        # 22 prior days (L1), 7 completed days D-7..D-1 (all L5), and today (L0) which MUST be excluded.
        claude_bars = [(3, "#3a1e10")] * 22 + [(28, "#ffb38d")] * 7 + [(1, "#1e293b")]
        grass_cells = ["#5a2f1e"] * 22 + ["#f6c9a8"] * 7 + ["#1c2536"]

        e_claude = analyze_weekly_from_claude(_make_mock_claude_svg(claude_bars))
        e_grass = analyze_weekly_from_grass(_make_mock_grass_svg(grass_cells, streak=32))

        self.assertEqual(e_claude.daily_levels, (5, 5, 5, 5, 5, 5, 5))
        self.assertEqual(e_grass.daily_levels, (5, 5, 5, 5, 5, 5, 5))
        self.assertEqual(e_claude.score, 100)
        self.assertEqual(e_claude.stage, 5)
        self.assertEqual(e_grass.stage, 5)
        self.assertEqual(e_grass.streak_days, 32)

    def test_all_five_stage_svgs_and_walkers_render(self):
        for stage in range(1, 6):
            el = build_stage_svg_element(stage, 0, 0, 160, 160)
            self.assertEqual(el.tag, f"{{{SVG_NS}}}svg")
            grass_sprite = build_chiikawa_grass_sprite(stage, 326, 10, 48)
            self.assertEqual(grass_sprite.tag, f"{{{SVG_NS}}}svg")
            effort = effort_for_stage(stage)
            card_bytes = render_chiikawa_weekly_card("tester", effort, BADGE_FONT)
            root = ET.fromstring(card_bytes)
            self.assertEqual(root.tag, f"{{{SVG_NS}}}svg")
            text = card_bytes.decode("utf-8")
            self.assertIn(STAGES[stage].code, text)
            self.assertIn("D-7 ~ D-1", text)
            self.assertNotIn("7D ", text)  # Nothing below character in left panel

    def test_customize_svg_and_grass_layout(self):
        pet = resolve_pet(CHIIKAWA_MODE)
        self.assertEqual(pet, ("chiikawa", None))

        # 22 prior L0 + 7 completed days L5 + today L0 (excluded!) => LV.5
        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(28, "#ffb38d")] * 7 + [(1, "#1e293b")])
        rendered_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"))
        text_claude = rendered_claude.decode("utf-8")
        root_claude = ET.fromstring(rendered_claude)
        badge_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='chiikawa-level-badge']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(badge_texts, ["LV.5"])
        badge_boxes = root_claude.findall(f".//{{{SVG_NS}}}g[@id='chiikawa-level-badge']/{{{SVG_NS}}}rect")
        self.assertEqual(badge_boxes, [])  # Borderless LV.X without box
        badge_fills = [
            el.get("fill") for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='chiikawa-level-badge']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(badge_fills, ["#ff9eb5"])  # Character signature color only
        panel_texts = [
            el.text for el in root_claude.findall(f".//{{{SVG_NS}}}g[@id='chiikawa-effort-panel']/{{{SVG_NS}}}text")
        ]
        self.assertEqual(panel_texts, [])  # Nothing below character in left panel
        self.assertNotIn("7D ", text_claude)

        # Stage override pins LV.1
        pinned_claude = customize_svg(claude_payload, pet, _make_mock_odometer_svg("120"), stage_override=1)
        self.assertIn(">LV.1<", pinned_claude.decode("utf-8"))

        # Grass badge includes walking Chiikawa + LV badge (no old Hachiware spritesheet)
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 30, streak=0)
        rendered_grass = customize_grass(grass_payload, pet)
        grass_text = rendered_grass.decode("utf-8")
        ET.fromstring(rendered_grass)
        self.assertIn("chiikawa-grass-stage", grass_text)
        self.assertIn("chiikawa-level-badge", grass_text)
        self.assertNotIn("Hachiware", grass_text)

        # Hachiware usage card works cleanly with LV badge above username
        hw_pet = resolve_pet(HACHIWARE_MODE)
        rendered_hw = customize_svg(claude_payload, hw_pet, _make_mock_odometer_svg("120"))
        hw_text = rendered_hw.decode("utf-8")
        ET.fromstring(rendered_hw)
        self.assertIn("Hachiware", hw_text)
        self.assertIn(">LV.5<", hw_text)

    def test_build_pages_per_character_selection(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import build_pages

        self.assertEqual(
            build_pages.parse_characters("all"),
            ("chiikawa", "hachiware", "momonga", "usagi", "rakko"),
        )
        self.assertEqual(build_pages.parse_characters("usagi"), ("usagi",))
        self.assertEqual(build_pages.parse_characters("chiikawa, rakko, chiikawa"), ("chiikawa", "rakko"))
        with self.assertRaises(ValueError):
            build_pages.parse_characters("unknown-char")

        claude_payload = _make_mock_claude_svg([(1, "#1e293b")] * 22 + [(16, "#a55733")] * 7 + [(1, "#1e293b")])
        grass_payload = _make_mock_grass_svg(["#1c2536"] * 22 + ["#c05a30"] * 7 + ["#1c2536"], streak=7)
        odometer_payload = _make_mock_odometer_svg("050")

        def fake_fetch(_username: str, theme: str) -> bytes:
            if theme == "claude":
                return claude_payload
            if theme == "grass-claude":
                return grass_payload
            return odometer_payload

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch("server.fetch_badge", side_effect=fake_fetch):
                generated = build_pages.build_site("tester", CHIIKAWA_MODE, None, out, characters="usagi")
            rel_paths = {rel for _, rel in generated}
            self.assertIn("badges/tester.svg", rel_paths)
            self.assertIn("badges/tester-grass-claude.svg", rel_paths)
            self.assertIn("badges/tester-usagi-claude.svg", rel_paths)
            self.assertIn("badges/tester-usagi-grass-claude.svg", rel_paths)
            self.assertIn("badges/tester-usagi.svg", rel_paths)
            self.assertNotIn("badges/tester-rakko.svg", rel_paths)
            # Single character selection also switches default badge to Usagi
            self.assertIn("usagi-effort-panel", (out / "badges/tester.svg").read_text(encoding="utf-8"))

    def test_build_pages_auto_only_blocks_manual_stage_and_pinned_pet(self):
        import os
        import sys
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import build_pages

        # All-zero D-7..D-1 activity => true auto stage is LV.1
        claude_lv1 = _make_mock_claude_svg([(1, "#1e293b")] * 30)
        grass_lv1 = _make_mock_grass_svg(["#1c2536"] * 30, streak=0)
        odometer_payload = _make_mock_odometer_svg("001")

        def fake_fetch(_username: str, theme: str) -> bytes:
            if theme == "claude":
                return claude_lv1
            if theme == "grass-claude":
                return grass_lv1
            return odometer_payload

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with patch("server.fetch_badge", side_effect=fake_fetch):
                # Even if stage=5 AND pet_spec='hachiware-5', auto_only MUST force auto LV.1
                build_pages.build_site(
                    "tester",
                    "hachiware-5",
                    5,
                    out,
                    characters="hachiware",
                    auto_only=True,
                )
            default_svg = (out / "badges/tester.svg").read_text(encoding="utf-8")
            hw_svg = (out / "badges/tester-hachiware-claude.svg").read_text(encoding="utf-8")
            self.assertIn(">LV.1<", default_svg)
            self.assertNotIn(">LV.5<", default_svg)
            self.assertIn(">LV.1<", hw_svg)
            self.assertNotIn(">LV.5<", hw_svg)

        # CLI: --auto-only rejects explicit --stage 5
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(
                sys,
                "argv",
                ["build_pages.py", "tester", "--auto-only", "--stage", "5", "--output", tmp],
            ):
                with self.assertRaises(SystemExit) as ctx:
                    build_pages.main()
                self.assertEqual(ctx.exception.code, 2)

        # CLI: --auto-only ignores TOKENPHAGE_STAGE=5 env var and unpins TOKENPHAGE_PET_URL=chiikawa-5
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            env_patch = {
                "TOKENPHAGE_STAGE": "5",
                "TOKENPHAGE_CHIIKAWA_STAGE": "5",
                "TOKENPHAGE_PET_URL": "chiikawa-5",
            }
            with patch.dict(os.environ, env_patch, clear=False), patch(
                "server.fetch_badge", side_effect=fake_fetch
            ), patch.object(
                sys,
                "argv",
                ["build_pages.py", "tester", "--characters", "chiikawa", "--auto-only", "--output", tmp],
            ):
                build_pages.main()
            svg_text = (out / "badges/tester.svg").read_text(encoding="utf-8")
            self.assertIn(">LV.1<", svg_text)
            self.assertNotIn(">LV.5<", svg_text)

    def test_github_actions_workflow_enforces_auto_only(self):
        from pathlib import Path

        workflow = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "badge.yml"
        text = workflow.read_text(encoding="utf-8")
        self.assertIn("--auto-only", text)
        self.assertNotIn("TOKENPHAGE_STAGE", text)
        self.assertNotIn("TOKENPHAGE_CHIIKAWA_STAGE", text)
        self.assertNotIn("\n      stage:\n", text)


if __name__ == "__main__":
    unittest.main()
