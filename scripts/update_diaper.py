#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기저귀 장당 최저가·핫딜 추적기 — 매일 자동 갱신 (GitHub Actions, 06:00 KST)

읽기/쓰기
  data/skus.json   등록 상품 278개 + 마지막으로 확인된 최저가
  data/deals.json  누적 핫딜 기록
  data/data.json   사이트가 읽는 최종 데이터 (updated · deal_range · brands · skus · deals)
  site/index.html  scripts/build_diaper_html.py 로 생성 (A버전 · oohah-diaper.pages.dev)
  site-b/index.html scripts/build_diaper_html_b.py 로 생성 (B버전 · oohah-diaper-b.pages.dev, 쿠팡 파트너스 제거판)

안전 원칙
  - 에누리 카탈로그에서 가격을 새로 확인한 상품만 price/per 를 바꾼다.
  - 차단(403/429)·오류·형식 불일치·비정상 급변 상품은 이전 값 그대로 둔다(덮어쓰지 않음).
  - 다나와는 서버 IP 를 막는 경우가 많아, 못 읽으면 이전 값을 그대로 둔다.
  - 확인되지 않은 날짜·가격·딜은 만들지 않는다. 새 핫딜은 지름알림·베이비핫딜 검색에 실제로 올라온 글만 쓴다.
  - 가격을 실제로 확인한 날(checkedOn)을 상품마다 남기고, data.json 에 기준 단가 마지막 확인일(priceAsOf)을 적는다.
  - 에누리에서 하나도 못 읽어도(전면 차단 등) 경고만 남기고 계속 진행한다. 직전 가격·확인일은 그대로 둔다.
