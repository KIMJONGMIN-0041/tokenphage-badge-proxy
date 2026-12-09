import argparse
import os
from pathlib import Path

from chiikawa import CHARACTERS
from grass_scenes import DEFAULT_GRASS_SCENE, GRASS_SCENES, SUPPORTED_GRASS_SCENES, normalize_grass_scene
from pets import DEFAULT_PET, resolve_pet
from server import BADGE_PATH, render_badge

ALL_CHARACTERS = ("chiikawa", "hachiware", "momonga", "usagi", "rakko")


def parse_characters(spec: str | None) -> tuple[str, ...]:
    """Parse `--characters` (`all` or comma-separated character keys) into an ordered tuple."""
    if not spec or not spec.strip() or spec.strip().lower() == "all":
        return ALL_CHARACTERS
    selected: list[str] = []
    for raw in spec.split(","):
        key = raw.strip().lower()
        if not key:
            continue
        if key == "all":
            return ALL_CHARACTERS
        if key not in ALL_CHARACTERS:
            raise ValueError(f"Unsupported character: {key}. Choose from: all, {', '.join(ALL_CHARACTERS)}")
        if key not in selected:
            selected.append(key)
    return tuple(selected) if selected else ALL_CHARACTERS


def _badge_section_html(title: str, path: str, alt: str, accent: str) -> str:
    return f"""  <section style="--accent:{accent}">
    <h2>{title}</h2>
    <a href="{path}"><img src="{path}" alt="{alt}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>"""


