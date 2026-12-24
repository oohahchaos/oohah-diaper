# oohah-diaper

기저귀 장당 최저가·핫딜 추적기 (OOHAH CHAOS)의 소스와 매일 자동 갱신 작업입니다.
공개 사이트: https://oohah-diaper.pages.dev (A버전) · https://oohah-diaper-b.pages.dev (B버전 · 쿠팡 파트너스 제거판)

## 매일 자동으로 하는 일

GitHub Actions(`.github/workflows/daily-update.yml`)가 매일 06:00 KST(UTC 21:00)에 돌면서

1. **에누리 카탈로그**에서 등록 상품 251개의 현재 최저가를 다시 읽어 `data/skus.json`의 `price`·`per`를 갱신
2. **다나와** 25개 상품도 읽어보고, 차단·오류면 **이전 값 그대로 둠**(덮어쓰지 않음)
3. **지름알림**(핵심 4키워드: 기저귀·하기스·팸퍼스·나비잠, 1.2초 간격·403 즉시 중단)과 **베이비핫딜(bbhd.kr)** 검색에서 최근 30일 기저귀 핫딜 글을 읽어 새 것만 `data/deals.json`에 추가
4. `data/data.json`(오늘 날짜 `YYYY.MM.DD`, 기준 단가 마지막 확인일 `priceAsOf`, 최근 30일 창, 상품별 핫딜 매칭·기준가)을 다시 계산
5. `scripts/build_diaper_html.py`로 `site/index.html`(A버전)을 만들고, `scripts/build_diaper_html_b.py`로 그 A버전에서 쿠팡 파트너스 링크·고지·버튼을 걷어낸 `site-b/index.html`(B버전)을 만든 뒤
6. 바뀐 내용을 이 저장소에 커밋한 뒤 **Cloudflare Pages** 프로젝트 `oohah-diaper`(A)와 `oohah-diaper-b`(B)로 함께 배포

수동으로 돌리려면 Actions 탭 → `daily-update` → Run workflow(`workflow_dispatch`).

## 안전 규칙

- 가격을 새로 확인한 상품만 바꿉니다. 차단(403/429)·오류·옵션 불일치·±50% 넘는 급변은 보류하고 직전 값을 씁니다.
- 가격을 실제로 확인한 날을 상품마다 `checkedOn`으로 남기고, `data.json`의 `priceAsOf`와 화면의 "기준 단가 마지막 확인일"로 오래된 기준가를 숨기지 않습니다.
- 에누리에서 한 개도 확인하지 못해도(전면 차단 등) 경고 annotation만 남기고 계속 진행합니다. 직전 가격·확인일을 유지하고 핫딜 갱신·빌드는 그대로 돌립니다.
  전면 차단(401·403·429)이면 첫 8건에서 바로 멈추고 남은 상품은 더 요청하지 않으며, Actions annotation에 `enuri blocked`로 사유를 남깁니다.
- 베이비핫딜·지름알림이 실패하거나 0건이어도 전체 실행을 죽이지 않고 경고만 남깁니다(fail-open).
- 확인되지 않은 날짜·가격·딜은 만들지 않습니다. 자동 등록 핫딜은 제목에서 브랜드·라인·형태·단계·매수가 분명한 글만 쓰고,
  매수가 모호한 글(`160매 4팩` 등)은 장당가를 계산하지 않습니다. 베이비핫딜 글은 제목으로 브랜드·라인을 확정한 뒤 상세 본문의 `N단계 기준 장당 XXX원` 같은 명확한 표기만 씁니다.
- 저장소에는 부캐 `oohahchaos` 관련 정보만 있습니다.

## 폴더

```
.github/workflows/daily-update.yml  매일 06:00 KST + 수동 실행
scripts/update_diaper.py            가격·핫딜 수집 → data.json → HTML 빌드
scripts/build_diaper_html.py        data/data.json → site/index.html (A버전)
scripts/build_diaper_html_b.py      site/index.html → site-b/index.html (B버전, 쿠팡 파트너스 제거판)
data/skus.json                      등록 상품 278개 + 마지막 확인 최저가
data/deals.json                     핫딜 기록(최근 90일 보관)
data/data.json                      사이트가 쓰는 최종 데이터(생성물)
site/index.html, site/ads.txt       A버전 배포 파일 (oohah-diaper.pages.dev)
site-b/index.html, site-b/ads.txt   B버전 배포 파일 (oohah-diaper-b.pages.dev) — 쿠팡 파트너스 고지·링크·버튼 없음, 에누리·다나와 최저가 비교 버튼만
```

## 필요한 Secrets

| 이름 | 용도 |
| --- | --- |
| `CLOUDFLARE_API_TOKEN` | Cloudflare Pages:Edit 권한 토큰 |
| `CLOUDFLARE_ACCOUNT_ID` | Cloudflare 계정 ID |

`GITHUB_TOKEN`은 워크플로의 `permissions: contents: write`로 커밋·푸시에만 씁니다.
