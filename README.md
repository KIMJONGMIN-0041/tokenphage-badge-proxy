# TokenPhage Badge Proxy (Chiikawa & Rakko LV.1–5 + Hachiware Walking)

Show your TokenPhage usage in your GitHub profile README with animated badges hosted on your own GitHub Pages site. This project fetches your badge SVGs from the official TokenPhage API, analyzes your **previous 7 completed days (`D-7 ~ D-1`, excluding today)**, and renders walking animated **Chiikawa LV.1–LV.5**, **Rakko LV.1–LV.5**, and **Hachiware (`hachiware-svg`)** badges. [Original TokenPhage badges](https://github.com/TOKENPHAGE/tokenphage-api)

## Chiikawa 7-Day Evolution Stages (LV.1–LV.5 · with Walking Motion)

Your completed 7-day TokenPhage activity (`[-8:-1]`, excluding today's in-progress day) is scored (`0–100`, combining 70% daily intensity, 20% active days out of 7, and 10% peak-day effort) and mapped to five custom walking animated SVGs in the authentic `chiikawa-svg` style:

![Chiikawa 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/chiikawa-stages.svg)

| Stage | Score | Title | Meaning |
| --- | --- | --- | --- |
| **LV.1** | `0–24` | `RESTING` (휴식 중) | Sleeping on a lavender pillow & sleepy pillow-hugging waddle |
| **LV.2** | `25–44` | `WARMING UP` (워밍업) | Holding a warm mug & cheerful waddle |
| **LV.3** | `45–64` | `FOCUSED` (집중 코딩) | Glasses on, laptop coding & brisk study walk |
| **LV.4** | `65–81` | `OVERDRIVE` (풀파워 몰입) | Wielding the Sasumata with flames & charging run |
| **LV.5** | `82–100` | `AWAKENED` (전설의 각성) | Golden crown, cosmic halo & joyful prance |

See [docs/CHIIKAWA_STAGES_GUIDE.md](docs/CHIIKAWA_STAGES_GUIDE.md) for the complete Korean design, SVG walking pipeline, and code integration guide.

## Rakko 7-Day Evolution Stages (LV.1–LV.5 · with Walking Motion)

Inspired by [`codex-pets.net/#/pets/rakko`](https://codex-pets.net/#/pets/rakko) and the #1 Top Hunter **Rakko (ラッコ)** from *Chiikawa*, complete with his cream fluffy otter fur, forehead cross scar, white cape, sweet whipped-cream drink (LV.2), and canonical **gleaming silver-steel broadsword with his engraved face emblem** (LV.4):

![Rakko 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/rakko-stages.svg)

| Stage | Score | Title | Meaning |
| --- | --- | --- | --- |
| **LV.1** | `0–24` | `RESTING` (휴식 중) | Sleeping on a lavender pillow & sleepy pillow-hugging waddle |
| **LV.2** | `25–44` | `WARMING UP` (워밍업) | Holding his favorite whipped-cream sweet drink & cheerful waddle |
| **LV.3** | `45–64` | `FOCUSED` (집중 코딩) | Round glasses, laptop coding & brisk study walk |
| **LV.4** | `65–81` | `OVERDRIVE` (풀파워 몰입) | Wielding his engraved silver-steel broadsword with flames & charging run |
| **LV.5** | `82–100` | `AWAKENED` (전설의 각성) | Golden crown, cosmic halo & joyful prance |

See [docs/RAKKO_STAGES_GUIDE.md](docs/RAKKO_STAGES_GUIDE.md) for Rakko's complete Korean design & weapon accuracy guide.

## Preview

**Usage card · Chiikawa** (`claude`) shows your walking 7-day Chiikawa stage in a clean left panel with a compact `LV.X` badge right above your username.

![Example usage card with walking 7-day Chiikawa stage](docs/previews/chiikawa-claude.svg)

**Usage card · Hachiware** (`hachiware`) shows the animated `hachiware-svg` character with the same compact `LV.X` badge above your username.

![Example usage card with animated Hachiware](docs/previews/hachiware-claude.svg)

**Annual activity heatmap** (`grass-claude`) shows **both Chiikawa (LV.1–5) and Hachiware (`hachiware-svg`) walking together** across the starry night camping scene above your purple heatmap.

![Example annual activity badge with Chiikawa and Hachiware walking together](docs/previews/chiikawa-grass.svg)

**7-Day Chiikawa Effort Report** (`chiikawa`) visualizes the 7 completed days (`D-7 ~ D-1`, excluding today), effort score (`/100`), streak, and progress toward the next level.

![Example 7-day Chiikawa effort report badge](docs/previews/chiikawa-weekly.svg)

**Usage card · Rakko** (`rakko-claude` or `?pet=rakko-stages`) shows your walking 7-day Rakko stage with his canonical sword/sweet-drink props and compact `LV.X` badge.

![Example usage card with walking 7-day Rakko stage](docs/previews/rakko-claude.svg)

**Annual activity heatmap · Rakko** (`rakko-grass`) shows walking Rakko patrolling across the starry night camping scene with his stage avatar and `LV.X` badge.

![Example annual activity badge with walking Rakko](docs/previews/rakko-grass.svg)

**7-Day Rakko Effort Report** (`rakko`) visualizes your `D-7 ~ D-1` weekly effort score and evolution progress with walking Rakko.

![Example 7-day Rakko effort report badge](docs/previews/rakko-weekly.svg)

## Publish your badges on GitHub Pages

1. Sync your usage to TokenPhage with your GitHub username. [TokenPhage CLI guide](https://github.com/TOKENPHAGE/tokenphage-cli)
2. Fork this repository into your GitHub account, enable **Actions**, and set **Settings → Pages → Source** to **GitHub Actions**.
3. Run **Actions → Publish TokenPhage badge → Run workflow** on `main` (refreshes every 6 hours and on every push to `main`).

```markdown
![TokenPhage usage card (Chiikawa)](https://OWNER.github.io/REPOSITORY/badges/USERNAME.svg)
![TokenPhage usage card (Rakko)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko-claude.svg)
![TokenPhage usage card (Hachiware)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware.svg)
![TokenPhage annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-grass-claude.svg)
![TokenPhage annual activity (Rakko)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko-grass-claude.svg)
![TokenPhage 7-day Chiikawa report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-chiikawa.svg)
![TokenPhage 7-day Rakko report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko.svg)
```

## Customize your fork

| Variable | When to use it |
| --- | --- |
| `TOKENPHAGE_USERNAME` | Set this if the TokenPhage username differs from the fork owner. |
| `TOKENPHAGE_PET_URL` | Defaults to `chiikawa-stages` (auto `D-7 ~ D-1` LV.1–LV.5). Set to `rakko-stages`, `rakko-1`..`rakko-5`, `hachiware`, `chiikawa-1`..`chiikawa-5`, or any Codex Pets URL (`https://codex-pets.net/#/pets/rakko`). |
| `TOKENPHAGE_STAGE` | Optional `1`–`5` to pin a specific stage while keeping live stats (also accepts legacy `TOKENPHAGE_CHIIKAWA_STAGE`). |

## Preview locally

```bash
python3 -m pip install -r requirements.txt
python3 build_pages.py YOUR_USERNAME
python3 -m http.server 8000 --directory _site
```

Run the interactive local server with `python3 server.py` (`http://localhost:8787`):
- `/badge/YOUR_USERNAME?theme=claude`
- `/badge/YOUR_USERNAME?theme=rakko-claude`
- `/badge/YOUR_USERNAME?theme=hachiware`
- `/badge/YOUR_USERNAME?theme=grass-claude`
- `/badge/YOUR_USERNAME?theme=rakko-grass`
- `/badge/YOUR_USERNAME?theme=chiikawa`
- `/badge/YOUR_USERNAME?theme=rakko`
- `/badge/YOUR_USERNAME?theme=rakko-claude&stage=4`
