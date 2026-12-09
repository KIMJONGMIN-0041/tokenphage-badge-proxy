# 라ッコ(Rakko) 1~5단계 디자인 · 걷기 애니메이션 SVG · 코드 적용 가이드

이 문서는 `https://codex-pets.net/#/pets/rakko` 원작 도트 펫과 《치이카와》 원작의 토벌 랭킹 1위 **라ッコ(ラッコ)** 설정을 충실하게 반영해 **라ッコ 1~5단계 디자인**을 제작하고, **걷기 모션이 포함된 경량 애니메이션 SVG**로 변환해 `tokenphage-badge-proxy`에 통합한 파이프라인과 사용 방법을 정리합니다.

---

## 1. 라ッコ 1~5단계 디자인 컨셉 (원작 고증 반영)

`codex-pets.net/#/pets/rakko` 및 치이카와 원작 설정의 핵심 조형과 소품을 그대로 살려 5단계 진화 디자인을 구성했습니다.

- **핵심 조형 고증**: 크림빛(`#FFF3D1`) 복슬복슬한 해달 바디 + 외곽선 안쪽 털 표현 + 양옆의 작은 짙은 갈색 귀 + 왼쪽 이마의 **십자(별) 모양 흉터** + `codex-pets.net/#/pets/rakko` 원작 특유의 **가로형 캡슐 반눈(상단 넓은 흰 하이라이트 + 중앙 짙은 갈색 가로선 + 하단 얇은 흰 선 + 미간 점 2개)** + 핑크 볼터치 사선(`///`) + `:3` 입과 턱선 + 짙은 갈색 단추가 달린 **하얀 망토** + 짙은 갈색 손발 + 등에 멘 하얀 천으로 감은 검자루
- **원작 소품·무기·초매지컬 의상 고증**:
  - **LV.2 (워밍업)**: 단것을 좋아하는 라ッコ의 시그니처 **휘핑크림이 듬뿍 올라간 달콤한 음료 컵**
  - **LV.4 (풀파워 몰입)**: 치이카와/하치와레의 사스마타가 아닌, 토벌 랭킹 1위 라ッコ 전용 **은빛 강철 장검(대검)** + **하얀 천을 감은 손잡이** + 상위 랭커의 증표인 **칼날 위 라ッコ 얼굴 마크 각인**
  - **LV.5 (초매지컬 1위 각성)**: 공식 **《초매지컬 치이카와(超まじかるちいかわ)》 턱시도 팬텀 라ッコ** 설정과 토벌 랭킹 1위 각성을 결합 — 금관 장식·장미가 꽂힌 검은 실크햇, 흰 반가면(마스크), 붉은 나비넥타이·루비 브로치·검은 턱시도, 진홍 안감·금테 로열 망토, 황금빛 오라 1위 각인 대검 & 장미, 이중 역회전 마법진·24줄기 황금 광선·흩날리는 장미 꽃잎!
- **컨셉 디자인 시트**: `docs/design/rakko-5stages-sheet.png`
- **최종 애니메이션 SVG 프리뷰**: `docs/previews/rakko-stages.svg`

| 단계 | 점수 구간 (0~100) | 라벨 | 시각화 의미 | 디자인 & 걷기 SVG 애니메이션 포인트 |
| --- | --- | --- | --- | --- |
| **LV.1** | `0 ~ 24` | `RESTING` (휴식 중) | 최근 1주간 휴식 / 충전 중 | 연보라 베개 위에서 잠든 라ッコ + 졸린 눈으로 베개 안고 아장아장 걷기 + 떠오르는 `z Z` |
| **LV.2** | `25 ~ 44` | `WARMING UP` (워밍업) | 가볍게 코딩 시동 거는 중 | 휘핑크림 달콤 음료 컵을 든 라ッコ + 음료 들고 경쾌하게 걷기 + 반짝임 |
| **LV.3** | `45 ~ 64` | `FOCUSED` (집중 코딩) | 꾸준히 집중해서 작업 중 | 동그란 안경 + 진지한 눈썹 + 노트북 타이핑 + 노트북 끼고 씩씩하게 걷기 + 라벤더 스파클 |
| **LV.4** | `65 ~ 81` | `OVERDRIVE` (풀파워 몰입) | 최근 1주간 엄청 열심히 몰입 중 | 얼굴 마크가 새겨진 은빛 강철 장검 + 보라/핑크 불꽃 + 검을 들고 돌진하는 걷기 + 회전 오라 링 |
| **LV.5** | `82 ~ 100` | `AWAKENED` (초매지컬 1위 각성) | 최상위 몰입 / 전설적인 주간 기록 | 초매지컬 턱시도 팬텀 라ッコ(실크햇·금관·장미·흰 반가면·진홍 안감 금테 로열 망토·1위 각인 대검) + 이중 역회전 마법진 & 24줄기 황금 광선 & 흩날리는 장미 꽃잎 |

