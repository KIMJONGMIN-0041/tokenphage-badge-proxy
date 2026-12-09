# Nano Banana 하치와레(Hachiware) 1~5단계 디자인 · 움직이는 SVG 제작 · 코드 적용 가이드

이 문서는 `codex-pets.net/#/pets/hachiware-svg` 원작 스타일을 바탕으로 **Nano Banana**를 활용해 **하치와레 1~5단계(LV.1–LV.5) 디자인**을 생성하고, 이를 **움직이는 모션 애니메이션 SVG**로 변환한 뒤 `tokenphage-badge-proxy` 코드베이스에 **최근 7일 사용량 분석 기반 하치와레 버전**으로 통합한 전체 파이프라인과 사용 방법을 정리합니다.

---

## 1. 1~5단계 디자인 컨셉 (`hachiware-svg` 원작 감성 반영)

`https://codex-pets.net/#/pets/hachiware-svg` 스프라이트의 핵심 조형과 색상을 그대로 유지해 5단계 진화 디자인을 구성했습니다.

- **핵심 조형 유지**: 둥근 순백(`#FFFFFF`) 모찌 고양이 바디 + 뾰족하고 둥근 고양이 귀 + 이마 중앙이 '하(ハ)' 모양으로 갈라진 시그니처 더스티 스카이블루(`#75A2B7`) 앞머리 + 같은 색상의 작은 고양이 꼬리 + 순흑(`#000000`) 잉크 외곽선 + 점 눈썹과 반달 하이라이트 눈 + 핑크 볼터치(`#FDBEC7`) 위 **검은 사선 3줄(`///`)** + 고양이 `:3` 입 + 하치와레 전용 **파란 사스마타(토벌봉)**
- **컨셉 디자인 시트**: `docs/design/hachiware-5stages-sheet.png`
- **최종 움직이는 SVG 프리뷰**: `docs/previews/hachiware-stages.svg`

| 단계 | 점수 구간 (0~100) | 라벨 | 시각화 의미 | 디자인 & SVG 움직이는 모션 포인트 |
| --- | --- | --- | --- | --- |
| **LV.1** | `0 ~ 19` | `RESTING` (휴식 중) | 최근 1주간 휴식 / 충전 중 | 연하늘색 베개 위에서 잠든 하치와레 + 잔잔한 숨쉬기 바운스 & 미세 흔들림 + 떠오르는 `z Z` |
| **LV.2** | `20 ~ 34` | `WARMING UP` (워밍업) | 가볍게 코딩 시동 거는 중 | 파란 하트 머그컵을 든 하치와레 + 포근한 리듬 바운스 & 좌우 흔들림 + 올라오는 김(스팀) & 반짝임 |
| **LV.3** | `35 ~ 49` | `FOCUSED` (집중 코딩) | 꾸준히 집중해서 작업 중 | 동그란 안경 + 진지한 눈썹 + 노트북 타이핑 리듬 바운스 + 시안 글로우 & 코드 스파클 |
| **LV.4** | `50 ~ 64` | `OVERDRIVE` (풀파워 몰입) | 최근 1주간 엄청 열심히 몰입 중 | 원작 **파란 사스마타(토벌봉)** + 땀방울 + 푸른 불꽃 + 파워 진동/기울기 모션 + 회전 오라 링 & 불티 |
| **LV.5** | `65 ~ 100` | `AWAKENED` (전설의 각성) | 최상위 몰입 / 토할 정도로 전설적인 주간 기록 | 보석 박힌 황금 왕관 + 퍼덕이는 천사 날개 + 사파이어·골드 로얄 망토 + 황금·스카이블루 오라 불꽃 + `hachiware-svg` 원작 8프레임 **토하는 하치와레** (무지개·황금 별빛 폭포 & 빛나는 물웅덩이) + 이중 회전 마법진 & 24줄기 광선 |

---

## 2. 이미지 → 움직이는 모션 SVG 변환 파이프라인

