# oohah-diaper

기저귀 장당 최저가·핫딜 추적기 (OOHAH CHAOS)의 소스와 매일 자동 갱신 작업입니다.
공개 사이트: https://oohah-diaper.pages.dev

## 매일 자동으로 하는 일

GitHub Actions(`.github/workflows/daily-update.yml`)가 매일 06:00 KST(UTC 21:00)에 돌면서

1. **에누리 카탈로그**에서 등록 상품 251개의 현재 최저가를 다시 읽어 `data/skus.json`의 `price`·`per`를 갱신
2. **다나와** 25개 상품도 읽어보고, 차단·오류면 **이전 값 그대로 둠**(덮어쓰지 않음)
3. **지름알림 검색**에서 최근 30일 기저귀 핫딜 글을 읽어 새 것만 `data/deals.json`에 추가
4. `data/data.json`(오늘 날짜 `YYYY.MM.DD`, 최근 30일 창, 상품별 핫딜 매칭·기준가)을 다시 계산
5. `scripts/build_diaper_html.py`로 `site/index.html`을 만들고
6. 바뀐 내용을 이 저장소에 커밋한 뒤 **Cloudflare Pages** 프로젝트 `oohah-diaper`로 배포

수동으로 돌리려면 Actions 탭 → `daily-update` → Run workflow(`workflow_dispatch`).

## 안전 규칙

- 가격을 새로 확인한 상품만 바꿉니다. 차단(403/429)·오류·옵션 불일치·±50% 넘는 급변은 보류하고 직전 값을 씁니다.
- 에누리에서 한 개도 확인하지 못하면(전면 차단 등) 아무 파일도 바꾸지 않고 실패로 끝납니다.
  전면 차단(401·403·429)이면 첫 8건에서 바로 멈추고 남은 상품은 더 요청하지 않으며, Actions annotation에 `enuri blocked`로 사유를 남깁니다.
- 확인되지 않은 날짜·가격·딜은 만들지 않습니다. 자동 등록 핫딜은 제목에서 브랜드·라인·형태·단계·매수가 분명한 글만 쓰고,
  매수가 모호한 글(`160매 4팩` 등)은 장당가를 계산하지 않습니다.
- 저장소에는 부캐 `oohahchaos` 관련 정보만 있습니다.

## 폴더

```
.github/workflows/daily-update.yml  매일 06:00 KST + 수동 실행
scripts/update_diaper.py            가격·핫딜 수집 → data.json → HTML 빌드
scripts/build_diaper_html.py        data/data.json → site/index.html
data/skus.json                      등록 상품 278개 + 마지막 확인 최저가
data/deals.json                     핫딜 기록(최근 90일 보관)
data/data.json                      사이트가 쓰는 최종 데이터(생성물)
site/index.html, site/ads.txt       Cloudflare Pages에 배포되는 파일
```

## 필요한 Secrets

| 이름 | 용도 |
| --- | --- |
| `CLOUDFLARE_API_TOKEN` | Cloudflare Pages:Edit 권한 토큰 |
| `CLOUDFLARE_ACCOUNT_ID` | Cloudflare 계정 ID |

`GITHUB_TOKEN`은 워크플로의 `permissions: contents: write`로 커밋·푸시에만 씁니다.
