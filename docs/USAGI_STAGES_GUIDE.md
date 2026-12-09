# 우사기(Usagi) 1~5단계 디자인 · SVG 제작 · 코드 적용 가이드

이 문서는 `codex-pets.net/#/pets/usagi-spencer` 원작 스타일과 기존 치이카와 5단계 진화 디자인을 참고하여 **우사기(Usagi) 1~5단계 디자인**을 멀티에이전트로 병렬 생성하고, 이를 **경량 애니메이션 SVG**로 변환한 뒤 `tokenphage-badge-proxy` 코드베이스에 **최근 7일 사용량 분석 기반 자동 진화 캐릭터**로 통합한 전체 파이프라인과 사용 방법을 정리합니다.

---

## 1. 1~5단계 디자인 컨셉 (`usagi-spencer` 원작 감성 반영)

`https://codex-pets.net/#/pets/usagi-spencer` 스프라이트의 핵심 조형 특징을 그대로 유지해 5단계 진화 디자인을 구성했습니다.

- **핵심 조형 유지**: 따뜻한 버터 크림-옐로우(`#FFF4C4`) 모찌 바디 + 길쭉한 세로 토끼 귀와 파스텔 핑크(`#FFB5C2`) 귀 안쪽 + 굵은 나간노 잉크 외곽선(`#221D24`) + 개성 있는 둥근 아치형 눈썹 + 핑크 볼터치 위 **검은 사선 4줄(`////`)** + 원작 `ω` 입 + 작은 솜뭉치 꼬리
- **컨셉 디자인 시트**: `docs/design/usagi-5stages-sheet.png`
- **최종 애니메이션 SVG 프리뷰**: `docs/previews/usagi-stages.svg`

| 단계 | 점수 구간 (0~100) | 라벨 | 시각화 의미 | 디자인 & SVG 애니메이션 포인트 |
| --- | --- | --- | --- | --- |
| **LV.1** | `0 ~ 19` | `RESTING` (휴식 중) | 최근 1주간 휴식 / 충전 중 | 크림 옐로우 베개 낮잠 + 졸린 눈으로 베개 안고 걷기 + 골드 `z Z` |
| **LV.2** | `20 ~ 34` | `WARMING UP` (워밍업) | 가볍게 코딩 시동 거는 중 | 따뜻한 머그컵 들기 + 머그컵 들고 아장아장 걷기 + 반짝임 |
| **LV.3** | `35 ~ 49` | `FOCUSED` (집중 코딩) | 꾸준히 집중해서 작업 중 | 동그란 안경 + 노트북 타이핑 + 안경 쓰고 씩씩하게 걷기 + 허니 골드 스파클 |
| **LV.4** | `50 ~ 64` | `OVERDRIVE` (풀파워 몰입) | 최근 1주간 엄청 열심히 몰입 중 | 우사기 원작 양끝 폭발 황금·화이트 토벌봉(討伐棒) + 불꽃 추진 돌진 걷기 + 회전 링 & 불티 |
| **LV.5** | `65 ~ 100` | `AWAKENED` (전설의 각성) | 최상위 몰입 / 전설적인 주간 기록 | 보석 왕관 + 펄럭이는 레드·골드 히어로 망토 + 불꽃 오라·번개 + 양끝 대폭발 토벌봉(`최강 각성 야하!`) + 이중 회전 링 & 16광선 |

---

## 2. 이미지 → 경량 애니메이션 SVG 변환 파이프라인

1. **크로마키 그린(`#00FF00`) 배경으로 정면 5종 + 걷기 스트립 5종 병렬 생성**
   - 멀티에이전트 아티스트 서브에이전트가 `LV.1`~`LV.5` 각 단계의 정면 포즈 및 2프레임 우측 걷기 스트립을 병렬로 생성합니다.
   - 우사기의 크림 옐로우/골드/핑크 컬러는 모두 `R >= G`이므로 순수 크로마키 그린(`#00FF00`) 배경과 완벽하게 분리됩니다.
2. **자동 누끼(알파 매팅 + 그린 스필 언믹싱) 및 5프레임 걷기 아틀라스 SVG 빌드 (`scripts/build_usagi_svgs.py`)**
   - 테두리 연결 배경 + 닫힌 순수 크로마키 영역(귀 사이, 손잡이 안쪽 등)을 깔끔하게 제거하고 1~3px 안티앨리어싱 픽셀의 초록빛을 역산 제거합니다.
   - `1200×240` 5프레임 걷기 아틀라스(`[정면, 우A, 우B, 좌A, 좌B]`)와 `240×240` 정면 스프라이트로 정규화한 뒤, 각 단계별 좌우 순찰 + SMIL 벡터 애니메이션을 결합해 독립 실행 가능한 SVG를 생성합니다.
   - 생성 결과물:
     - `assets/usagi/stage-1.svg` ~ `assets/usagi/stage-5.svg` (좌우 순찰 걷기 + 정면 포즈 애니메이션)
     - `assets/usagi/atlas/stage-1.webp` ~ `stage-5.webp` (5프레임 `1200×240` 걷기 아틀라스)
     - `assets/usagi/sprites/stage-1.webp` ~ `stage-5.webp` (`240×240` 정면 스프라이트)
     - `docs/previews/usagi-stages.svg` (5단계 걷기 한눈에 보기 카드)
     - `docs/design/usagi-5stages-sheet.png` (5단계 컨셉 시트)

```bash
python3 scripts/build_usagi_svgs.py \
  --front lv1.jpg lv2.jpg lv3.jpg lv4.jpg lv5.jpg \
  --walk  lv1-walk.jpg lv2-walk.jpg lv3-walk.jpg lv4-walk.jpg lv5-walk.jpg
```

---

## 3. 코드베이스 연동 및 사용 방법

### A. 지원 캐릭터 모드 및 테마

- **자동 7일 진화 우사기**: `pet=usagi-stages` (또는 `usagi`, `usagi-weekly`)
- **특정 단계 고정 우사기**: `pet=usagi-1` ~ `pet=usagi-5` (또는 `usagi-stage-1`..`5`, `?stage=1..5`)
- **전용 7일 리포트 테마**: `theme=usagi`
- **원본 Codex Pets 스프라이트**: `pet=https://codex-pets.net/#/pets/usagi-spencer`

### B. 로컬 테스트 & 빌드

```bash
# 1) 전체 단위 테스트 실행 (Chiikawa + Usagi)
python3 -m unittest discover -s tests -v

# 2) 우사기 캐릭터로 정적 배지 빌드
python3 build_pages.py YOUR_USERNAME --pet usagi-stages

# 3) 특정 단계(예: LV.4 풀파워 몰입) 미리보기 빌드
python3 build_pages.py YOUR_USERNAME --pet usagi-stages --stage 4

# 4) 로컬 서버 실행 (http://127.0.0.1:8787)
python3 server.py
# Direct endpoints:
#   /badge/YOUR_USERNAME?pet=usagi-stages&theme=claude
#   /badge/YOUR_USERNAME?pet=usagi-stages&theme=usagi
#   /badge/YOUR_USERNAME?pet=usagi-stages&theme=grass-claude
```