1. **크로마키 그린(`#00FF00`) 배경으로 1:1 개별 스프라이트 생성**
   - 하치와레의 더스티 스카이블루(`#75A2B7`)와 파란 불꽃은 파란 채널(`B`)이 초록 채널(`G`)보다 커서(`green_excess = G - max(R, B) < 0`) 크로마키 그린과 전혀 간섭하지 않습니다.
2. **자동 누끼(경계 알파 매팅 + 그린 스필 언믹싱) 및 모션 SVG 빌드 (`scripts/build_hachiware_svgs.py`)**
   - 경계면 1~3px 안티앨리어싱 픽셀의 초록빛을 역산 제거해 다크 그래프파이트(`#29292c`) 배경 위에서도 녹색 잔상이 전혀 남지 않도록 처리합니다.
   - 320×320 레티나 해상도 투명 WebP(`9~24KB`)로 정규화한 뒤, 각 단계별 SMIL 벡터 모션(`translate` + `rotate` 이중 모션, 글로우 펄스, 스팀, 회전 오라 링, 광선, 별빛)을 결합해 독립 실행 가능한 SVG를 생성합니다.
   - 생성 결과물:
     - `assets/hachiware/stage-1.svg` ~ `assets/hachiware/stage-5.svg` (LV.1–4 각 `17~35KB`, LV.5 8프레임 토하기 애니메이션 `53KB`)
     - `assets/hachiware/sprites/stage-1.webp` ~ `stage-5.webp`
     - `docs/previews/hachiware-stages.svg` (5단계 한눈에 보기 애니메이션 카드)

### 새로운 하치와레 이미지로 다시 빌드할 때

```bash
python3 scripts/build_hachiware_svgs.py \
  --stage5-codex-sheet path/to/hachiware-spritesheet.webp \
  path/to/lv1.png \
  path/to/lv2.png \
  path/to/lv3.png \
  path/to/lv4.png \
  path/to/lv5.png
```

---

## 3. 사용 및 배포 방법

### A. GitHub Pages 정적 배지 (자동 생성)

`build_pages.py` 실행 및 GitHub Actions 배포 시 기존 치이카와 배지 3종과 함께 **하치와레 버전 3종**도 자동으로 생성됩니다:

```markdown
<!-- 1) 하치와레 메인 사용량 카드 (좌측에 최근 7일 하치와레 LV.1~5 자동 표시) -->
![TokenPhage Hachiware usage card](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware-claude.svg)

<!-- 2) 하치와레 최근 7일 노력 리포트 전용 카드 -->
![TokenPhage 7-day Hachiware effort](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware.svg)

<!-- 3) 하치와레 연간 잔디 히트맵 (스카이블루 히트맵 + 현재 단계 하치와레 순찰) -->
![TokenPhage annual activity with Hachiware](https://OWNER.github.io/REPOSITORY/badges/USERNAME-hachiware-grass-claude.svg)
```

### B. 기본 캐릭터를 하치와레로 전환하기

`Settings → Secrets and variables → Actions → Variables`에서:

- **자동 7일 진화 하치와레**: `TOKENPHAGE_PET_URL=hachiware-stages` (GitHub Actions는 `--auto-only`로 실행되어 수동 단계 고정 불가, 항상 실제 `D-7 ~ D-1` 자동 반영)
- **원본 Codex Pets 스프라이트 시트 사용**: `TOKENPHAGE_PET_URL=https://codex-pets.net/#/pets/hachiware-svg`

### C. 로컬 테스트 & 서버 엔드포인트

```bash
# 1) 전체 테스트 실행
python3 -m unittest discover -s tests -v

# 2) 하치와레 버전으로 정적 사이트 빌드
python3 build_pages.py YOUR_USERNAME --pet hachiware-stages

# 3) 로컬 서버에서 하치와레 엔드포인트 미리보기 (http://127.0.0.1:8787)
python3 server.py
```

직접 URL 예시:
- `/badge/YOUR_USERNAME?theme=claude&pet=hachiware-stages`
- `/badge/YOUR_USERNAME?theme=hachiware`
- `/badge/YOUR_USERNAME?theme=hachiware&stage=5`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=hachiware-stages`
