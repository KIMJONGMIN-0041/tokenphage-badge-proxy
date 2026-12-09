# TokenPhage Badge Proxy (Chiikawa LV.1–5 + Momonga LV.1–5 + Hachiware)

Show your TokenPhage usage in your GitHub profile README with animated badges hosted on your own GitHub Pages site. This project fetches your badge SVGs from the official TokenPhage API, analyzes your **previous 7 completed days (`D-7 ~ D-1`, excluding today)**, and renders animated **Chiikawa LV.1–LV.5**, **Momonga LV.1–LV.5** (based on [`codex-pets.net/#/pets/momonga`](https://codex-pets.net/#/pets/momonga)), and **Hachiware (`hachiware-svg`)** badges. [Original TokenPhage badges](https://github.com/TOKENPHAGE/tokenphage-api)

## 7-Day Evolution Stages (LV.1–LV.5)

Your completed 7-day TokenPhage activity (`[-8:-1]`, excluding today's in-progress day) is scored (`0–100`, combining 70% daily intensity, 20% active days out of 7, and 10% peak-day effort) and mapped to five custom animated SVGs for each character:

### Chiikawa (`chiikawa-stages` · with Walking Motion)

![Chiikawa 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/chiikawa-stages.svg)

### Momonga (`momonga-stages`)

![Momonga 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/momonga-stages.svg)

| Stage | Score | Title | Chiikawa | Momonga (Canon Lore) |
| --- | --- | --- | --- | --- |
| **LV.1** | `0–24` | `RESTING` | Sleeping on a lavender pillow & sleepy waddle | Lounging lazily atop its own fluffy blue tail (`꼬리 뒹굴기`) |
| **LV.2** | `25–44` | `WARMING UP` | Holding a warm mug & cheerful waddle | Signature cheek-cupping "Praise me!" charm pose (`귀여운 척 어필`) |
| **LV.3** | `45–64` | `FOCUSED` | Glasses on, laptop coding & brisk study walk | Canon red Kani (crab) headband hugging a peach (`카니 머리띠·간식`) |
| **LV.4** | `65–81` | `OVERDRIVE` | Wielding the Sasumata with flames & charging run | Dark Magical Demon-Wing Skull Wand & fang overdrive (`다크 매지컬 폭주`) |
| **LV.5** | `82–100` | `AWAKENED` | Golden crown, cosmic halo & joyful prance | Flying-squirrel full-spread mid-air glide & imp wings (`하늘다람쥐 활강`) |

See [docs/CHIIKAWA_STAGES_GUIDE.md](docs/CHIIKAWA_STAGES_GUIDE.md) and [docs/MOMONGA_STAGES_GUIDE.md](docs/MOMONGA_STAGES_GUIDE.md) for the complete Korean design, SVG conversion pipeline, and code integration guides.

## Preview

**Usage card · Chiikawa** (`claude`) shows your walking 7-day Chiikawa stage in a clean left panel with a compact `LV.X` badge right above your username.

![Example usage card with walking 7-day Chiikawa stage](docs/previews/chiikawa-claude.svg)

**Usage card · Momonga** (`claude&pet=momonga-stages`) shows your dynamic 7-day Momonga stage with the matching compact `LV.X` badge above your username.

![Example usage card with dynamic 7-day Momonga stage](docs/previews/momonga-claude.svg)

**Usage card · Hachiware** (`hachiware`) shows the animated `hachiware-svg` character with the same compact `LV.X` badge above your username.

![Example usage card with animated Hachiware](docs/previews/hachiware-claude.svg)

**Annual activity heatmap** (`grass-claude`) shows **Chiikawa (LV.1–5) + Hachiware (`hachiware-svg`) walking together** (or Momonga patrolling when `pet=momonga-stages`) across the starry night camping scene above your purple heatmap.

![Example annual activity badge with Chiikawa and Hachiware walking together](docs/previews/chiikawa-grass.svg)

![Example annual activity badge with Momonga above a purple heatmap](docs/previews/momonga-grass.svg)

**7-Day Effort Reports** (`chiikawa` / `momonga`) visualize the 7 completed days (`D-7 ~ D-1`, excluding today), effort score (`/100`), streak, and progress toward the next level.

![Example 7-day Chiikawa effort report badge](docs/previews/chiikawa-weekly.svg)

![Example 7-day Momonga effort report badge](docs/previews/momonga-weekly.svg)

## Publish your badges on GitHub Pages

1. Sync your usage to TokenPhage with your GitHub username. [TokenPhage CLI guide](https://github.com/TOKENPHAGE/tokenphage-cli)
2. Fork this repository into your GitHub account, enable **Actions**, and set **Settings → Pages → Source** to **GitHub Actions**.
3. Run **Actions → Publish TokenPhage badge → Run workflow** on `main` (refreshes every 6 hours and on every push to `main`).

```markdown
![TokenPhage usage card (Chiikawa)](https://OWNER.github.io/REPOSITORY/badges/USERNAME.svg)
![TokenPhage usage card (Momonga)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga-claude.svg)
![TokenPhage usage card (Hachiware)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware.svg)
![TokenPhage annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-grass-claude.svg)
![TokenPhage 7-day Chiikawa report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-chiikawa.svg)
![TokenPhage 7-day Momonga report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga.svg)
```

## Customize your fork

| Variable | When to use it |
| --- | --- |
| `TOKENPHAGE_USERNAME` | Set this if the TokenPhage username differs from the fork owner. |
| `TOKENPHAGE_PET_URL` | Defaults to `chiikawa-stages` (auto `D-7 ~ D-1` LV.1–LV.5). Set to `momonga-stages`, `hachiware`, `chiikawa-1`..`5`, `momonga-1`..`5`, or any Codex Pets URL (`https://codex-pets.net/#/pets/momonga`). |
| `TOKENPHAGE_STAGE` | Optional `1`–`5` to pin a specific stage while keeping live stats (`TOKENPHAGE_CHIIKAWA_STAGE` is also supported). |

## Preview locally

```bash
python3 -m pip install -r requirements.txt
python3 build_pages.py YOUR_USERNAME
python3 -m http.server 8000 --directory _site
```

Run the interactive local server with `python3 server.py` (`http://localhost:8787`):
- `/badge/YOUR_USERNAME?theme=claude`
- `/badge/YOUR_USERNAME?theme=claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=hachiware`
- `/badge/YOUR_USERNAME?theme=grass-claude`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=chiikawa`
- `/badge/YOUR_USERNAME?theme=momonga`
- `/badge/YOUR_USERNAME?theme=momonga&stage=5`