def build_site(
    username: str,
    pet_spec: str,
    stage: int | None,
    output: Path,
    characters: str | None = None,
    scene: str | None = None,
    auto_only: bool = False,
) -> list[tuple[str, str]]:
    """Build static SVGs and index.html for the selected character(s). Returns list of (label, rel_path)."""
    selected = parse_characters(characters)
    resolved_scene = normalize_grass_scene(scene)
    effective_stage = None if auto_only else stage
    badges_dir = output / "badges"
    badges_dir.mkdir(parents=True, exist_ok=True)

    # Determine primary pet for default `badges/{username}.svg` & `badges/{username}-grass-claude.svg`.
    if len(selected) == 1 and pet_spec == DEFAULT_PET:
        primary_spec = CHARACTERS[selected[0]].mode
    else:
        primary_spec = pet_spec
    primary_pet = resolve_pet(primary_spec)
    if auto_only and primary_pet[0] in CHARACTERS:
        # Enforce automatic D-7 ~ D-1 stage calculation (strip any pinned stage like `hachiware-5`).
        primary_pet = (primary_pet[0], None)

    generated: list[tuple[str, str]] = []
    rendered_cache: dict[tuple[str, str, str | None], bytes] = {}

    def get_svg(char_key: str, pet_obj, theme: str, grass_scene: str | None = None) -> bytes:
        scene_key = grass_scene if theme == "grass-claude" else None
        cache_key = (char_key, theme, scene_key)
        if cache_key not in rendered_cache:
            rendered_cache[cache_key] = render_badge(
                username, pet_obj, theme, stage_override=effective_stage, scene=scene_key
            )
        return rendered_cache[cache_key]

    # Always write primary default aliases for stable README URLs.
    primary_key = primary_pet[0] if primary_pet[0] in CHARACTERS else "primary"
    primary_accent = CHARACTERS[primary_key].brand_accent if primary_key in CHARACTERS else "#ff9eb5"
    primary_name = CHARACTERS[primary_key].display_name if primary_key in CHARACTERS else "Default"

    primary_claude_path = f"badges/{username}.svg"
    (output / primary_claude_path).write_bytes(get_svg(primary_key, primary_pet, "claude"))
    generated.append((f"{primary_name} Usage Card (default)", primary_claude_path))

    primary_grass_path = f"badges/{username}-grass-claude.svg"
    (output / primary_grass_path).write_bytes(
        get_svg(primary_key, primary_pet, "grass-claude", grass_scene=resolved_scene)
    )
    generated.append((f"{primary_name} Annual Heatmap (default · {resolved_scene})", primary_grass_path))

    # Build per-character badges (Usage Card, Annual Heatmap, 7-Day Effort Report).
    usage_sections: list[str] = []
    grass_sections: list[str] = []
    scene_sections: list[str] = []
    weekly_sections: list[str] = []

    if primary_key == "chiikawa" or len(selected) == 1:
        usage_sections.append(
            _badge_section_html(
                f"Usage card ({primary_name} · default URL)",
                primary_claude_path,
                f"TokenPhage usage card for {username}",
                primary_accent,
            )
        )
        grass_sections.append(
            _badge_section_html(
                f"Annual activity heatmap ({primary_name} · default URL · {resolved_scene})",
                primary_grass_path,
                f"Annual token activity for {username}",
                primary_accent,
            )
        )

    for char_key in selected:
        spec = CHARACTERS[char_key]
        char_pet = resolve_pet(spec.mode)

        claude_rel = f"badges/{username}-{char_key}-claude.svg"
        (output / claude_rel).write_bytes(get_svg(char_key, char_pet, "claude"))
        generated.append((f"{spec.display_name} Usage Card", claude_rel))
        if not (char_key == primary_key and (primary_key == "chiikawa" or len(selected) == 1)):
            usage_sections.append(
                _badge_section_html(
                    f"Usage card ({spec.display_name} · D-7~D-1 LV.1-5)",
                    claude_rel,
                    f"TokenPhage {spec.display_name} usage card for {username}",
                    spec.brand_accent,
                )
            )

        grass_rel = f"badges/{username}-{char_key}-grass-claude.svg"
        (output / grass_rel).write_bytes(
            get_svg(char_key, char_pet, "grass-claude", grass_scene=resolved_scene)
        )
        generated.append((f"{spec.display_name} Annual Heatmap", grass_rel))
        if not (char_key == primary_key and (primary_key == "chiikawa" or len(selected) == 1)):
            grass_sections.append(
                _badge_section_html(
                    f"Annual activity heatmap ({spec.display_name} · LV.1-5)",
                    grass_rel,
                    f"Annual token activity with {spec.display_name} for {username}",
                    spec.brand_accent,
                )
            )

        weekly_rel = f"badges/{username}-{char_key}.svg"
        (output / weekly_rel).write_bytes(get_svg(char_key, char_pet, char_key))
        generated.append((f"{spec.display_name} 7-Day Report", weekly_rel))
        weekly_sections.append(
            _badge_section_html(
                f"7-Day {spec.display_name} Effort Report (D-7 ~ D-1)",
                weekly_rel,
                f"7-day {spec.display_name} effort report for {username}",
                spec.brand_accent,
            )
        )

    # Also emit all 3 Chiikawa-world Grass play-space scene variants for the primary character.
    for scene_key, scene_spec in GRASS_SCENES.items():
        scene_rel = f"badges/{username}-grass-{scene_key}.svg"
        (output / scene_rel).write_bytes(
            get_svg(primary_key, primary_pet, "grass-claude", grass_scene=scene_key)
        )
        generated.append((f"Grass Play-Space · {scene_spec.title}", scene_rel))
        scene_sections.append(
            _badge_section_html(
                f"Grass Play-Space · {scene_spec.title} ({scene_spec.ko_label})",
                scene_rel,
                f"Annual token activity in {scene_spec.title} for {username}",
                scene_spec.accent,
            )
        )

    sections = usage_sections + grass_sections + scene_sections + weekly_sections
    char_summary = ", ".join(CHARACTERS[c].display_name for c in selected)

    (output / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{username} · TokenPhage</title>
<style>
  body {{ max-width: 52rem; margin: 3rem auto; padding: 0 1.25rem; background: #1c1c1f; color: #e8e8ec; font: 15px/1.6 system-ui, sans-serif; }}
  h1, h2 {{ color: #fff; }}
  .meta {{ color: #afafb4; margin-top: -.5rem; }}
  section {{ margin: 2rem 0; padding: 1.25rem; background: #242426; border: 1px solid #38383f; border-radius: 12px; }}
  section h2 {{ border-left: 3px solid var(--accent, #ff9eb5); padding-left: .6rem; }}
  input {{ width: 100%; box-sizing: border-box; padding: .55rem .7rem; margin-top: .35rem; background: #1b1b1e; color: var(--accent, #ff9eb5); border: 1px solid #44444d; border-radius: 6px; font: 13px ui-monospace, monospace; }}
</style>
<main>
  <h1>TokenPhage badges for {username}</h1>
  <p class="meta">Characters built: {char_summary} · Grass scene: {resolved_scene}</p>
{chr(10).join(sections)}
</main>
<script>
for (const section of document.querySelectorAll("section")) {{
  const image = section.querySelector("img");
  const field = section.querySelector("input");
  field.value = "![" + image.alt + "](" + image.src + ")";
  field.addEventListener("focus", () => field.select());
  field.closest("p").hidden = false;
}}
</script>
</html>
""", encoding="utf-8")

    return generated


def main():
    parser = argparse.ArgumentParser(description="Build the static TokenPhage badge site.")
    parser.add_argument("username")
    parser.add_argument("--pet", default=os.environ.get("TOKENPHAGE_PET_URL") or DEFAULT_PET)
    parser.add_argument(
        "--characters",
        default=os.environ.get("TOKENPHAGE_CHARACTERS") or "all",
        help=f"Characters to generate: 'all' or comma-separated subset of {', '.join(ALL_CHARACTERS)}.",
    )
    parser.add_argument(
        "--stage",
        type=int,
        choices=range(1, 6),
        default=None,
        help="Optional local character stage override (1-5); disallowed when --auto-only is set.",
    )
    parser.add_argument(
        "--auto-only",
        action="store_true",
        help="Enforce automatic D-7..D-1 stage calculation only; ignore TOKENPHAGE_STAGE and unpin stages like chiikawa-5.",
    )
    parser.add_argument(
        "--scene",
        choices=SUPPORTED_GRASS_SCENES,
        default=normalize_grass_scene(os.environ.get("TOKENPHAGE_GRASS_SCENE") or DEFAULT_GRASS_SCENE),
        help="Grass play-space background scene (meadow, ramen, sakura, or camping).",
    )
    parser.add_argument("--output", type=Path, default=Path("_site"))
    args = parser.parse_args()
    if not BADGE_PATH.fullmatch(f"/badge/{args.username}"):
        parser.error("Expected a GitHub username")

    if args.auto_only:
        if args.stage is not None:
            parser.error("--stage cannot be used with --auto-only")
        effective_stage = None
    elif args.stage is not None:
        effective_stage = args.stage
    else:
        stage_env = os.environ.get("TOKENPHAGE_STAGE") or os.environ.get("TOKENPHAGE_CHIIKAWA_STAGE")
        if stage_env and stage_env.strip().lower() != "auto":
            try:
                parsed_env_stage = int(stage_env.strip())
            except ValueError:
                parser.error(f"Invalid TOKENPHAGE_STAGE value: {stage_env!r}")
            if parsed_env_stage not in range(1, 6):
                parser.error("TOKENPHAGE_STAGE must be between 1 and 5")
            effective_stage = parsed_env_stage
        else:
            effective_stage = None

    try:
        generated = build_site(
            args.username,
            args.pet,
            effective_stage,
            args.output,
            characters=args.characters,
            scene=args.scene,
            auto_only=args.auto_only,
        )
    except ValueError as err:
        parser.error(str(err))

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        stage_summary = (
            "auto (D-7 ~ D-1 · enforced)"
            if args.auto_only
            else (str(effective_stage) if effective_stage is not None else "auto (D-7 ~ D-1)")
        )
        lines = [
            f"## TokenPhage Badges Built for `@{args.username}`",
            "",
            f"- **Characters**: `{args.characters}`",
            f"- **Stage**: `{stage_summary}`",
            f"- **Grass scene**: `{args.scene}`",
            "",
            "| Badge | Relative Path |",
            "| --- | --- |",
        ]
        for label, rel in generated:
            lines.append(f"| {label} | `{rel}` |")
        lines.append("")
        with Path(summary_path).open("a", encoding="utf-8") as fh:
            fh.write("\n".join(lines))


if __name__ == "__main__":
    main()
