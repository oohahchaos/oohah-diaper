#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기저귀 장당 최저가·핫딜 추적기 — B버전(쿠팡 파트너스 제거판) 빌드

site/index.html (A버전, scripts/build_diaper_html.py 가 방금 만든 파일)을 읽어
쿠팡 파트너스 링크·고지·버튼을 걷어낸 site-b/index.html 을 만든다.
B버전 공개 주소: https://oohah-diaper-b.pages.dev (Cloudflare Pages 프로젝트 oohah-diaper-b)

A버전과 다른 점 (2026-12-20 파일럿 배포본과 동일한 차이):
  1. CSS: .cta-coupang* / .cta-enuri / .disclosure* 스타일 제거
  2. 본문 상단 '쿠팡 파트너스 고지' 문단(#coupangNotice) 제거
  3. 푸터 쿠팡 파트너스 고지 → 비제휴 '안내' 한 줄로 교체
  4. 도메인 표기: oohah-diaper-b.pages.dev · SITE · localStorage 키(oohah_diaper_b_v1)
  5. JS: COUPANG 맵·coupangUrl() 제거 → ctaLabel(sku) 로 에누리/다나와 최저가 비교 버튼 라벨
  6. 카드 CTA: 쿠팡 버튼 없이 최저가 비교 버튼 하나만 (.cta-solo)
그 외 데이터·필터(기본 '전체')·판독기·타임라인은 A버전과 완전히 동일하다.
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "site")
DST_DIR = os.path.join(ROOT, "site-b")
SRC_HTML = os.path.join(SRC_DIR, "index.html")
DST_HTML = os.path.join(DST_DIR, "index.html")


