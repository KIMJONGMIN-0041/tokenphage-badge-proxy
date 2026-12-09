# Nano Banana 치이카와 1~5단계 디자인 · SVG 제작 · 코드 적용 가이드

이 문서는 `codex-pets.net/#/pets/chiikawa-svg` 원작 스타일을 바탕으로 **Nano Banana**를 활용해 **치이카와 1~5단계 디자인**을 생성하고, 이를 **경량 애니메이션 SVG**로 변환한 뒤 `tokenphage-badge-proxy` 코드베이스에 **최근 7일 사용량 분석 기반 자동 진화 기능**으로 통합한 전체 파이프라인과 사용 방법을 정리합니다.

---

## 1. 1~5단계 디자인 컨셉 (`chiikawa-svg` 원작 감성 반영)

`https://codex-pets.net/#/pets/chiikawa-svg` 스프라이트의 핵심 조형 특징을 그대로 유지해 5단계 진화 디자인을 구성했습니다.

- **핵심 조형 유지**: 넓은 가로형 모찌 얼굴 + 작은 세로형 귀 + 얇고 짧은 팔다리 + 순백(`#FFFFFF`) 플랫 바디 + 순흑(`#000000`) 잉크 외곽선(귀/어깨 미세 여백) + 핑크 볼터치 위 **검은 사선 4줄(`////`)** + 나간노 원작 눈 하이라이트 + `:3` 입 아래 턱선(`-`)
- **컨셉 디자인 시트**: `docs/design/chiikawa-5stages-sheet.png`
- **최종 애니메이션 SVG 프리뷰**: `docs/previews/chiikawa-stages.svg`

| 단계 | 점수 구간 (0~100) | 라벨 | 시각화 의미 | 디자인 & SVG 애니메이션 포인트 |
| --- | --- | --- | --- | --- |
| **LV.1** | `0 ~ 24` | `RESTING` (휴식 중) | 최근 1주간 휴식 / 충전 중 | 연보라 베개 위에서 잠든 치이카와 + 숨쉬기 바운스 + 떠오르는 `z Z` |
| **LV.2** | `25 ~ 44` | `WARMING UP` (워밍업) | 가볍게 코딩 시동 거는 중 | 따뜻한 머그컵을 든 치이카와 + 잔잔한 바운스 + 반짝임 |
| **LV.3** | `45 ~ 64` | `FOCUSED` (집중 코딩) | 꾸준히 집중해서 작업 중 | 동그란 안경 + 진지한 눈썹 + 노트북 타이핑 + 라벤더 스파클 |
| **LV.4** | `65 ~ 81` | `OVERDRIVE` (풀파워 몰입) | 최근 1주간 엄청 열심히 몰입 중 | 사스마타(토벌봉) + 땀방울 + 보라/핑크 불꽃 + 회전 오라 링 & 불티 |
| **LV.5** | `82 ~ 100` | `AWAKENED` (전설의 각성) | 최상위 몰입 / 전설적인 주간 기록 | 보석 황금 왕관 + 퍼덕이는 천사 날개 + 퍼플·골드 로얄 망토 + 황금·사쿠라·라벤더 불꽃 오라 + 이중 회전 마법진 & 24줄기 광선 & 별빛 샤워 |

---

## 2. Nano Banana 이미지 → 경량 애니메이션 SVG 변환 파이프라인

1. **크로마키 그린(`#00FF00`) 배경으로 개별 1:1 스프라이트 생성**
   - 치이카와 몸체가 순백(`#FFFFFF`)이므로 흰 배경 대신 치이카와/소품에 전혀 쓰이지 않는 순수 크로마키 그린(`#00FF00`) 배경으로 생성합니다.