---

## 2. 크로마키 스프라이트 → 5프레임 걷기 아틀라스 & SVG 빌드 파이프라인

1. **크로마키 그린(`#00FF00`) 배경 스프라이트 생성**
   - 각 단계별 정면 1:1 스프라이트 5종 + 우측 2프레임 걷기 스트립 5종을 생성합니다.
2. **자동 누끼(알파 매팅 + 그린 스필 언믹싱) 및 SVG 빌드 (`scripts/build_rakko_svgs.py`)**
   - `[0: 정면, 1: 우측 걷기 A, 2: 우측 걷기 B, 3: 좌측 걷기 A(반전), 4: 좌측 걷기 B(반전)]` 5프레임 레티나 아틀라스(`1200×240` WebP)로 정규화합니다.
   - 각 단계별 SMIL 순찰 걷기 모션과 글로우/오라/스파클 벡터 애니메이션을 결합해 독립 실행 가능한 SVG를 생성합니다.
   - 생성 결과물:
     - `assets/rakko/stage-1.svg` ~ `stage-5.svg`
     - `assets/rakko/atlas/stage-1.webp` ~ `stage-5.webp`
     - `assets/rakko/sprites/stage-1.webp` ~ `stage-5.webp`
     - `docs/previews/rakko-stages.svg`

### 새 이미지로 라ッコ SVG를 다시 빌드할 때

```bash
python3 scripts/build_rakko_svgs.py \
  --front lv1.png lv2.png lv3.png lv4.png lv5.png \
  --walk walk1.png walk2.png walk3.png walk4.png walk5.png
```

---

## 3. 배지 사용 방법

최근 7일(`D-7 ~ D-1`, 오늘 제외) TokenPhage 사용량 분석 알고리즘(`chiikawa.py`)을 그대로 공유하며 아래 테마와 파라미터로 라ッコ 배지를 바로 사용할 수 있습니다.

### A. GitHub Pages 정적 배지 (자동 생성)

`build_pages.py` 실행 또는 GitHub Actions 배포 시 아래 라ッコ 배지 3종이 함께 생성됩니다.

```markdown
<!-- 1) 라ッコ 사용량 카드 (D-7~D-1 LV.1~5 자동 진화 + 걷기 모션) -->
![TokenPhage Rakko usage card](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko-claude.svg)

<!-- 2) 라ッコ 연간 잔디 히트맵 (현재 단계 라ッコ 순찰) -->
![TokenPhage Rakko annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko-grass-claude.svg)

<!-- 3) 라ッコ 7일 노력 리포트 카드 (D-7 ~ D-1) -->
![TokenPhage 7-day Rakko effort](https://OWNER.github.io/REPOSITORY/badges/USERNAME-rakko.svg)
```

### B. 로컬 서버 & 파라미터 예시 (`python3 server.py`)

- `/badge/YOUR_USERNAME?theme=rakko-claude` (라ッコ 사용량 카드)
- `/badge/YOUR_USERNAME?theme=rakko-grass` (라ッコ 연간 잔디 히트맵)
- `/badge/YOUR_USERNAME?theme=rakko` (라ッコ 7일 노력 리포트)
- `/badge/YOUR_USERNAME?pet=rakko-stages&theme=claude` (`pet=rakko-1`..`rakko-5`로 단계 고정 가능)
- `/badge/YOUR_USERNAME?theme=rakko-claude&stage=4` (LV.4 은빛 장검 오버드라이브 미리보기)
- `/badge/YOUR_USERNAME?pet=https://codex-pets.net/#/pets/rakko&theme=claude` (원본 Codex Pets 도트 라ッコ 직접 사용)