"""
import datetime
import html
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
SKUS_PATH = os.path.join(DATA_DIR, "skus.json")
DEALS_PATH = os.path.join(DATA_DIR, "deals.json")
DATA_PATH = os.path.join(DATA_DIR, "data.json")

KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(KST).date()
WIN_START = TODAY - datetime.timedelta(days=30)
WIN_END = TODAY

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")
HDRS = {"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}

BRANDS = ["하기스", "팸퍼스", "보솜이", "페넬로페", "리베로", "네이처러브메레", "나비잠", "킨도",
          "모모래빗", "마미포코", "슈퍼대디", "군(GOO.N)", "오로라"]

# 상품이 바뀐 게 아니라 일시적으로 이상한 값이 들어오는 것을 막는 상한/하한
PER_MIN, PER_MAX = 40, 4000          # 원/매
MAX_CHANGE = 0.5                     # 직전 가격 대비 ±50% 넘게 변하면 보류


def log(*a):
    print(*a, flush=True)


def _iso_from_dot(d):
    """'2026.12.22' → '2026-12-22'. 형식이 다르면 None."""
    m = re.match(r"^(\d{4})\.(\d{1,2})\.(\d{1,2})$", (d or "").strip())
    if not m:
        return None
    return "%04d-%02d-%02d" % (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def http_get(url, timeout=25, tries=3, backoff=1.5, hdr=None):
    """(status, body). HTTP 오류는 그 상태 코드(예: 403)와 'HTTP NNN' 문자열을,
    연결 실패는 status=0 과 오류 문자열을 돌려준다."""
    last_status, last = 0, "unknown"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=hdr or HDRS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", errors="ignore")
                return r.status, body
        except urllib.error.HTTPError as e:  # noqa
            last_status, last = e.code, "HTTP %s" % e.code
            if e.code in (400, 401, 403, 404, 410):
                break
        except Exception as e:  # noqa
            last_status, last = 0, "%s: %s" % (type(e).__name__, e)
        time.sleep(backoff * (i + 1))
    return last_status, last


# ── 1. 에누리 카탈로그 최저가 ────────────────────────────────────────────────
def enuri_fetch(sku):
    """카탈로그 og:title / og:description 에서 최저가 확인. 실패 사유 문자열 반환."""
    opt_id = sku["link"].rstrip("/").split("/")[-1]
    if not opt_id.isdigit():
        return None, "bad link"
    status, body = http_get("https://price.enuri.com/catalog/%s" % opt_id)
    if status in (401, 403, 429):
        return None, "blocked (HTTP %d)" % status
    if status != 200 or len(body) < 20000:
        return None, "fetch fail (%s, %d bytes)" % (status, len(body if isinstance(body, str) else ""))
    t = re.search(r'<meta property="og:title" content="([^"]*)"', body)
    title = t.group(1) if t else ""
    d = re.search(r'<meta property="og:description" content="최저가 ([0-9,]+)원"', body)
    if d:
        price = int(d.group(1).replace(",", ""))
    else:
        d2 = re.search(r'"minPrice":"([0-9,]+)"', body)
        price = int(d2.group(1).replace(",", "")) if d2 else None
    if not price:
        return None, "no price in page"
    om = re.search(r"\[([^\]]*)\]", title)
    opt = om.group(1) if om else None
    if opt != sku["opt"]:
        return None, "option mismatch (%r != %r)" % (opt, sku["opt"])
    return price, None


def refresh_enuri(skus):
    targets = [s for s in skus if s.get("source", "enuri") == "enuri"]
    log("[enuri] fetching %d catalog pages ..." % len(targets))
    results = {}

    # 전면 차단(403·429)이면 첫 8건에서 바로 멈춘다. 성공이 하나도 없는 채로
    # 251개 페이지를 계속 두드리면 차단만 오래가고 로그에도 사유가 남지 않는다.
    stop = threading.Event()
    gate = threading.Lock()
    state = {"streak": 0, "ok": 0}

    def work(s):
        if stop.is_set():
            return s["id"], None, "skipped (blocked)"
        p, err = enuri_fetch(s)
        if p is not None:
            with gate:
                state["ok"] += 1
                state["streak"] = 0
        elif err and err.startswith("blocked"):
            with gate:
                state["streak"] += 1
                if state["ok"] == 0 and state["streak"] >= 8:
                    stop.set()
        time.sleep(0.15)
        return s["id"], p, err

    with ThreadPoolExecutor(max_workers=4) as ex:
        for sid, p, err in ex.map(work, targets):
            results[sid] = (p, err)
    if stop.is_set():
        log("[enuri] blocked on first %d requests -> stopped early" % state["streak"])

    ok = changed = skipped = 0
    reasons = {}
    for s in targets:
        p, err = results[s["id"]]
        if p is None:
            skipped += 1
            k = re.sub(r"\(.*\)", "", err or "fail").strip()
            reasons[k] = reasons.get(k, 0) + 1
            continue
        old = s["price"]
        per = int(p / s["count"] + 0.5)
        if not (PER_MIN <= per <= PER_MAX) or not (old <= 0 or abs(p - old) <= old * MAX_CHANGE):
            skipped += 1
            reasons["sanity hold"] = reasons.get("sanity hold", 0) + 1
            log("  [enuri] hold %s %s %s %d단계 %s: %s -> %s" % (
                s["brand"], s["line"], s["form"], s["stage"], s["opt"], old, p))
            continue
        ok += 1
        if p != old:
            changed += 1
            log("  [enuri] %s %s %s %d단계 %s: %d -> %d (%d -> %d원/매)" % (
                s["brand"], s["line"], s["form"], s["stage"], s["opt"], old, p, s["per"], per))
        s["price"] = p
        s["per"] = per
        s["checkedOn"] = TODAY.isoformat()
    log("[enuri] ok=%d changed=%d skipped=%d %s" % (ok, changed, skipped, reasons))
    return ok, skipped


# ── 2. 다나와 (서버 IP 차단 시 이전 값 유지) ────────────────────────────────
def danawa_fetch(sku):
    pcode = str(sku.get("modelId") or "")
    if not re.match(r"^[A-Za-z0-9]+$", pcode):
        return None, "no pcode"
    status, body = http_get("https://prod.danawa.com/info/?pcode=%s" % pcode, tries=2)
    if status != 200 or len(body) < 20000:
        return None, "blocked/fetch fail (%s)" % status
    if "Access Denied" in body[:500]:
        return None, "access denied"
    m = (re.search(r'"minPrice"\s*:\s*"?([0-9,]+)', body)
         or re.search(r'id="minPrice"[^>]*>\s*([0-9,]+)', body))
    if not m:
        return None, "no price in page"
    return int(m.group(1).replace(",", "")), None


def refresh_danawa(skus):
    targets = [s for s in skus if s.get("source") == "danawa"]
    log("[danawa] trying %d (blocked -> keep previous value)" % len(targets))
    ok = 0
    reasons = {}
    for s in targets:
        p, err = danawa_fetch(s)
        if p is None:
            reasons[re.sub(r"\(.*\)", "", err or "fail").strip()] = reasons.get(
                re.sub(r"\(.*\)", "", err or "fail").strip(), 0) + 1
            continue
        per = int(p / s["count"] + 0.5)
        old = s["price"]
        if not (PER_MIN <= per <= PER_MAX) or not (old <= 0 or abs(p - old) <= old * MAX_CHANGE):
            reasons["sanity hold"] = reasons.get("sanity hold", 0) + 1
            continue
        if p != old:
            log("  [danawa] %s %s %s %d단계 %s: %d -> %d (%d -> %d원/매)" % (
                s["brand"], s["line"], s["form"], s["stage"], s["opt"], old, p, s["per"], per))
        s["price"] = p
        s["per"] = per
        s["checkedOn"] = TODAY.isoformat()
        ok += 1
    log("[danawa] ok=%d held=%d %s" % (ok, len(targets) - ok, reasons))
    return ok, len(targets) - ok


# ── 3. 핫딜 (지름알림 검색) ──────────────────────────────────────────────────
# 같은 IP에서 3~4번 요청하면 403으로 막히므로, 하루 1회 실행에서는 30일 딜을
# 넓게 덮는 핵심 4개만 부른다. 대부분의 제목은 '기저귀'에 걸리고, 제목에
# '기저귀'가 없는 하기스·나비잠 글을 브랜드 키워드가 받친다(2026-12-23 기준).
JIRUM_KEYWORDS = ["기저귀", "하기스", "팸퍼스", "나비잠"]
JIRUM_GAP = 1.2              # 요청 간 간격(초)

BRAND_PAT = [
    ("하기스", ("하기스",)),
    ("팸퍼스", ("팸퍼스",)),
    ("보솜이", ("보솜이",)),
    ("페넬로페", ("페넬로페",)),
    ("리베로", ("리베로",)),
    ("네이처러브메레", ("네이처러브메레", "네이쳐러브메레")),
    ("나비잠", ("나비잠",)),
    ("킨도", ("킨도",)),
    ("모모래빗", ("모모래빗",)),
    ("마미포코", ("마미포코",)),
    ("슈퍼대디", ("슈퍼대디",)),
    ("군(GOO.N)", ("군 기저귀", "군기저귀", "GOO.N", "구온")),
    ("오로라", ("오로라", "OLOLA")),
]
LINE_ALIAS = {"하기스": {"네이처밤부": "네이처메이드 밤부"}}


def norm(s):
    return re.sub(r"\s+", "", (s or "")).lower()


def parse_jirum_items(html):
    t = html.replace('\\"', '"')
    starts = [m.start() for m in re.finditer(r'\{"id":"\d+",', t)]
    out = []
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else min(len(t), s + 4000)
        chunk = t[s:e]

        def g(field):
            m = re.search(r'"%s":"((?:[^"\\]|\\.)*)"' % field, chunk)
            return m.group(1) if m else None

        gid = re.search(r'\{"id":"(\d+)"', chunk)
        if not gid:
            continue
        pm = re.search(r'"provider":\{"nameKr":"([^"]*)"', chunk)
        em = re.search(r'"isEnd":(true|false)', chunk)
        out.append(dict(id=gid.group(1), title=g("title"), url=g("url"), price=g("price"),
                        mallName=g("mallName"), provider_name=(pm.group(1) if pm else ""),
                        postedAt=g("postedAt"),
                        isEnd=bool(em and em.group(1) == "true")))
    return out


def detect_brand(title):
    for brand, pats in BRAND_PAT:
        for p in pats:
            if p in title:
                return brand
    return None


def detect_line(brand, title):
    lines = set()
    for s in SKUS_LINES.get(brand, ()):
        lines.add(s)
    for a, b in LINE_ALIAS.get(brand, {}).items():
        lines.add(b)
    nt = norm(title)
    best = None
    for ln in lines:
        if norm(ln) and norm(ln) in nt:
            if best is None or len(norm(ln)) > len(norm(best)):
                best = ln
    return best


def parse_money(x):
    if not x:
        return None
    m = re.search(r"([0-9][0-9,]{2,})", str(x))
    if not m:
        return None
    v = int(m.group(1).replace(",", ""))
    return v if 1000 <= v <= 500000 else None


def parse_count(title):
    # "48매", "68p 1팩" 처럼 총 매수가 분명한 표기만 해석한다.
    # "160매 4팩" 은 (160매짜리 4팩)인지 (40매×4팩=160매)인지 제목만으로 알 수 없어
    # 매수 미상(None)으로 두고 장당가·핫딜 매칭에 쓰지 않는다.
    m = re.search(r"(\d{1,3})\s*(?:매|p)\s*1\s*팩", title)
    if m:
        return int(m.group(1))
    if re.search(r"\d{1,3}\s*(?:매|p|개입)\s*\d{1,2}\s*(?:팩|박스|개)", title):
        return None
    m = re.search(r"총\s*(\d{1,3})\s*매", title)
    if m:
        return int(m.group(1))
    nums = sorted(set(int(x) for x in re.findall(r"(\d{1,3})\s*매", title)))
    if len(nums) == 1 and not re.search(r"\d\s*(?:팩|박스)", title):
        return nums[0]
    return None


def parse_stage(title):
    if re.search(r"\d\s*[~\-–]\s*\d\s*단계", title):
        return None
    nums = sorted(set(int(x) for x in re.findall(r"(\d)\s*단계", title)))
    if len(nums) == 1 and 1 <= nums[0] <= 7:
        return nums[0]
    return None


def parse_form(title):
    b, p = ("밴드" in title), ("팬티" in title)
    if b and not p:
        return "밴드"
    if p and not b:
        return "팬티"
    return None


def jirum_to_deal(it):
    title = (it.get("title") or "").strip()
    if not title or it.get("isEnd"):
        return None
    if "기저귀" not in title or "체험팩" in title:
        return None
    if "+" in title or "＋" in title:
        # 여러 라인이 섞인 딜은 제목만으로 라인·단계를 확정할 수 없어 자동 등록하지 않는다
        return None
    brand = detect_brand(title)
    if not brand:
        return None
    line = detect_line(brand, title)
    if not line:
        # 라인을 제목으로 확정할 수 없는 글(일자형 라이너·혼합딜 등)은 자동 등록하지 않는다
        return None
    price = parse_money(it.get("price")) or None
    if price is None:
        m = re.search(r"([0-9][0-9,]{2,})\s*원", title)
        price = parse_money(m.group(1)) if m else None
    if price is None:
        return None
    count = parse_count(title)
    per = int(price / count + 0.5) if count else None
    if per is not None and not (PER_MIN <= per <= PER_MAX):
        return None
    try:
        utc = datetime.datetime.strptime(it["postedAt"], "%Y-%m-%dT%H:%M:%S.%fZ")
    except Exception:  # noqa
        return None
    d_kst = (utc.replace(tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=9)).date()
    if not (WIN_START <= d_kst <= WIN_END):
        return None
    url = it.get("url") or ("https://jirum-alarm.com/products/%s" % it["id"])
    return dict(date=d_kst.isoformat(), src=(it.get("mallName") or it.get("provider_name") or "지름알림"),
                via="지름알림", brand=brand, line=line, form=parse_form(title),
                stage=parse_stage(title), title=title, price=price, count=count, per=per, url=url)


def _dup_of(d, seen):
    # 같은 날 · 같은 가격 · 같은 브랜드·라인이면 같은 딜로 본다.
    # 제목에 단계/매수 표기가 없어 한쪽이 None 이면 중복으로 잡되,
    # 둘 다 적혔는데 값이 다르면 다른 딜(다른 단계·다른 매수 구성).
    for e in seen:
        if (e["date"], e["price"], e["brand"], e["line"]) != (d["date"], d["price"], d["brand"], d["line"]):
            continue
        if e["stage"] is not None and d["stage"] is not None and e["stage"] != d["stage"]:
            continue
        if e["count"] is not None and d["count"] is not None and e["count"] != d["count"]:
            continue
        return True
    return False


def fetch_jirum_deals(existing):
    seen_url = set(d.get("url") for d in existing if d.get("url"))
    seen = [dict(date=d.get("date"), price=d.get("price"), brand=d.get("brand"), line=d.get("line"),
                 stage=d.get("stage"), count=d.get("count")) for d in existing]
    added, failed, blocked = [], 0, None
    for i, kw in enumerate(JIRUM_KEYWORDS):
        if i:
            time.sleep(JIRUM_GAP)
        url = "https://jirum-alarm.com/search?keyword=%s" % urllib.parse.quote(kw)
        status, body = http_get(url, tries=2)
        if status == 403:
            # 같은 IP가 반복 요청하면 403(RBAC: access denied)로 막힌다. 더 두드리지 않고 멈춘다.
            blocked = status
            log("  [jirum] HTTP 403 -> stop keyword loop (fail-open)")
            break
        if status != 200 or "postedAt" not in body:
            failed += 1
            log("  [jirum] fail %s (%s)" % (kw, status))
            continue
        for it in parse_jirum_items(body):
            d = jirum_to_deal(it)
            if not d:
                continue
            if d["url"] in seen_url or _dup_of(d, seen):
                continue
            seen_url.add(d["url"])
            seen.append(dict(date=d["date"], price=d["price"], brand=d["brand"], line=d["line"],
                             stage=d["stage"], count=d["count"]))
            added.append(d)
    if blocked:
        print("::warning title=jirum blocked::지름알림 검색이 HTTP %d로 막혀 핫딜 수집을 일부 중단했습니다(신규 %d건)."
              % (blocked, len(added)), flush=True)
    log("[jirum] keywords=%d failed=%d blocked=%s new=%d" % (len(JIRUM_KEYWORDS), failed, blocked, len(added)))
    for d in added[:20]:
        log("  [jirum] NEW %s %s %s %s %s단계 %s매 %s원 (%s원/매)" % (
            d["date"], d["brand"], d["line"], d["form"], d["stage"], d["count"], d["price"], d["per"]))
    return added


# ── 3-b. 핫딜 (베이비핫딜 bbhd.kr 검색) ─────────────────────────────────────
BBHD_SEARCH = "https://bbhd.kr/bbs/bbs/search.php?stx=%s&sfl=wr_subject&sop=and&page=%d"
BBHD_VIEW = "https://bbhd.kr/bbs/bbs/board.php?bo_table=%s&wr_id=%s"
BBHD_KEYWORD = "기저귀"
BBHD_PAGES = 2
BBHD_GAP = 0.6            # 요청 간 간격(초)
BBHD_HDRS = dict(HDRS, Referer="https://bbhd.kr/")


def parse_bbhd_list(page_html):
    """베이비핫딜(gnuboard) 검색 결과 HTML → [{wr_id, bo_table, url, title, date}]"""
    out = []
    for ch in page_html.split("<li>"):
        if "sch_res_title" not in ch:
            continue
        m = re.search(r'<a href="([^"]+)" class="sch_res_title">(.*?)</a>', ch, re.S)
        if not m:
            continue
        href = html.unescape(m.group(1))
        wm = re.search(r"wr_id=(\d+)", href)
        bm = re.search(r"bo_table=([A-Za-z0-9_]+)", href)
        dm = re.search(r'<span class="sch_datetime">.*?(\d{2,4})-(\d{2})-(\d{2})\s+(\d{2}:\d{2}:\d{2})', ch, re.S)
        if not (wm and dm):
            continue
        y = int(dm.group(1))
        if y < 100:
            y += 2000
        bo = bm.group(1) if bm else "free"
        title = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        out.append(dict(wr_id=wm.group(1), bo_table=bo, url=BBHD_VIEW % (bo, wm.group(1)), title=title,
                        date="%04d-%02d-%02d" % (y, int(dm.group(2)), int(dm.group(3)))))
    return out


def bbhd_detail_text(page_html):
    """상세 페이지 본문(#bo_v_con)을 평문으로. 못 찾으면 빈 문자열."""
    i = page_html.find('id="bo_v_con"')
    if i < 0:
        return ""
    seg = page_html[i:i + 40000]
    k = seg.find("이 게시글에는 제휴링크")
    if k > 0:
        seg = seg[:k]
    seg = re.sub(r"<script.*?</script>", "", seg, flags=re.S)
    seg = re.sub(r"<br\s*/?>", "\n", seg)
    seg = re.sub(r"<[^>]+>", "\n", seg)
    return html.unescape(seg).strip()


def bbhd_parse_body(body, brand, line):
    """본문에서 (단계, 장당가)를 확정할 수 있는 것만 뽑는다.
    '4단계 기준 장당 344원' 같은 표기가 없으면 (None, None).
    한 글에 다른 라인 단가가 섞여 있으면 제목 라인과 이어진 것만 쓴다."""
    t = re.sub(r"[ \t\u00a0]+", " ", body or "")
    if re.search(r"\d\s*[~\-–]\s*\d\s*단계", t):
        return None, None          # '4~6단계' 같은 범위 표기는 어느 단계인지 확정할 수 없다
    lines = list(SKUS_LINES.get(brand, ()))
    our = norm(line)
    line_pats = []
    for ln in lines:
        key = norm(ln)
        if key:
            line_pats.append((key, re.compile(r"\s*".join(re.escape(c) for c in key), re.I)))

    def owner(m):
        # 단가 표기와 가장 가까이 붙어 있는 라인 이름으로 어느 라인 단가인지 판단한다.
        # (한 글에 맥스드라이·네이처메이드 단가가 같이 있어도 각자 짝을 찾는다)
        cands = []
        for key, pat in line_pats:
            for mm in pat.finditer(t):
                if mm.end() <= m.start():
                    dist = m.start() - mm.end()
                elif mm.start() >= m.end():
                    dist = mm.start() - m.end()
                else:
                    dist = 0
                if dist <= 140:
                    cands.append((dist, -len(key), key))
        if not cands:
            return 1               # 라인 언급 없음
        cands.sort()
        return 0 if cands[0][2] == our else 2   # 같은 자리면 긴 라인 이름 우선

    scored = []
    for m in re.finditer(r"장당\s*([0-9][0-9,]{1,5})\s*원", t):
        v = int(m.group(1).replace(",", ""))
        if PER_MIN <= v <= PER_MAX:
            scored.append((owner(m), m, v))
    chosen = None
    if scored:
        ours = [x for x in scored if x[0] == 0]
        if ours and len(set(x[2] for x in ours)) == 1:
            chosen = ours[0]
        elif not ours and len(scored) == 1 and scored[0][0] == 1:
            chosen = scored[0]
    if scored and chosen is None:
        # 단가 표기가 다른 라인 것이거나 어느 라인인지 엇갈리면 단계까지 가져오지 않는다
        return None, None
    per = chosen[2] if chosen else None

    def stage_in(seg):
        if re.search(r"\d\s*[~\-–]\s*\d\s*단계", seg):
            return None
        ss = sorted(set(int(x) for x in re.findall(r"([1-7])\s*단계", seg)))
        return ss[0] if len(ss) == 1 else None

    stage = stage_in(t[max(0, chosen[1].start() - 70):chosen[1].end() + 30]) if chosen else None
    if stage is None:
        stage = stage_in(t)
    return stage, per


def bbhd_to_deal(item, body):
    """목록 한 줄 + 상세 본문 → deals.json 한 건. 확정 못 하면 None."""
    title = item["title"]
    if "기저귀" not in title or any(x in title for x in ("정리함", "트롤리", "체험팩")):
        return None
    m = re.match(r"^([^()\s]{1,12})\)\s*", title)
    src = m.group(1).strip() if m else "베이비핫딜"
    brand = detect_brand(title)
    if not brand:
        return None
    line = detect_line(brand, title)
    if not line:
        return None                # 라인을 제목으로 확정할 수 없으면 자동 등록하지 않는다
    pm = re.findall(r"([0-9][0-9,]{1,6})\s*원", title)
    price = parse_money(pm[-1]) if pm else None
    if price is None:
        return None
    count = parse_count(title)
    stage, per = bbhd_parse_body(body, brand, line)
    if stage is None:
        stage = parse_stage(title)
    if per is None and count:
        per = int(price / count + 0.5)
    if per is not None and not (PER_MIN <= per <= PER_MAX):
        per = None
    return dict(date=item["date"], src=src, via="베이비핫딜", brand=brand, line=line,
                form=parse_form(title), stage=stage, title=title, price=price,
                count=count, per=per, url=item["url"])


def fetch_bbhd_deals(existing):
    """베이비핫딜 검색 최근 글 중 deals.json 에 없는 것만 상세 1회 읽어 추가.
    실패·0건이어도 예외를 밖으로 내지 않는다(fail-open)."""
    added = []
    items = []
    seen_wr = set()
    seen_url = set(d.get("url") for d in existing if d.get("url"))
    for u in seen_url:
        wm = re.search(r"wr_id=(\d+)", u)
        if wm:
            seen_wr.add(wm.group(1))
    seen = [dict(date=d.get("date"), price=d.get("price"), brand=d.get("brand"), line=d.get("line"),
                 stage=d.get("stage"), count=d.get("count")) for d in existing]
    try:
        for page in range(1, BBHD_PAGES + 1):
            if page > 1:
                time.sleep(BBHD_GAP)
            url = BBHD_SEARCH % (urllib.parse.quote(BBHD_KEYWORD), page)
            status, body = http_get(url, tries=2, hdr=BBHD_HDRS)
            if status != 200 or "sch_res_title" not in body:
                log("  [bbhd] search page %d failed (%s)" % (page, status))
                if page == 1:
                    print("::warning title=bbhd search failed::베이비핫딜 검색 1페이지 응답 %s — 이번 실행은 베이비핫딜 없이 진행."
                          % status, flush=True)
                break
            page_items = parse_bbhd_list(body)
            log("  [bbhd] search page %d: %d items" % (page, len(page_items)))
            if not page_items:
                break
            for it in page_items:
                if it["wr_id"] in seen_wr:
                    continue
                if any(x["wr_id"] == it["wr_id"] for x in items):
                    continue
                items.append(it)

        for it in items:
            if not (WIN_START.isoformat() <= it["date"] <= WIN_END.isoformat()):
                continue
            title = it["title"]
            # 상세 페이지를 읽기 전에 제목에서 브랜드·라인·가격이 확정되는 글만 남긴다
            if "기저귀" not in title or any(x in title for x in ("정리함", "트롤리", "체험팩")):
                continue
            brand = detect_brand(title)
            if not brand or not detect_line(brand, title):
                continue
            if not re.search(r"[0-9][0-9,]{1,6}\s*원", title):
                continue
            time.sleep(BBHD_GAP)
            status, page_html = http_get(it["url"], tries=2, hdr=BBHD_HDRS)
            if status != 200 or 'id="bo_v_con"' not in page_html:
                log("  [bbhd] detail wr_id=%s failed (%s)" % (it["wr_id"], status))
                continue
            d = bbhd_to_deal(it, bbhd_detail_text(page_html))
            if not d:
                log("  [bbhd] skip wr_id=%s (확정 불가) %s" % (it["wr_id"], title))
                continue
            if d["url"] in seen_url or _dup_of(d, seen):
                log("  [bbhd] dup wr_id=%s %s" % (it["wr_id"], title))
                continue
            seen_url.add(d["url"])
            seen.append(dict(date=d["date"], price=d["price"], brand=d["brand"], line=d["line"],
                             stage=d["stage"], count=d["count"]))
            added.append(d)
    except Exception as e:  # noqa
        log("[bbhd] error %s: %s" % (type(e).__name__, e))
        print("::warning title=bbhd error::베이비핫딜 수집 중 오류(%s). 이번 실행은 여기까지 반영." % type(e).__name__,
              flush=True)
    log("[bbhd] new_candidates=%d new=%d" % (len(items), len(added)))
    for d in added[:20]:
        log("  [bbhd] NEW %s %s %s %s %s단계 %s매 %s원 (%s원/매) | %s" % (
            d["date"], d["brand"], d["line"], d["form"], d["stage"], d["count"], d["price"], d["per"],
            d["title"]))
    return added


# ── 4. 데이터 조립 (work/diaper_data/build_data.py 의 매칭 규칙과 동일) ───────
def deal_gender(d):
    t = d.get("title") or ""
    m, g = ("남아" in t), ("여아" in t)
    if m and g:
        return "both"
    return "남아" if m else ("여아" if g else None)


def build_data(skus, deals_all):
    deals = [d for d in deals_all if d.get("date") and WIN_START.isoformat() <= d["date"] <= WIN_END.isoformat()]
    deals.sort(key=lambda d: (d["date"], d.get("price") or 0), reverse=True)
    skus = sorted(skus, key=lambda s: (BRANDS.index(s["brand"]), s["line"], s["form"], s["stage"], s["per"]))
    for i, s in enumerate(skus):
        s["id"] = "sku%02d" % (i + 1)

    def gender_ok(s, d):
        dg = deal_gender(d)
        if s["gender"] in ("남아", "여아"):
            return dg == s["gender"]
        return dg in (None, "both")

    for s in skus:
        cand = [d for d in deals if d["brand"] == s["brand"] and d["line"] == s["line"]
                and (d["form"] is None or d["form"] == s["form"])
                and d["stage"] == s["stage"] and d.get("per") and gender_ok(s, d)]
        line_deals = [d for d in deals if d["brand"] == s["brand"] and d["line"] == s["line"]]
        hot = min(cand, key=lambda d: d["per"]) if cand else None
        s["hot"] = hot["per"] if hot else None
        s["hotDate"] = hot["date"] if hot else None
        s["hotSrc"] = hot["src"] if hot else None
        s["hotVia"] = hot["via"] if hot else None
        s["hotTitle"] = hot["title"] if hot else None
        s["dealCount"] = len(line_deals)
        base = min(s["per"], s["hot"]) if s["hot"] else s["per"]
        s["thr"] = int(base * 0.95 // 10 * 10)

    # 기준 단가 마지막 확인일: 상품 대부분이 같은 날 확인된 날짜(동률이면 더 최근 날짜).
    # 에누리가 막혀 일부 상품만 오늘 값이어도, 오래된 기준가를 오늘 것처럼 보이게 하지 않는다.
    counts = {}
    for s in skus:
        k = s.get("checkedOn") or ""
        if k:
            counts[k] = counts.get(k, 0) + 1
    price_as_of = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0] if counts else TODAY.isoformat()

    return dict(updated=TODAY.strftime("%Y.%m.%d"),
                priceAsOf=price_as_of.replace("-", "."),
                deal_range=dict(**{"from": WIN_START.isoformat(), "to": WIN_END.isoformat()}),
                brands=BRANDS, skus=skus, deals=deals)


SKUS_LINES = {}


def main():
    global SKUS_LINES
    skus = json.load(open(SKUS_PATH, encoding="utf-8"))
    deals_all = json.load(open(DEALS_PATH, encoding="utf-8"))
    SKUS_LINES = {}
    for s in skus:
        SKUS_LINES.setdefault(s["brand"], set()).add(s["line"])

    # checkedOn: 가격을 실제로 확인한 마지막 날. 기존 파일에 없으면 직전 data.json 의
    # updated(그 가격을 확인한 날)로 채우고, 오늘 새로 확인한 상품만 refresh_* 가 바꾼다.
    seed_on = None
    if os.path.exists(DATA_PATH):
        try:
            seed_on = _iso_from_dot(json.load(open(DATA_PATH, encoding="utf-8")).get("updated"))
        except Exception:  # noqa
            seed_on = None
    seed_on = seed_on or TODAY.isoformat()
    for s in skus:
        if not s.get("checkedOn"):
            s["checkedOn"] = seed_on

    log("== diaper update %s (KST) | skus=%d deals=%d | price_as_of(before)=%s" % (
        TODAY.isoformat(), len(skus), len(deals_all), seed_on))
    enuri_ok, enuri_skip = refresh_enuri(skus)
    if enuri_ok == 0:
        # 전면 차단이어도 핫딜 갱신과 사이트 빌드는 계속한다. 기준가는 직전 확인값 그대로.
        log("!! enuri: no SKU could be confirmed (blocked?). keeping previous price/per; continue with deals")
        print("::warning title=enuri blocked::에누리 %d개 상품 중 0개만 확인돼(HTTP 403 등 차단) "
              "기준 단가는 직전 확인일(%s) 값 그대로 두고 핫딜 갱신·사이트 빌드는 계속 진행합니다. "
              "GitHub Actions IP에서 에누리가 차단 중인지 확인 필요." % (enuri_skip, seed_on.replace("-", ".")),
              flush=True)
    refresh_danawa(skus)

    added = fetch_jirum_deals(deals_all)
    deals_all.extend(added)
    added_bbhd = fetch_bbhd_deals(deals_all)
    deals_all.extend(added_bbhd)
    # 30일 창 밖으로 나간 기록은 누적 파일에서도 정리한다(최신 90일만 보관)
    keep_from = (TODAY - datetime.timedelta(days=90)).isoformat()
    deals_all = [d for d in deals_all if d.get("date", "") >= keep_from]
    deals_all.sort(key=lambda d: d.get("date", ""), reverse=True)

    json.dump(skus, open(SKUS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(deals_all, open(DEALS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    data = build_data(skus, deals_all)
    json.dump(data, open(DATA_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("== data.json: updated=%s priceAsOf=%s deals(in window)=%d hot_matched=%d" % (
        data["updated"], data["priceAsOf"], len(data["deals"]), sum(1 for s in data["skus"] if s.get("hot"))))

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_diaper_html.py")])
    if r.returncode != 0:
        log("!! html build failed")
        return 3
    # B버전(쿠팡 파트너스 제거판)은 방금 만든 site/index.html 에서 변환해 site-b/index.html 로 낸다.
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_diaper_html_b.py")])
    if r.returncode != 0:
        log("!! html b build failed")
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