2. **자동 누끼(알파 매팅 + 그린 스필 언믹싱) 및 SVG 빌드 (`scripts/build_chiikawa_svgs.py`)**
   - 경계면 1~3px 안티앨리어싱 픽셀의 초록빛을 역산 제거(`F = (C - (1-a) * G) / a`)해 다크 그래프파이트(`#29292c`) 배경 위에서도 녹색 테두리가 전혀 남지 않도록 처리합니다.
   - 320×320 레티나 해상도 투명 WebP(`9~20KB`)로 정규화한 뒤, 각 단계별 SMIL 벡터 애니메이션(글로우, 회전 오라, 광선, 스파클, 부유 모션)을 결합해 독립 실행 가능한 SVG를 생성합니다.
   - 생성 결과물:
     - `assets/chiikawa/stage-1.svg` ~ `assets/chiikawa/stage-5.svg` (각 `15~29KB`)
     - `assets/chiikawa/sprites/stage-1.webp` ~ `stage-5.webp`
     - `docs/previews/chiikawa-stages.svg` (5단계 한눈에 보기 카드)

### 새로운 Nano Banana 이미지로 교체하고 싶을 때

> 참고: 오프라인 변환 스크립트(`scripts/build_chiikawa_svgs.py`)만 `numpy`, `scipy`, `Pillow`를 사용하며, 실제 배지 서버/GitHub Actions 런타임은 기존과 동일하게 `Pillow`만 필요합니다.

```bash
python3 scripts/build_chiikawa_svgs.py \
  --front lv1.png lv2.png lv3.png lv4.png lv5.png \
  --walk walk1.png walk2.png walk3.png walk4.png walk5.png
```

---

## 3. 최근 7일 사용량 분석 알고리즘 (`chiikawa.py`, 오늘 제외 `D-7 ~ D-1`)

진행 중인 오늘(`D-0`)은 집계에서 제외하고, 직전 완료된 7일(`levels[-8:-1]`, 즉 `D-7 ~ D-1`)의 활동 레벨(`0~5`)을 TokenPhage 공식 SVG 배지에서 추출합니다.

- **`claude` 배지 파싱 (`analyze_weekly_from_claude`)**: `최근 30일` 막대 그래프(`g[@transform="translate(30, 164)"]`)에서 오늘을 제외한 직전 7일(`bars[-8:-1]`) 색상 추출
- **`grass-claude` 배지 파싱 (`analyze_weekly_from_grass`)**: 연간 잔디 히트맵 셀(`9×9 rect`)에서 오늘을 제외한 직전 7일(`cells[-8:-1]`) 색상과 연속 스트릭(`N-day`) 추출
- **UI 배치**: 캐릭터 아래에는 아무 텍스트도 넣지 않고 깔끔하게 비워두며, `@username` 바로 위에 작고 깔끔한 `LV.X` 배지만 표시합니다.
- **걷는 모션 & 하치와레(`hachiware-svg`) 통합**:
  - 치이카와 1~5단계 모두 `[정면 포즈, 우측 걷기 A/B, 좌측 걷기 A/B]` 5프레임 아틀라스로 카드 내부 및 잔디 히트맵에서 실제로 걸어 다닙니다.
  - 연간 잔디 히트맵(`grass-claude`)에서는 **치이카와(LV.1~5)와 하치와레(`hachiware-svg`)가 함께 나란히 걸어 다니며**, 하치와레 전용 사용량 카드(`badges/{user}-hachiware.svg`, `?theme=hachiware`)도 함께 생성됩니다.

### 주간 노력 점수 (`0~100`) 계산식

$$\text{Score} = \text{round}\!\left(100 \times \left(0.70 \cdot \frac{\sum_{i=1}^{7} L_i}{35} + 0.20 \cdot \frac{\text{ActiveDays}}{7} + 0.10 \cdot \frac{\max_i L_i}{5}\right)\right)$$

- **일일 강도 합계 (70%)**: 일주일간 총 얼마나 많은 토큰을 썼는지 반영
- **활동 일수 꾸준함 (20%)**: 7일 중 며칠을 꾸준히 작업했는지 반영 (`ActiveDays / 7`)
- **최고 집중일 보너스 (10%)**: 최근 1주 내 최고 몰입일(`Peak Level`) 반영

