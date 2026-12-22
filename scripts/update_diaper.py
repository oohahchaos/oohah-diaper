#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기저귀 장당 최저가·핫딜 추적기 — 매일 자동 갱신 (GitHub Actions, 06:00 KST)

읽기/쓰기
  data/skus.json   등록 상품 278개 + 마지막으로 확인된 최저가
  data/deals.json  누적 핫딜 기록
  data/data.json   사이트가 읽는 최종 데이터 (updated · deal_range · brands · skus · deals)
  site/index.html  scripts/build_diaper_html.py 로 생성

안전 원칙
  - 에누리 카탈로그에서 가격을 새로 확인한 상품만 price/per 를 바꾼다.
  - 차단(403/429)·오류·형식 불일치·비정상 급변 상품은 이전 값 그대로 둔다(덮어쓰지 않음).
  - 다나와는 서버 IP 를 막는 경우가 많아, 못 읽으면 이전 값을 그대로 둔다.
  - 확인되지 않은 날짜·가격·딜은 만들지 않는다. 새 핫딜은 지름알림 검색에 실제로 올라온 글만 쓴다.
  - 에누리에서 하나도 못 읽으면(전면 차단 등) 파일을 쓰지 않고 종료코드 2 로 끝낸다.
"""
import datetime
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


def http_get(url, timeout=25, tries=3, backoff=1.5):
    """(status, body). HTTP 오류는 그 상태 코드(예: 403)와 'HTTP NNN' 문자열을,
    연결 실패는 status=0 과 오류 문자열을 돌려준다."""
    last_status, last = 0, "unknown"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HDRS)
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
        ok += 1
    log("[danawa] ok=%d held=%d %s" % (ok, len(targets) - ok, reasons))
    return ok, len(targets) - ok


# ── 3. 핫딜 (지름알림 검색) ──────────────────────────────────────────────────
JIRUM_KEYWORDS = ["하기스 기저귀", "팸퍼스 기저귀", "보솜이 기저귀", "페넬로페 기저귀", "리베로 기저귀",
                  "네이처러브메레 기저귀", "나비잠 기저귀", "킨도 기저귀", "모모래빗 기저귀",
                  "마미포코 기저귀", "슈퍼대디 기저귀", "군 기저귀", "오로라 기저귀", "기저귀 핫딜"]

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


def fetch_jirum_deals(existing):
    seen_url = set(d.get("url") for d in existing if d.get("url"))
    seen = [dict(date=d.get("date"), price=d.get("price"), brand=d.get("brand"), line=d.get("line"),
                 stage=d.get("stage"), count=d.get("count")) for d in existing]

    def _is_dup(d):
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
    added, failed = [], 0
    for kw in JIRUM_KEYWORDS:
        url = "https://jirum-alarm.com/search?keyword=%s" % urllib.parse.quote(kw)
        status, body = http_get(url, tries=2)
        if status != 200 or "postedAt" not in body:
            failed += 1
            log("  [jirum] fail %s (%s)" % (kw, status))
            continue
        for it in parse_jirum_items(body):
            d = jirum_to_deal(it)
            if not d:
                continue
            if d["url"] in seen_url or _is_dup(d):
                continue
            seen_url.add(d["url"])
            seen.append(dict(date=d["date"], price=d["price"], brand=d["brand"], line=d["line"],
                             stage=d["stage"], count=d["count"]))
            added.append(d)
        time.sleep(0.5)
    log("[jirum] keywords=%d failed=%d new=%d" % (len(JIRUM_KEYWORDS), failed, len(added)))
    for d in added[:20]:
        log("  [jirum] NEW %s %s %s %s %s단계 %s매 %s원 (%s원/매)" % (
            d["date"], d["brand"], d["line"], d["form"], d["stage"], d["count"], d["price"], d["per"]))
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

    return dict(updated=TODAY.strftime("%Y.%m.%d"),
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

    log("== diaper update %s (KST) | skus=%d deals=%d" % (TODAY.isoformat(), len(skus), len(deals_all)))
    enuri_ok, enuri_skip = refresh_enuri(skus)
    if enuri_ok == 0:
        msg = ("enuri: no SKU could be confirmed (blocked?). "
               "Nothing written; keeping previous site data.")
        log("!! " + msg)
        print("::error title=enuri blocked::에누리 %d개 상품 중 0개만 확인돼(HTTP 403 등 차단) "
              "가격 갱신을 건너뛰고 이전 데이터를 유지했습니다. "
              "GitHub Actions IP에서 에누리가 차단 중인지 확인 필요." % enuri_skip, flush=True)
        return 2
    refresh_danawa(skus)

    added = fetch_jirum_deals(deals_all)
    deals_all.extend(added)
    # 30일 창 밖으로 나간 기록은 누적 파일에서도 정리한다(최신 90일만 보관)
    keep_from = (TODAY - datetime.timedelta(days=90)).isoformat()
    deals_all = [d for d in deals_all if d.get("date", "") >= keep_from]
    deals_all.sort(key=lambda d: d.get("date", ""), reverse=True)

    json.dump(skus, open(SKUS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(deals_all, open(DEALS_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    data = build_data(skus, deals_all)
    json.dump(data, open(DATA_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log("== data.json: updated=%s deals(in window)=%d hot_matched=%d" % (
        data["updated"], len(data["deals"]), sum(1 for s in data["skus"] if s.get("hot"))))

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_diaper_html.py")])
    if r.returncode != 0:
        log("!! html build failed")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
