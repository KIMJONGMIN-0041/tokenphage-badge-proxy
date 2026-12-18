# TokenPhage Badge Proxy (Chiikawa · Hachiware · Momonga · Usagi · Rakko LV.1–5)

> **This fork:** the numbers come from two snapshots in [`tokenphage/`](tokenphage), not only from the TokenPhage API.
> A PC job (04:00 KST) updates `badge-usage.json` and a Docker server job (03:55 KST) updates `server-usage.json`. Each update triggers the badge workflow.
> [`local_usage.py`](local_usage.py) writes the combined totals, Top 5, 30-day bars, runtime and heatmap into the API badges before the character rendering below runs.
> Effort variants of one model are ranked together (`gemini-4-neon-high` and `-xhigh` count as `gemini-4-neon`).
> Without the two files the fork behaves like upstream.

Show your TokenPhage usage in your GitHub profile README with animated badges hosted on your own GitHub Pages site. This project fetches your badge SVGs from the official TokenPhage API, analyzes your **previous 7 completed days (`D-7 ~ D-1`, excluding today)**, and renders animated **Chiikawa LV.1–LV.5**, **Hachiware LV.1–LV.5** ([`codex-pets.net/#/pets/hachiware-svg`](https://codex-pets.net/#/pets/hachiware-svg)), **Momonga LV.1–LV.5** ([`codex-pets.net/#/pets/momonga`](https://codex-pets.net/#/pets/momonga)), **Usagi LV.1–LV.5** ([`codex-pets.net/#/pets/usagi-spencer`](https://codex-pets.net/#/pets/usagi-spencer)), and **Rakko LV.1–LV.5** ([`codex-pets.net/#/pets/rakko`](https://codex-pets.net/#/pets/rakko)) badges. [Original TokenPhage badges](https://github.com/TOKENPHAGE/tokenphage-api)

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

### Rakko (`rakko-stages` · with Walking Motion & Top-1 Hunter Broadsword)

![Rakko 5-stage weekly effort evolution from LV.1 Resting to LV.5 Awakened](docs/previews/rakko-stages.svg)

| Stage | Score | Title | Chiikawa | Hachiware | Momonga (Canon Lore) | Usagi | Rakko (Canon Lore) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **LV.1** | `0–19` | `RESTING` (휴식 중) | Sleeping on a lavender pillow & sleepy waddle | Sleeping on a sky-blue pillow with breathing & `z Z` | Lounging lazily atop its own fluffy blue tail (`꼬리 뒹굴기`) | Curled up on a cream pillow & sleepy pillow-hugging waddle | Sleeping on a lavender pillow & sleepy pillow-hugging waddle |
| **LV.2** | `20–34` | `WARMING UP` (워밍업) | Holding a warm mug & cheerful waddle | Holding a heart mug with rising steam & cozy sway | Signature cheek-cupping "Praise me!" charm pose (`귀여운 척 어필`) | Holding a terracotta mug & cheerful waddle | Holding his favorite whipped-cream sweet drink & cheerful waddle |
| **LV.3** | `35–49` | `FOCUSED` (집중 코딩) | Glasses on, laptop coding & brisk study walk | Round glasses, rhythmic laptop typing & cyan sparkles | Canon red Kani (crab) headband hugging a peach (`카니 머리띠·간식`) | Round glasses, laptop coding & brisk study walk | Round glasses, laptop coding & brisk study walk |
| **LV.4** | `50–64` | `OVERDRIVE` (풀파워 몰입) | Wielding the Sasumata with flames & charging run | Iconic **blue Sasumata** with electric sky-blue flames & aura ring | Dark Magical Demon-Wing Skull Wand & fang overdrive (`다크 매지컬 폭주`) | Canon **yellow-and-white explosive Subjugation Staff (討伐棒)** firing sparks & charging run | Canonical **engraved silver-steel broadsword** with flames & charging run |
| **LV.5** | `65–100` | `AWAKENED` (전설의 각성) | Golden crown, cosmic halo & joyful prance | Crowned 8-frame animated **puking Hachiware** (`hachiware-svg`) with sky-blue halo & golden rays | Flying-squirrel full-spread mid-air glide & imp wings (`하늘다람쥐 활강`) | Jeweled crown, crimson-gold hero cape, blazing aura, lightning & twin-explosive Subjugation Staff (`최강 각성 야하!`) | Authentic borderless fluffy **#1 Hunter Hero King** (jeweled golden crown, golden hero wings, sweeping white-and-crimson gold-trimmed royal cape, radiant engraved broadsword & double magic circles) |

See [docs/CHIIKAWA_STAGES_GUIDE.md](docs/CHIIKAWA_STAGES_GUIDE.md), [docs/HACHIWARE_STAGES_GUIDE.md](docs/HACHIWARE_STAGES_GUIDE.md), [docs/MOMONGA_STAGES_GUIDE.md](docs/MOMONGA_STAGES_GUIDE.md), [docs/USAGI_STAGES_GUIDE.md](docs/USAGI_STAGES_GUIDE.md), and [docs/RAKKO_STAGES_GUIDE.md](docs/RAKKO_STAGES_GUIDE.md) for the complete Korean design, SVG conversion pipeline, and code integration guides.

## Preview

**Usage cards** (`claude` / `claude&pet=hachiware-stages` / `claude&pet=momonga-stages` / `claude&pet=usagi-stages` / `rakko-claude`) show your dynamic 7-day stage in a clean left panel with a compact `LV.X` badge right above your username.

![Example usage card with walking 7-day Chiikawa stage](docs/previews/chiikawa-claude.svg)

![Example usage card with dynamic 7-day Hachiware stage](docs/previews/hachiware-claude.svg)

![Example usage card with dynamic 7-day Momonga stage](docs/previews/momonga-claude.svg)

![Example usage card with walking 7-day Usagi stage](docs/previews/usagi-claude.svg)

![Example usage card with walking 7-day Rakko stage](docs/previews/rakko-claude.svg)

**Grass Play-Space Backgrounds** (`scene=meadow` / `ramen` / `sakura`, or `camping` for classic tent) let you swap the animated Chiikawa-world backdrop behind your walking character on any `grass-claude` badge:

| Scene | Name | Description |
| --- | --- | --- |
| `meadow` *(default)* | **Starry Meadow** (`별빛 제초 초원`) | Twilight weeding meadow, Chiikawa's Muchauma house with chimney smoke, crescent moon & drifting fireflies |
| `ramen` | **Ramen Rou Alley** (`심야 라멘 로우`) | Midnight Ramen Rou (`郎`) storefront with red noren curtain, glowing chochin lanterns & rising ramen steam |
| `sakura` | **Moonlit Sakura Cave** (`달빛 벚꽃 동굴`) | Full moon, blooming night sakura trees, drifting petals & warm lantern-lit cave hideout |
| `camping` | **Classic Tent** | Original upstream pixel-art camping tent backdrop |

![Grass play-space backdrop: Starry Meadow with Chiikawa](docs/previews/grass-scene-meadow.svg)

![Grass play-space backdrop: Midnight Ramen Rou Alley with Usagi](docs/previews/grass-scene-ramen.svg)

![Grass play-space backdrop: Moonlit Sakura Cave with Hachiware](docs/previews/grass-scene-sakura.svg)

**Annual activity heatmaps** (`grass-claude` / `hachiware-grass` / `momonga-grass` / `usagi-grass` / `rakko-grass`) show your selected character (Chiikawa, Hachiware, Momonga, Usagi, or Rakko LV.1–5) patrolling along the ground baseline above your heatmap.

![Example annual activity badge with Chiikawa and Hachiware walking together](docs/previews/chiikawa-grass.svg)

![Example annual activity badge with Hachiware above a sky-blue heatmap](docs/previews/hachiware-grass.svg)

![Example annual activity badge with Momonga above a purple heatmap](docs/previews/momonga-grass.svg)

![Example annual activity badge with walking Usagi above a golden heatmap](docs/previews/usagi-grass.svg)

![Example annual activity badge with walking Rakko](docs/previews/rakko-grass.svg)

**7-Day Effort Reports** (`chiikawa` / `hachiware` / `momonga` / `usagi` / `rakko`) visualize the 7 completed days (`D-7 ~ D-1`, excluding today), effort score (`/100`), streak, and progress toward the next level.

![Example 7-day Chiikawa effort report badge](docs/previews/chiikawa-weekly.svg)

![Example 7-day Hachiware effort report badge](docs/previews/hachiware-weekly.svg)

![Example 7-day Momonga effort report badge](docs/previews/momonga-weekly.svg)

![Example 7-day Usagi effort report badge](docs/previews/usagi-weekly.svg)

![Example 7-day Rakko effort report badge](docs/previews/rakko-weekly.svg)

## Publish your badges on GitHub Pages

1. Sync your usage to TokenPhage with your GitHub username. [TokenPhage CLI guide](https://github.com/TOKENPHAGE/tokenphage-cli)
2. Fork this repository into your GitHub account, enable **Actions**, and set **Settings → Pages → Source** to **GitHub Actions**.
3. Run **Actions → Publish TokenPhage badge → Run workflow** on `main` (refreshes every 6 hours and on every push to `main`).

```markdown
![TokenPhage usage card (Chiikawa)](https://OWNER.github.io/REPOSITORY/badges/USERNAME.svg)
![TokenPhage usage card (Hachiware)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware-claude.svg)
![TokenPhage usage card (Momonga)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga-claude.svg)
![TokenPhage usage card (Usagi)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-usagi-claude.svg)
![TokenPhage usage card (Rakko)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko-claude.svg)
![TokenPhage annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-grass-claude.svg)
![TokenPhage annual activity (Hachiware)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware-grass-claude.svg)
![TokenPhage annual activity (Momonga)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga-grass-claude.svg)
![TokenPhage annual activity (Usagi)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-usagi-grass-claude.svg)
![TokenPhage annual activity (Rakko)](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko-grass-claude.svg)
![TokenPhage 7-day Chiikawa report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-chiikawa.svg)
![TokenPhage 7-day Hachiware report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware.svg)
![TokenPhage 7-day Momonga report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-momonga.svg)
![TokenPhage 7-day Usagi report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-usagi.svg)
![TokenPhage 7-day Rakko report](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko.svg)
```

## Customize your fork

| Variable | When to use it |
| --- | --- |
| `TOKENPHAGE_USERNAME` | Set this if the TokenPhage username differs from the fork owner. |
| `TOKENPHAGE_PET_URL` | Defaults to `chiikawa-stages` (auto `D-7 ~ D-1` LV.1–LV.5). Set to `hachiware-stages`, `momonga-stages`, `usagi-stages`, `rakko-stages`, or any Codex Pets URL (`https://codex-pets.net/#/pets/rakko`). GitHub Actions runs with `--auto-only`, so manual stage pinning (e.g. `chiikawa-5` / `hachiware-5`) is automatically stripped back to `auto`. |
| `TOKENPHAGE_GRASS_SCENE` | Grass play-space backdrop: `meadow` (default), `ramen`, `sakura`, or `camping`. |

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
- `/badge/YOUR_USERNAME?theme=rakko-claude` (or `?theme=claude&pet=rakko-stages`)
- `/badge/YOUR_USERNAME?theme=grass-claude`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=hachiware-stages`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=usagi-stages`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=usagi-stages&scene=ramen`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=hachiware-stages&scene=sakura`
- `/badge/YOUR_USERNAME?theme=rakko-grass` (or `?theme=grass-claude&pet=rakko-stages`)
- `/badge/YOUR_USERNAME?theme=chiikawa`
- `/badge/YOUR_USERNAME?theme=hachiware`
- `/badge/YOUR_USERNAME?theme=momonga`
- `/badge/YOUR_USERNAME?theme=usagi`
- `/badge/YOUR_USERNAME?theme=rakko`
- `/badge/YOUR_USERNAME?theme=rakko-claude&stage=4`
