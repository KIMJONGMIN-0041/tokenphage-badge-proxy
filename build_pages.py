import argparse
import os
from pathlib import Path

from pets import DEFAULT_PET, RAKKO_MODE, resolve_pet
from server import BADGE_PATH, render_badge


def _env_stage():
    raw = os.environ.get("TOKENPHAGE_STAGE") or os.environ.get("TOKENPHAGE_CHIIKAWA_STAGE")
    return int(raw) if raw else None


def main():
    parser = argparse.ArgumentParser(description="Build the static TokenPhage badge site.")
    parser.add_argument("username")
    parser.add_argument("--pet", default=os.environ.get("TOKENPHAGE_PET_URL") or DEFAULT_PET)
    parser.add_argument(
        "--stage",
        type=int,
        choices=range(1, 6),
        default=_env_stage(),
        help="Optional stage override (1-5); defaults to automatic D-7..D-1 usage analysis.",
    )
    parser.add_argument("--output", type=Path, default=Path("_site"))
    args = parser.parse_args()
    if not BADGE_PATH.fullmatch(f"/badge/{args.username}"):
        parser.error("Expected a GitHub username")

    pet = resolve_pet(args.pet)
    rakko_pet = resolve_pet(RAKKO_MODE)
    svg = render_badge(args.username, pet, "claude", stage_override=args.stage)
    relative_path = f"badges/{args.username}.svg"
    badge = args.output / relative_path
    badge.parent.mkdir(parents=True, exist_ok=True)
    badge.write_bytes(svg)

    hachiware_path = f"badges/{args.username}-hachiware.svg"
    (args.output / hachiware_path).write_bytes(
        render_badge(args.username, pet, "hachiware", stage_override=args.stage)
    )

    chiikawa_path = f"badges/{args.username}-chiikawa.svg"
    (args.output / chiikawa_path).write_bytes(
        render_badge(args.username, pet, "chiikawa", stage_override=args.stage)
    )

    grass_path = f"badges/{args.username}-grass-claude.svg"
    (args.output / grass_path).write_bytes(
        render_badge(args.username, pet, "grass-claude", stage_override=args.stage)
    )

    rakko_claude_path = f"badges/{args.username}-rakko-claude.svg"
    (args.output / rakko_claude_path).write_bytes(
        render_badge(args.username, rakko_pet, "claude", stage_override=args.stage)
    )

    rakko_grass_path = f"badges/{args.username}-rakko-grass-claude.svg"
    (args.output / rakko_grass_path).write_bytes(
        render_badge(args.username, rakko_pet, "grass-claude", stage_override=args.stage)
    )

    rakko_path = f"badges/{args.username}-rakko.svg"
    (args.output / rakko_path).write_bytes(
        render_badge(args.username, rakko_pet, "rakko", stage_override=args.stage)
    )

    (args.output / "index.html").write_text(f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{args.username} · TokenPhage</title>
<style>
  body {{ max-width: 52rem; margin: 3rem auto; padding: 0 1.25rem; background: #1c1c1f; color: #e8e8ec; font: 15px/1.6 system-ui, sans-serif; }}
  h1, h2 {{ color: #fff; }}
  section {{ margin: 2rem 0; padding: 1.25rem; background: #242426; border: 1px solid #38383f; border-radius: 12px; }}
  input {{ width: 100%; box-sizing: border-box; padding: .55rem .7rem; margin-top: .35rem; background: #1b1b1e; color: #D08BF5; border: 1px solid #44444d; border-radius: 6px; font: 13px ui-monospace, monospace; }}
</style>
<main>
  <h1>TokenPhage badges for {args.username}</h1>
  <section>
    <h2>Usage card (Chiikawa · D-7~D-1 stage + walking)</h2>
    <a href="{relative_path}"><img src="{relative_path}" alt="TokenPhage usage card for {args.username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Usage card (Hachiware · animated SVG)</h2>
    <a href="{hachiware_path}"><img src="{hachiware_path}" alt="TokenPhage Hachiware usage card for {args.username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Annual activity heatmap (Chiikawa + Hachiware walking)</h2>
    <a href="{grass_path}"><img src="{grass_path}" alt="Annual token activity for {args.username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>7-Day Chiikawa Effort Report (D-7 ~ D-1)</h2>
    <a href="{chiikawa_path}"><img src="{chiikawa_path}" alt="7-day Chiikawa effort report for {args.username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Usage card (Rakko · D-7~D-1 stage + walking)</h2>
    <a href="{rakko_claude_path}"><img src="{rakko_claude_path}" alt="TokenPhage Rakko usage card for {args.username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>Annual activity heatmap (Rakko walking)</h2>
    <a href="{rakko_grass_path}"><img src="{rakko_grass_path}" alt="Annual token activity with Rakko for {args.username}"
      style="max-width:100%;height:auto"></a>
    <p hidden><label>Profile README Markdown<br><input readonly size="80"></label></p>
  </section>
  <section>
    <h2>7-Day Rakko Effort Report (D-7 ~ D-1)</h2>
    <a href="{rakko_path}"><img src="{rakko_path}" alt="7-day Rakko effort report for {args.username}"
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


if __name__ == "__main__":
    main()