def main():
    src_html = open(SRC_HTML, encoding="utf-8").read()
    html = src_html

    def rep(old, new, count=1):
        nonlocal html
        n = html.count(old)
        if n != count:
            raise SystemExit("replace count mismatch (%d != %d): %r" % (n, count, old[:90]))
        html = html.replace(old, new)

    # 1) CSS: 쿠팡 CTA / 보조 enuri / disclosure 스타일 제거
    for line_start in (".cta-coupang{", ".cta-coupang:active{", ".cta-coupang .arr{",
                       ".cta-enuri{", ".disclosure{", ".disclosure b{"):
        m = re.search(r"^" + re.escape(line_start) + r".*\n", html, re.M)
        if not m:
            raise SystemExit("css line not found: " + line_start)
        html = html[:m.start()] + html[m.end():]

    # 2) 상단 쿠팡 파트너스 고지 문단 제거
    rep('  <p class="disclosure" id="coupangNotice"><b>쿠팡 파트너스 고지</b> · 이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>\n', '')

    # 3) 푸터 쿠팡 파트너스 고지 블록 → 비제휴 안내만 남김
    old_foot = ('    <b>쿠팡 파트너스 고지</b> · 이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. '
                '카드의 최저가는 에누리 가격비교·다나와 조회값이고, <b>쿠팡에서 이 브랜드 보기</b> 버튼은 브랜드별 대표 상품·브랜드 페이지(쿠팡 파트너스)로 연결돼요. '
                '카드에 적힌 단계·매수와 정확히 같은 상품이 아닐 수 있어요. 실제 판매가·재고·구성은 판매처에서 확인하세요.<br><br>')
    new_foot = ('    <b>안내</b> · 카드의 최저가는 에누리 가격비교·다나와 조회값이고, 카드에 적힌 단계·매수와 정확히 같은 상품이 아닐 수 있어요. '
                '실제 판매가·재고·구성은 판매처에서 확인하세요.<br><br>')
    rep(old_foot, new_foot)

    # 4) 도메인 표기 교체 (푸터·SITE·localStorage 키)
    rep('    oohah-diaper.pages.dev\n', '    oohah-diaper-b.pages.dev\n')
    rep('  var SITE = "https://oohah-diaper.pages.dev";', '  var SITE = "https://oohah-diaper-b.pages.dev";')
    rep('  var STORE = "oohah_diaper_v1";', '  var STORE = "oohah_diaper_b_v1";')

    # 5) COUPANG 맵·coupangUrl 함수 제거, 최저가 비교 라벨 함수 추가
    m = re.search(r'  // ── 수익화 링크 ─+\n.*?\n  function coupangUrl\(brand\)\{\n.*?\n  \}\n', html, re.S)
    if not m:
        raise SystemExit("COUPANG block not found")
    new_block = ('  // ── 최저가 비교 링크 ──────────────────────────────────────────────\n'
                 '  // 카드 하단 CTA: 에누리·다나와 등 비쿠팡 최저가 비교 원문만 연결.\n'
                 '  function shopUrl(sku){ return sku.link; }\n'
                 '  function ctaLabel(sku){\n'
                 '    var src = sku.source || "enuri";\n'
                 '    if (src === "enuri") return "에누리 최저가 비교";\n'
                 '    if (src === "danawa") return "다나와 최저가 비교";\n'
                 '    return "최저가 확인";\n'
                 '  }\n')
    html = html[:m.start()] + new_block + html[m.end():]

    # 6) cardHtml: cp 변수 제거, CTA는 단일 최저가 비교 버튼만
    rep('    var cp = coupangUrl(sku.brand);\n', '')
    old_cta = (
        "        '<div class=\"cta-row\">' +\n"
        "          (cp\n"
        "            ? '<a class=\"cta-coupang\" data-shop=\"coupang\" data-cbrand=\"' + esc(sku.brand) + '\" href=\"' + esc(cp) + '\" target=\"_blank\" rel=\"noopener noreferrer\"><span>쿠팡에서 이 브랜드 보기</span><span class=\"arr\">→</span></a>' +\n"
        "              '<a class=\"cta-enuri\" data-shop=\"' + esc(sku.source || \"enuri\") + '\" href=\"' + esc(shopUrl(sku)) + '\" target=\"_blank\" rel=\"noopener nofollow sponsored\">최저가 비교 →</a>'\n"
        "            : '<a class=\"cta-solo\" data-shop=\"' + esc(sku.source || \"enuri\") + '\" href=\"' + esc(shopUrl(sku)) + '\" target=\"_blank\" rel=\"noopener nofollow sponsored\"><span>최저가 비교</span><span class=\"arr\">→</span></a>') +\n"
        "        '</div></div>' +\n")
    new_cta = (
        "        '<div class=\"cta-row\">' +\n"
        "          '<a class=\"cta-solo\" data-shop=\"' + esc(sku.source || \"enuri\") + '\" href=\"' + esc(shopUrl(sku)) + '\" target=\"_blank\" rel=\"noopener nofollow sponsored\"><span>' + ctaLabel(sku) + '</span><span class=\"arr\">→</span></a>' +\n"
        "        '</div></div>' +\n")
    rep(old_cta, new_cta)

    # 7) 남은 쿠팡 흔적 검증 (핫딜 출처 설명의 한글 '쿠팡' 단어는 남는다)
    left = re.findall(r'coupang|COUPANG|파트너스', html)
    if left:
        raise SystemExit("leftover coupang/partner tokens: %r" % (left,))

    # 8) DATA 동일성 검증
    def get_data(s):
        return re.search(r'var DATA = (\{.*?\});\n', s, re.S).group(1)
    if get_data(src_html) != get_data(html):
        raise SystemExit("DATA block changed!")

    # 9) B버전 기본 상태 검증 (기본 브랜드 필터 전체 유지)
    if 'var state = { brand:"전체", form:"전체", stage:"전체", sort:"per" };' not in html:
        raise SystemExit("default brand filter is not 전체!")

    os.makedirs(DST_DIR, exist_ok=True)
    with open(DST_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    shutil.copyfile(os.path.join(SRC_DIR, "ads.txt"), os.path.join(DST_DIR, "ads.txt"))
    print("wrote", DST_HTML, len(src_html), "->", len(html))
    return 0


if __name__ == "__main__":
    sys.exit(main())
