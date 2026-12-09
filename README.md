# TokenPhage Badge Proxy (Chiikawa · Hachiware · Momonga · Usagi LV.1–5)

Show your TokenPhage usage in your GitHub profile README with animated badges hosted on your own GitHub Pages site. This project fetches your badge SVGs from the official TokenPhage API, analyzes your **previous 7 completed days (`D-7 ~ D-1`, excluding today)**, and renders animated **Chiikawa LV.1–LV.5**, **Hachiware LV.1–LV.5** (based on [`codex-pets.net/#/pets/hachiware-svg`](https://codex-pets.net/#/pets/hachiware-svg)), **Momonga LV.1–LV.5** (based on [`codex-pets.net/#/pets/momonga`](https://codex-pets.net/#/pets/momonga)), and **Usagi LV.1–LV.5** (based on [`codex-pets.net/#/pets/usagi-spencer`](https://codex-pets.net/#/pets/usagi-spencer)) badges. [Original TokenPhage badges](https://github.com/TOKENPHAGE/tokenphage-api)

## 7-Day Evolution Stages (LV.1–LV.5)

Your completed 7-day TokenPhage activity (`[-8:-1]`, excluding today's in-progress day) is scored (`0–100`, combining 70% daily intensity, 20% active days out of 7, and 10% peak-day effort) and mapped to five custom animated SVGs for each character:

### Chiikawa (`chiikawa-stages` · with Walking Motion)

![Chiikawa 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/chiikawa-stages.svg)

### Hachiware (`hachiware-stages`)

![Hachiware 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/hachiware-stages.svg)

### Momonga (`momonga-stages`)

![Momonga 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/momonga-stages.svg)

### Usagi (`usagi-stages` · with Walking Motion & Explosive Staff)

![Usagi 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/usagi-stages.svg)

| Stage | Score | Title | Chiikawa | Hachiware | Momonga (Canon Lore) | Usagi |
| --- | --- | --- | --- | --- | --- | --- |
| **LV.1** | `0–24` | `RESTING` (휴식 중) | Sleeping on a lavender pillow & sleepy waddle | Sleeping on a sky-blue pillow with breathing & `z Z` | Lounging lazily atop its own fluffy blue tail (`꼬리 뒹굴기`) | Curled up on a cream pillow & sleepy pillow-hugging waddle |
| **LV.2** | `25–44` | `WARMING UP` (워밍업) | Holding a warm mug & cheerful waddle | Holding a heart mug with rising steam & cozy sway | Signature cheek-cupping "Praise me!" charm pose (`귀여운 척 어필`) | Holding a terracotta mug & cheerful waddle |
| **LV.3** | `45–64` | `FOCUSED` (집중 코딩) | Glasses on, laptop coding & brisk study walk | Round glasses, rhythmic laptop typing & cyan sparkles | Canon red Kani (crab) headband hugging a peach (`카니 머리띠·간식`) | Round glasses, laptop coding & brisk study walk |
| **LV.4** | `65–81` | `OVERDRIVE` (풀파워 몰입) | Wielding the Sasumata with flames & charging run | Iconic **blue Sasumata** with electric sky-blue flames & aura ring | Dark Magical Demon-Wing Skull Wand & fang overdrive (`다크 매지컬 폭주`) | Canon **yellow-and-white explosive Subjugation Staff (討伐棒)** firing sparks & charging run |
| **LV.5** | `82–100` | `AWAKENED` (전설의 각성) | Golden crown, cosmic halo & joyful prance | Crowned 8-frame animated **puking Hachiware** (`hachiware-svg`) with sky-blue halo & golden rays | Flying-squirrel full-spread mid-air glide & imp wings (`하늘다람쥐 활강`) | Crowned starry-eyed Usagi with golden sunburst halo & joyful prance |

See [docs/CHIIKAWA_STAGES_GUIDE.md](docs/CHIIKAWA_STAGES_GUIDE.md), [docs/HACHIWARE_STAGES_GUIDE.md](docs/HACHIWARE_STAGES_GUIDE.md), [docs/MOMONGA_STAGES_GUIDE.md](docs/MOMONGA_STAGES_GUIDE.md), and [docs/USAGI_STAGES_GUIDE.md](docs/USAGI_STAGES_GUIDE.md) for the complete Korean design, SVG conversion pipeline, and code integration guides.

## Preview

**Usage card · Chiikawa** (`claude`) shows your walking 7-day Chiikawa stage in a clean left panel with a compact `LV.X` badge right above your username.

![Example usage card with walking 7-day Chiikawa stage](docs/previews/chiikawa-claude.svg)

**Usage card · Hachiware** (`claude&pet=hachiware-stages`) shows your dynamic 7-day Hachiware LV.1–5 stage with sky-blue accents and a compact `LV.X` badge above your username.

![Example usage card with dynamic 7-day Hachiware stage](docs/previews/hachiware-claude.svg)

**Usage card · Momonga** (`claude&pet=momonga-stages`) shows your dynamic 7-day Momonga stage with the matching compact `LV.X` badge above your username.

![Example usage card with dynamic 7-day Momonga stage](docs/previews/momonga-claude.svg)

**Usage card · Usagi** (`claude&pet=usagi-stages`) shows your walking 7-day Usagi LV.1–5 stage with golden accents and a compact `LV.X` badge above your username.

![Example usage card with walking 7-day Usagi stage](docs/previews/usagi-claude.svg)

**Annual activity heatmap** (`grass-claude`) shows **Chiikawa (LV.1–5) + Hachiware (`hachiware-svg`) walking together**, or Hachiware / Momonga LV.1–5 patrolling when selected via `pet`.

![Example annual activity badge with Chiikawa and Hachiware walking together](docs/previews/chiikawa-grass.svg)

![Example annual activity badge with Hachiware above a sky-blue heatmap](docs/previews/hachiware-grass.svg)

![Example annual activity badge with Momonga above a purple heatmap](docs/previews/momonga-grass.svg)

![Example annual activity badge with walking Usagi above a golden heatmap](docs/previews/usagi-grass.svg)

**7-Day Effort Reports** (`chiikawa` / `hachiware` / `momonga` / `usagi`) visualize the 7 completed days (`D-7 ~ D-1`, excluding today), effort score (`/100`), streak, and progress toward the next level.

![Example 7-day Chiikawa effort report badge](docs/previews/chiikawa-weekly.svg)

![Example 7-day Hachiware effort report badge](docs/previews/hachiware-weekly.svg)

![Example 7-day Momonga effort report badge](docs/previews/momonga-weekly.svg)

![Example 7-day Usagi effort report badge](docs/previews/usagi-weekly.svg)

## Publish your badges on GitHub Pages

1. Sync your usage to TokenPhage with your GitHub username. [TokenPhage CLI guide](https://github.com/TOKENPHAGE/tokenphage-cli)
2. Fork this repository into your GitHub account, enable **Actions**, and set **Settings → Pages → Source** to **GitHub Actions**.
3. Run **Actions → Publish TokenPhage badge → Run workflow** on `main` (refreshes every 6 hours and on every push to `main`).

```markdown
![TokenPhage usage card (Chiikawa)](https://OWNER.github.io/REPOSITORY/badges/USERNAME.svg)
![TokenPhage usage card (Hachiware)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware-claude.svg)
![TokenPhage usage card (Momonga)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga-claude.svg)
![TokenPhage usage card (Usagi)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-usagi-claude.svg)
![TokenPhage annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-grass-claude.svg)
![TokenPhage annual activity (Hachiware)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware-grass-claude.svg)
![TokenPhage annual activity (Momonga)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga-grass-claude.svg)
![TokenPhage annual activity (Usagi)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-usagi-grass-claude.svg)
![TokenPhage 7-day Chiikawa report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-chiikawa.svg)
![TokenPhage 7-day Hachiware report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware.svg)
![TokenPhage 7-day Momonga report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga.svg)
![TokenPhage 7-day Usagi report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-usagi.svg)
```

## Customize your fork

| Variable | When to use it |
| --- | --- |
| `TOKENPHAGE_USERNAME` | Set this if the TokenPhage username differs from the fork owner. |
| `TOKENPHAGE_PET_URL` | Defaults to `chiikawa-stages` (auto `D-7 ~ D-1` LV.1–LV.5). Set to `hachiware-stages`, `momonga-stages`, `usagi-stages`, `chiikawa-1`..`5`, `hachiware-1`..`5`, `momonga-1`..`5`, `usagi-1`..`5`, or any Codex Pets URL (`https://codex-pets.net/#/pets/usagi-spencer`). |
| `TOKENPHAGE_STAGE` | Optional `1`–`5` to pin a specific stage while keeping live stats (`TOKENPHAGE_CHIIKAWA_STAGE` is also supported). |

## Preview locally

```bash
python3 -m pip install -r requirements.txt
python3 build_pages.py YOUR_USERNAME
python3 -m http.server 8000 --directory _site
```

Run the interactive local server with `python3 server.py` (`http://localhost:8787`):
- `/badge/YOUR_USERNAME?theme=claude`
- `/badge/YOUR_USERNAME?theme=claude&pet=hachiware-stages`
- `/badge/YOUR_USERNAME?theme=claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=claude&pet=usagi-stages`
- `/badge/YOUR_USERNAME?theme=grass-claude`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=hachiware-stages`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=usagi-stages`
- `/badge/YOUR_USERNAME?theme=chiikawa`
- `/badge/YOUR_USERNAME?theme=hachiware`
- `/badge/YOUR_USERNAME?theme=hachiware&stage=5`
- `/badge/YOUR_USERNAME?theme=momonga`
- `/badge/YOUR_USERNAME?theme=usagi`
- `/badge/YOUR_USERNAME?theme=usagi&stage=4`
