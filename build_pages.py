import argparse
import os
from pathlib import Path

from grass_scenes import DEFAULT_GRASS_SCENE, GRASS_SCENES, SUPPORTED_GRASS_SCENES, normalize_grass_scene
from pets import DEFAULT_PET, HACHIWARE_MODE, MOMONGA_MODE, RAKKO_MODE, USAGI_MODE, resolve_pet
from server import BADGE_PATH, render_badge


def build_site(
    username: str,
    pet_spec: str,
    stage: int | None,
    output: Path,
    scene: str | None = None,
) -> None:
    resolved_scene = normalize_grass_scene(scene)
    pet = resolve_pet(pet_spec)
    hachiware_pet = resolve_pet(HACHIWARE_MODE)
    momonga_pet = resolve_pet(MOMONGA_MODE)
    usagi_pet = resolve_pet(USAGI_MODE)
    rakko_pet = resolve_pet(RAKKO_MODE)

    svg = render_badge(username, pet, "claude", stage_override=stage)
    relative_path = f"badges/{username}.svg"
    badge = output / relative_path
    badge.parent.mkdir(parents=True, exist_ok=True)
    badge.write_bytes(svg)

    hachiware_claude_path = f"badges/{username}-hachiware-claude.svg"
    (output / hachiware_claude_path).write_bytes(
        render_badge(username, hachiware_pet, "claude", stage_override=stage)
    )

    momonga_claude_path = f"badges/{username}-momonga-claude.svg"
    (output / momonga_claude_path).write_bytes(
        render_badge(username, momonga_pet, "claude", stage_override=stage)
    )

    usagi_claude_path = f"badges/{username}-usagi-claude.svg"
    (output / usagi_claude_path).write_bytes(
        render_badge(username, usagi_pet, "claude", stage_override=stage)
    )

    rakko_claude_path = f"badges/{username}-rakko-claude.svg"
    (output / rakko_claude_path).write_bytes(
        render_badge(username, rakko_pet, "claude", stage_override=stage)
    )

    chiikawa_path = f"badges/{username}-chiikawa.svg"
    (output / chiikawa_path).write_bytes(
        render_badge(username, pet, "chiikawa", stage_override=stage)
    )

    hachiware_path = f"badges/{username}-hachiware.svg"
    (output / hachiware_path).write_bytes(
        render_badge(username, hachiware_pet, "hachiware", stage_override=stage)
    )

    momonga_path = f"badges/{username}-momonga.svg"
    (output / momonga_path).write_bytes(
        render_badge(username, momonga_pet, "momonga", stage_override=stage)
    )

    usagi_path = f"badges/{username}-usagi.svg"
    (output / usagi_path).write_bytes(
        render_badge(username, usagi_pet, "usagi", stage_override=stage)
    )

    rakko_path = f"badges/{username}-rakko.svg"
    (output / rakko_path).write_bytes(
        render_badge(username, rakko_pet, "rakko", stage_override=stage)
    )

    grass_path = f"badges/{username}-grass-claude.svg"
    (output / grass_path).write_bytes(
        render_badge(username, pet, "grass-claude", stage_override=stage, scene=resolved_scene)
    )

    hachiware_grass_path = f"badges/{username}-hachiware-grass-claude.svg"
    (output / hachiware_grass_path).write_bytes(
        render_badge(username, hachiware_pet, "grass-claude", stage_override=stage, scene=resolved_scene)
    )

    momonga_grass_path = f"badges/{username}-momonga-grass-claude.svg"
    (output / momonga_grass_path).write_bytes(
        render_badge(username, momonga_pet, "grass-claude", stage_override=stage, scene=resolved_scene)
    )

    usagi_grass_path = f"badges/{username}-usagi-grass-claude.svg"
    (output / usagi_grass_path).write_bytes(
        render_badge(username, usagi_pet, "grass-claude", stage_override=stage, scene=resolved_scene)
    )

    rakko_grass_path = f"badges/{username}-rakko-grass-claude.svg"
    (output / rakko_grass_path).write_bytes(
        render_badge(username, rakko_pet, "grass-claude", stage_override=stage, scene=resolved_scene)
    )

    scene_grass_paths: dict[str, str] = {}
    for scene_key in GRASS_SCENES:
        rel = f"badges/{username}-grass-{scene_key}.svg"
        (output / rel).write_bytes(
            render_badge(username, pet, "grass-claude", stage_override=stage, scene=scene_key)
        )
        scene_grass_paths[scene_key] = rel

    (output / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{username} · TokenPhage</title>
<style>
  body {{ max-width: 52rem; margin: 3rem auto; padding: 0 1.25rem; background: #1c1c1f; color: #e8e8ec; font: 15px/1.6 system-ui, sans-serif; }}
  h1, h2 {{ color: #fff; }}
  section {{ margin: 2rem 0; padding: 1.25rem; background: #242426; border: 1px solid #38383f; border-radius: 12px; }}
  input {{ width: 100%; box-sizing: border-box; padding: .55rem .7rem; margin-top: .35rem; background: #1b1b1e; color: #D08BF5; border: 1px solid #44444d; border-radius: 6px; font: 13px ui-monospace, monospace; }}
  .hachiware input {{ color: #68b8f0; }}
  .usagi input {{ color: #f5c842; }}
</style>
<main>
  <h1>TokenPhage badges for {username}</h1>
  <section>
    <h2>Usage card (Chiikawa · D-7~D-1 stage + walking)</h2>
    <a href="{relative_path}"><img src="{relative_path}" alt="TokenPhage usage card for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section class="hachiware">
    <h2>Usage card (Hachiware · D-7~D-1 LV.1-5 animated SVG)</h2>
    <a href="{hachiware_claude_path}"><img src="{hachiware_claude_path}" alt="TokenPhage Hachiware usage card for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Usage card (Momonga · D-7~D-1 LV.1-5 animated SVG)</h2>
    <a href="{momonga_claude_path}"><img src="{momonga_claude_path}" alt="TokenPhage Momonga usage card for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section class="usagi">
    <h2>Usage card (Usagi · D-7~D-1 LV.1-5 walking SVG)</h2>
    <a href="{usagi_claude_path}"><img src="{usagi_claude_path}" alt="TokenPhage Usagi usage card for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Usage card (Rakko · D-7~D-1 LV.1-5 walking SVG)</h2>
    <a href="{rakko_claude_path}"><img src="{rakko_claude_path}" alt="TokenPhage Rakko usage card for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Annual activity heatmap (Chiikawa · LV.1-5 walking)</h2>
    <a href="{grass_path}"><img src="{grass_path}" alt="Annual token activity for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section class="hachiware">
    <h2>Annual activity heatmap (Hachiware · LV.1-5 sky-blue)</h2>
    <a href="{hachiware_grass_path}"><img src="{hachiware_grass_path}" alt="Annual token activity with Hachiware for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Annual activity heatmap (Momonga · LV.1-5 walking)</h2>
    <a href="{momonga_grass_path}"><img src="{momonga_grass_path}" alt="Annual token activity with Momonga for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section class="usagi">
    <h2>Annual activity heatmap (Usagi · LV.1-5 walking golden)</h2>
    <a href="{usagi_grass_path}"><img src="{usagi_grass_path}" alt="Annual token activity with Usagi for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Annual activity heatmap (Rakko · LV.1-5 walking)</h2>
    <a href="{rakko_grass_path}"><img src="{rakko_grass_path}" alt="Annual token activity with Rakko for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Grass Play-Space · Starry Meadow (별빛 제초 초원)</h2>
    <a href="{scene_grass_paths['meadow']}"><img src="{scene_grass_paths['meadow']}" alt="Annual token activity in Starry Meadow for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Grass Play-Space · Ramen Rou Alley (심야 라멘 로우)</h2>
    <a href="{scene_grass_paths['ramen']}"><img src="{scene_grass_paths['ramen']}" alt="Annual token activity in Ramen Rou Alley for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Grass Play-Space · Moonlit Sakura Cave (달빛 벚꽃 동굴)</h2>
    <a href="{scene_grass_paths['sakura']}"><img src="{scene_grass_paths['sakura']}" alt="Annual token activity in Moonlit Sakura Cave for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>7-Day Chiikawa Effort Report (D-7 ~ D-1)</h2>
    <a href="{chiikawa_path}"><img src="{chiikawa_path}" alt="7-day Chiikawa effort report for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section class="hachiware">
    <h2>7-Day Hachiware Effort Report (D-7 ~ D-1)</h2>
    <a href="{hachiware_path}"><img src="{hachiware_path}" alt="7-day Hachiware effort report for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>7-Day Momonga Effort Report (D-7 ~ D-1)</h2>
    <a href="{momonga_path}"><img src="{momonga_path}" alt="7-day Momonga effort report for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section class="usagi">
    <h2>7-Day Usagi Effort Report (D-7 ~ D-1)</h2>
    <a href="{usagi_path}"><img src="{usagi_path}" alt="7-day Usagi effort report for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>7-Day Rakko Effort Report (D-7 ~ D-1)</h2>
    <a href="{rakko_path}"><img src="{rakko_path}" alt="7-day Rakko effort report for {username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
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


def main():
    parser = argparse.ArgumentParser(description="Build the static TokenPhage badge site.")
    parser.add_argument("username")
    parser.add_argument("--pet", default=os.environ.get("TOKENPHAGE_PET_URL") or DEFAULT_PET)
    stage_env = os.environ.get("TOKENPHAGE_STAGE") or os.environ.get("TOKENPHAGE_CHIIKAWA_STAGE")
    parser.add_argument(
        "--stage",
        type=int,
        choices=range(1, 6),
        default=(int(stage_env) if stage_env else None),
        help="Optional character stage override (1-5); defaults to automatic D-7..D-1 usage analysis.",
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

    build_site(args.username, args.pet, args.stage, args.output, scene=args.scene)


if __name__ == "__main__":
    main()
