# TokenPhage Badge Proxy (with 7-Day Chiikawa & Momonga Stages)

Show your TokenPhage usage in your GitHub profile README with animated badges hosted on your own GitHub Pages site. This project fetches your badge SVGs from the official TokenPhage API, analyzes your **last 7 days of usage**, and dynamically evolves built-in animated **Chiikawa** (`chiikawa-stages`) or **Momonga** (`momonga-stages`, based on [`codex-pets.net/#/pets/momonga`](https://codex-pets.net/#/pets/momonga)) characters across **LV.1–LV.5** (or renders any Codex Pets character you choose). [Original TokenPhage badges](https://github.com/TOKENPHAGE/tokenphage-api)

## 7-Day Evolution Stages (LV.1–LV.5)

Your recent 7-day TokenPhage activity is scored (`0–100`, combining 70% daily intensity, 20% active days out of 7, and 10% peak-day effort) and mapped to five custom animated SVGs for each built-in character:

### Chiikawa (`chiikawa-stages`)

![Chiikawa 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/chiikawa-stages.svg)

### Momonga (`momonga-stages`)

![Momonga 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/momonga-stages.svg)

| Stage | Score | Title | Chiikawa | Momonga |
| --- | --- | --- | --- | --- |
| **LV.1** | `0–24` | `RESTING` (휴식 중) | Recharging on a lavender pillow | Curled up asleep on a lavender pillow with fluffy blue tail |
| **LV.2** | `25–44` | `WARMING UP` (워밍업) | Steady warm-up with a warm mug | Smug cozy warm-up holding a steaming mug |
| **LV.3** | `45–64` | `FOCUSED` (집중 코딩) | Glasses on, coding on a laptop | Round glasses & determined brows coding on a laptop |
| **LV.4** | `65–81` | `OVERDRIVE` (풀파워 몰입) | Sasumata with burning purple/pink aura | Pastel-blue/lavender Sasumata with chaotic overdrive flames |
| **LV.5** | `82–100` | `AWAKENED` (전설의 각성) | Crowned Chiikawa with cosmic halo | Crowned Momonga leaping with ice-blue halo & golden rays |

See [docs/CHIIKAWA_STAGES_GUIDE.md](docs/CHIIKAWA_STAGES_GUIDE.md) and [docs/MOMONGA_STAGES_GUIDE.md](docs/MOMONGA_STAGES_GUIDE.md) for the complete Korean design, SVG conversion pipeline, and code integration guides.

## Preview

**Usage card** (`claude`) shows your dynamic 7-day Chiikawa or Momonga stage alongside cumulative Agent runtime, total tokens, cache hit rate, 30-day usage, and top five models.

![Example usage card with dynamic 7-day Chiikawa stage](docs/previews/chiikawa-claude.svg)

![Example usage card with dynamic 7-day Momonga stage](docs/previews/momonga-claude.svg)

**7-Day Effort Report** (`chiikawa` / `momonga`) visualizes each day of the past week (`D-6` to `NOW`), your weekly effort score (`/100`), streak, and progress toward the next evolution stage.

![Example 7-day Chiikawa effort report badge](docs/previews/chiikawa-weekly.svg)

![Example 7-day Momonga effort report badge](docs/previews/momonga-weekly.svg)

**Annual activity heatmap** (`grass-claude`) shows a year of daily token usage with your current-stage character patrolling above the heatmap.

![Example annual activity badge with Chiikawa above a purple heatmap](docs/previews/chiikawa-grass.svg)

![Example annual activity badge with Momonga above a purple heatmap](docs/previews/momonga-grass.svg)

## Publish your badges on GitHub Pages

1. Sync your usage to TokenPhage with your GitHub username. [TokenPhage CLI guide](https://github.com/TOKENPHAGE/tokenphage-cli)
2. Fork this repository into your GitHub account. In your fork, open **Actions** and enable workflows.
3. Under **Settings → Pages → Build and deployment → Source**, select **GitHub Actions**.
4. Open **Actions → Publish TokenPhage badge → Run workflow** and run it on `main`. The workflow uses the fork owner's GitHub username by default.
5. When the deployment finishes, open the **github-pages** deployment URL. Copy the **Profile README Markdown** beneath any badge and paste it into your profile `README.md`.

The workflow refreshes all four SVGs every six hours and after pushes to `main`.

```markdown
![TokenPhage usage card](https://OWNER.github.io/REPOSITORY/badges/USERNAME.svg)
![TokenPhage 7-day Chiikawa report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-chiikawa.svg)
![TokenPhage 7-day Momonga report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga.svg)
![TokenPhage annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-grass-claude.svg)
```

## Customize your fork

Under **Settings → Secrets and variables → Actions → Variables**, you can set any of these repository variables:

| Variable | When to use it |
| --- | --- |
| `TOKENPHAGE_USERNAME` | Set this to the GitHub username synced with TokenPhage if it differs from the fork owner. |
| `TOKENPHAGE_PET_URL` | Defaults to `chiikawa-stages` (auto 7-day LV.1–LV.5). Set to `momonga-stages` for auto 7-day Momonga, `chiikawa-1`..`5` / `momonga-1`..`5` to pin a stage, or any Codex Pets page URL such as `https://codex-pets.net/#/pets/momonga` or `https://codex-pets.net/#/pets/chiikawa-svg`. |
| `TOKENPHAGE_STAGE` | Optional integer `1`–`5` to force a specific character stage while keeping your live 7-day stats (`TOKENPHAGE_CHIIKAWA_STAGE` is also supported). |

## Preview locally

```bash
python3 -m pip install -r requirements.txt
python3 build_pages.py YOUR_USERNAME
python3 -m http.server 8000 --directory _site
```

Preview Momonga, pin a specific stage, or switch to a Codex Pets character:

```bash
python3 build_pages.py YOUR_USERNAME --pet momonga-stages
python3 build_pages.py YOUR_USERNAME --pet momonga-stages --stage 5
python3 build_pages.py YOUR_USERNAME --pet "https://codex-pets.net/#/pets/momonga"
```

To try different usernames, stages, characters, and themes interactively, run `python3 server.py` and open `http://localhost:8787`. Direct endpoints:

- `/badge/YOUR_USERNAME?theme=claude`
- `/badge/YOUR_USERNAME?theme=claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=chiikawa`
- `/badge/YOUR_USERNAME?theme=momonga`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=momonga&stage=5`
