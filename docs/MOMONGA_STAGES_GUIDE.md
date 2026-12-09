# Momonga 1~5단계 디자인 · SVG 제작 · 코드 적용 가이드

이 문서는 `https://codex-pets.net/#/pets/momonga` 원작 스프라이트 스타일을 바탕으로 **모몽가(Momonga) 1~5단계 진화 디자인**을 생성하고, **경량 애니메이션 SVG**로 변환한 뒤 `tokenphage-badge-proxy` 프로젝트에 기존 치이카와(Chiikawa)와 함께 멀티 캐릭터로 통합한 파이프라인과 사용 방법을 정리합니다.

---

## 1. 1~5단계 디자인 컨셉 (`codex-pets.net/#/pets/momonga` 원작 감성 반영)

`https://codex-pets.net/#/pets/momonga` 스프라이트의 핵심 조형 특징을 그대로 유지해 5단계 진화 디자인을 구성했습니다.

- **핵심 조형 유지**: 순백(`#FFFFFF`) 둥근 몸체 + 순흑(`#000000`) 잉크 외곽선 + 안쪽이 하늘색(`#CFE6F7`)인 긴 둥근 귀(검은 귓바퀴 주름 포함) + 양 볼의 복슬복슬한 털 3가닥 + 미간 하늘색 점(`#CFE6F7`) + 핑크 볼터치 위 **검은 사선 4줄(`////`)** + 검은 털 획이 들어간 거대한 복슬복슬 **파스텔 블루 꼬리**
- **컨셉 디자인 시트**: `docs/design/momonga-5stages-sheet.png`
- **최종 애니메이션 SVG 프리뷰**: `docs/previews/momonga-stages.svg`

| 단계 | 점수 구간 (0~100) | 라벨 | 원작/공식 고증 요소 | 디자인 & SVG 애니메이션 포인트 |
| --- | --- | --- | --- | --- |
| **LV.1** | `0 ~ 24` | `RESTING` (`꼬리 뒹굴기`) | 노동 거부 게으름 & 거대한 복슬 꼬리 | 별도 베개 없이 자기 거대한 파스텔 블루 꼬리에 파묻혀 뒹구는 모몽가 + 숨쉬기 부유 & `z Z` |
| **LV.2** | `25 ~ 44` | `WARMING UP` (`귀여운 척 어필`) | 시그니처 행동 「마음껏 귀여운 척 해주마! / 칭찬해!」 | 두 앞발을 볼 옆에 올린 꽃받침 애교 포즈 + 초롱초롱 눈빛 + 떠오르는 핑크 하트 & 하늘색 스파클 |
| **LV.3** | `45 ~ 64` | `FOCUSED` (`카니 머리띠·간식`) | 원작 핵심 소품 빨간 카니(게) 머리띠 & 간식 탐식 | 빨간 게 집게발 머리띠를 쓰고 복숭아를 꼭 쥔 능청스러운 모몽가 + 리듬 바운스 & 스파클 |
| **LV.4** | `65 ~ 81` | `OVERDRIVE` (`다크 매지컬 폭주`) | 공식 《다크 매지컬("나쁜 버전이다?")》 악마 날개 해골 마법봉 & 데카츠요 갭모에 | 사스마타 대신 악마 날개 달린 해골 마법봉 + 보라 리본 + 앙칼진 송곳니 + 보라·하늘 마법 불꽃 & 회전 마법진 |
| **LV.5** | `82 ~ 100` | `AWAKENED` (`하늘다람쥐 활강`) | 하늘다람쥐(モモンガ) 고유 능력 공중 활강("휭—!") | 사지 쫙 펴고 날개막(비막) 펼친 공중 활강 포즈 + 소악마 날개 + 황금 별눈 + 회전 하늘색 비행 링 & 광선 |

---

## 2. 이미지 → 경량 애니메이션 SVG 변환 파이프라인

1. **순수 크로마키 그린(`#00FF00`) 배경 1:1 스프라이트 생성**
   - 모몽가의 순백(`#FFFFFF`) 몸체와 파스텔 블루(`#CFE6F7`) 꼬리·귀·미간 점은 `G - max(R, B) <= 0`이므로 `#00FF00` 크로마키 배경과 색 간섭이 전혀 발생하지 않습니다.
2. **자동 누끼(알파 매팅 + 그린 스필 언믹싱) 및 SVG 빌드 (`scripts/build_momonga_svgs.py`)**
   - 경계면 1~3px 안티앨리어싱 픽셀의 녹색 빛을 역산 제거해 다크 그래프파이트(`#29292c`) 배경 위에서도 녹색 잔여물 0px로 깔끔하게 합성됩니다.
   - 320×320 레티나 해상도 투명 WebP(`12~19KB`)로 정규화하고, 각 단계별 SMIL 벡터 애니메이션(`momongaGlow1..5`, 회전 오라, 광선, 스파클, 부유 모션)을 결합해 독립 SVG를 생성합니다.
   - 생성 결과물:
     - `assets/momonga/stage-1.svg` ~ `assets/momonga/stage-5.svg` (각 `19~28KB`)
     - `assets/momonga/sprites/stage-1.webp` ~ `stage-5.webp`
     - `docs/previews/momonga-stages.svg` (5단계 한눈에 보기 카드)
     - `docs/design/momonga-5stages-sheet.png` (5단계 디자인 시트)

```bash
python3 scripts/build_momonga_svgs.py \
  path/to/lv1.png \
  path/to/lv2.png \
  path/to/lv3.png \
  path/to/lv4.png \
  path/to/lv5.png
```

---

## 3. 기존 프로젝트 통합 및 사용 방법

기존 치이카와(`chiikawa-stages`, `theme=chiikawa`) 기능과 100% 하위 호환을 유지하면서 모몽가(`momonga-stages`, `theme=momonga`)를 멀티 캐릭터로 통합했습니다.

### A. 정적 GitHub Pages 빌드 (`build_pages.py`)

기본 빌드만 실행해도 7일 모몽가 리포트 배지(`badges/{USERNAME}-momonga.svg`)가 함께 생성됩니다.
메인 사용량 카드(`claude`)와 연간 잔디(`grass-claude`)까지 모몽가로 전환하려면 `--pet momonga-stages` 또는 Repository Variable `TOKENPHAGE_PET_URL=momonga-stages`를 설정하세요.

```bash
# 메인 사용량 카드 + 연간 잔디까지 모몽가 7일 자동 진화로 빌드
python3 build_pages.py YOUR_USERNAME --pet momonga-stages

# 특정 단계(예: LV.5 각성 모몽가) 강제 미리보기
python3 build_pages.py YOUR_USERNAME --pet momonga-stages --stage 5
# 또는
python3 build_pages.py YOUR_USERNAME --pet momonga-5
```

### B. GitHub Actions Repository Variables

`Settings → Secrets and variables → Actions → Variables`:

- `TOKENPHAGE_PET_URL`: `momonga-stages` (자동 7일 진화) 또는 `momonga-1`~`momonga-5` (특정 단계 고정)
- `TOKENPHAGE_STAGE` (또는 `TOKENPHAGE_CHIIKAWA_STAGE`): `1`~`5` 강제 단계 고정 (실제 7일 점수는 유지)

### C. 로컬 인터랙티브 서버 (`server.py`)

```bash
python3 server.py
```

- `/badge/YOUR_USERNAME?theme=claude&pet=momonga-stages`
- `/badge/YOUR_USERNAME?theme=momonga`
- `/badge/YOUR_USERNAME?theme=momonga&stage=5`
- `/badge/YOUR_USERNAME?theme=grass-claude&pet=momonga-stages`