---

## 4. 코드베이스 구조 및 기능 추가 내역

| 파일 | 역할 |
| --- | --- |
| `chiikawa.py` | 7일 사용량 분석기(`analyze_weekly_from_claude`, `analyze_weekly_from_grass`, `score_weekly_levels`), 단계 SVG 임베더(`add_chiikawa_panel`, `build_stage_svg_element`), 전용 7일 리포트 카드 렌더러(`render_chiikawa_weekly_card`) |
| `pets.py` | 기본 캐릭터를 `chiikawa-stages`로 설정하고 `resolve_pet()` 추가 (기존 `https://codex-pets.net/#/pets/...` URL과 100% 하위 호환) |
| `server.py` | `claude`, `grass-claude` 테마에 자동 7일 치이카와 단계 적용 + 신규 `chiikawa` 전용 주간 리포트 테마 추가 + `?stage=1..5` 강제 미리보기 지원 |
| `build_pages.py` | 정적 GitHub Pages 빌드 시 3종 배지(`{user}.svg`, `{user}-chiikawa.svg`, `{user}-grass-claude.svg`) 생성 및 `--stage` 옵션 지원 |
| `.github/workflows/badge.yml` | GitHub Actions 변수 `TOKENPHAGE_CHIIKAWA_STAGE` 연동 추가 |
| `scripts/build_chiikawa_svgs.py` | Nano Banana 스프라이트 → 투명 WebP + 애니메이션 SVG 5종 자동 빌드 스크립트 |
| `tests/test_chiikawa.py` | 점수 계산, `claude`/`grass-claude` 파서 일치성, 5단계 SVG 렌더링, 오버라이드 단위 테스트 |

---

## 5. 사용 및 배포 방법

### A. GitHub Actions로 자동 배포 (6시간마다 자동 갱신)

저장소에 push하면 `.github/workflows/badge.yml`이 자동으로 실행되어 GitHub Pages에 3개 배지를 배포합니다. 프로필 `README.md`에 아래 중 원하는 배지를 붙여넣으면 됩니다:

```markdown
<!-- 1) 메인 사용량 카드 (좌측에 최근 7일 치이카와 LV.1~5 자동 표시) -->
![TokenPhage usage card](https://OWNER.github.io/REPOSITORY/badges/USERNAME.svg)

<!-- 2) 치이카와 최근 7일 노력 리포트 전용 카드 -->
![TokenPhage 7-day Chiikawa effort](https://OWNER.github.io/REPOSITORY/badges/USERNAME-chiikawa.svg)

<!-- 3) 연간 잔디 히트맵 (현재 단계 치이카와 순찰) -->
![TokenPhage annual activity](https://OWNER.github.io/REPOSITORY/badges/USERNAME-grass-claude.svg)
```

### B. Repository Variables로 동작 커스터마이징

`Settings → Secrets and variables → Actions → Variables`:

- **자동 7일 진화 치이카와 (기본값)**: `TOKENPHAGE_PET_URL` 비워두거나 `chiikawa-stages` 입력
- **특정 단계 고정**: `TOKENPHAGE_CHIIKAWA_STAGE`에 `1`~`5` 입력 (또는 `TOKENPHAGE_PET_URL=chiikawa-5`)
- **기존 Codex Pets 캐릭터로 되돌리기**: `TOKENPHAGE_PET_URL=https://codex-pets.net/#/pets/chiikawa-svg`

### C. 로컬 테스트 & 단계별 미리보기

```bash
# 1) 테스트 실행
python3 -m unittest discover -s tests -v

# 2) 정적 배지 3종 빌드
python3 build_pages.py YOUR_USERNAME

# 3) 특정 단계(예: LV.5 각성) 미리보기 빌드
python3 build_pages.py YOUR_USERNAME --stage 5

# 4) 로컬 인터랙티브 서버 실행 (http://127.0.0.1:8787)
python3 server.py
```
