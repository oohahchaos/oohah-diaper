#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기저귀 장당 최저가·핫딜 추적기 — 단일 HTML 빌드 (work/diaper_app/data.json → index.html)."""
import json
import os

import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "data.json")
if len(sys.argv) > 1:
    DATA_PATH = sys.argv[1]
DATA = json.load(open(DATA_PATH, encoding="utf-8"))
OUT = os.path.join(ROOT, "site", "index.html")

# 쿠팡 파트너스 간편 링크 13종 (대소문자 그대로)
# - 11종: 2026-12-18 17:22 실측(기저귀 개별 상품 vp/products)
# - 보솜이·네이처러브메레: 기저귀 파트너스 상품 제한 → 2026-12-19 쿠팡 파트너스 '간편 링크 만들기'로 만든 기저귀 검색 링크
#   (각각 '보솜이 메가드라이 기저귀', '네이처러브메레 슈퍼슬림 기저귀' 검색 → lptag=AF5730434)
COUPANG = {
    "하기스": "https://link.coupang.com/a/jzVjfSSMTc",
    "팸퍼스": "https://link.coupang.com/a/jzVjYiUcwu",
    "보솜이": "https://link.coupang.com/a/jBr6w1Ux76",
    "페넬로페": "https://link.coupang.com/a/jzVpccP3fw",
    "리베로": "https://link.coupang.com/a/jzVqxDhQ6u",
    "네이처러브메레": "https://link.coupang.com/a/jBr9ofZxdY",
    "나비잠": "https://link.coupang.com/a/jzVpOKw9Qq",
    "킨도": "https://link.coupang.com/a/jzVtcflWQC",
    "모모래빗": "https://link.coupang.com/a/jzVtQH2MqP",
    "마미포코": "https://link.coupang.com/a/jzVuyQfgmi",
    "슈퍼대디": "https://link.coupang.com/a/jzVvblsaMm",
    "군(GOO.N)": "https://link.coupang.com/a/jzVvXwIHFk",
    "오로라": "https://link.coupang.com/a/jzVwDXjHwa",
}
COUPANG_SEARCH_BRANDS = ("보솜이", "네이처러브메레")
_missing = [b for b in DATA["brands"] if b not in COUPANG]
assert not _missing, "쿠팡 링크 없는 브랜드: %r" % (_missing,)
assert len(COUPANG) == 13, len(COUPANG)
assert all(b in COUPANG for b in COUPANG_SEARCH_BRANDS)
COUPANG_JS = json.dumps(COUPANG, ensure_ascii=False, separators=(",", ":"))

DATA_JS = json.dumps(DATA, ensure_ascii=False, separators=(",", ":"))
assert "</script" not in DATA_JS.lower()

HTML = r'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
<meta name="description" content="하기스·팸퍼스·보솜이·페넬로페·리베로·네이처러브메레·나비잠·킨도·모모래빗·마미포코·슈퍼대디·군(GOO.N)·오로라 — 브랜드·단계별 기저귀 장당 최저가와 최근 핫딜을 한 화면에. 내 딜 장당 판독기 포함.">
<meta property="og:type" content="website">
<meta property="og:site_name" content="우아한카오스 OOHAH CHAOS">
<meta property="og:title" content="기저귀 장당 최저가 · 핫딜 추적기 | 우아한카오스">
<meta property="og:description" content="지금 온라인 최저가(장당)와 최근 30일 핫딜을 비교하고, 내 딜이 쟁여템인지 10초에 판독.">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="기저귀 장당 최저가 · 핫딜 추적기">
<meta name="twitter:description" content="브랜드·단계별 장당 최저가와 최근 핫딜, 쟁여템 기준가까지.">
<meta name="format-detection" content="telephone=no">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#F6F1E7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#14171C" media="(prefers-color-scheme: dark)">
<!-- [광고] Google AdSense 승인 후 아래 주소의 스크립트를 넣으세요.
     pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXXXXXXXXXXXXX -->
<!-- [광고] 카카오 애드핏 승인 후 t1.daumcdn.net/kas/static/ba.min.js 스크립트를 넣으세요. -->
<title>기저귀 장당 최저가 · 핫딜 추적기 — 우아한카오스</title>
<style>
:root{
  --paper:#F6F1E7;--paper2:#EFE8DA;--card:#FFFCF5;--ink:#1E222A;--ink2:#4F555D;--ink3:#8B8577;
  --line:#DCD3C0;--line2:#EAE3D4;--ochre:#A2703A;--ochre-soft:#EFE0C9;--sage:#5A7061;--sage-soft:#E2E8DF;
  --rose:#A0524B;--rose-soft:#F2E2DD;
  --shadow:0 1px 0 rgba(30,34,42,.04),0 18px 40px -34px rgba(30,34,42,.6);
  --read:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;
  --disp:"Nanum Myeongjo","Apple SD Gothic Neo","Malgun Gothic",system-ui,serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,"Courier New",monospace;
}
@media (prefers-color-scheme: dark){
  :root{--paper:#14171C;--paper2:#1A1E25;--card:#1E222A;--ink:#F3EEE3;--ink2:#C3BFB4;--ink3:#8C887E;
  --line:#333941;--line2:#2A2F37;--ochre:#D8A768;--ochre-soft:#33291C;--sage:#9DB6A4;--sage-soft:#26302A;
  --rose:#E09A92;--rose-soft:#33211E;--shadow:0 1px 0 rgba(0,0,0,.2),0 18px 40px -34px rgba(0,0,0,.9)}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:radial-gradient(130% 70% at 50% -12%,var(--card) 0%,var(--paper) 58%) no-repeat,var(--paper);
  color:var(--ink);font-family:var(--read);font-size:15px;line-height:1.62;letter-spacing:-.012em;
  -webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:break-word;overflow-x:hidden}
.wrap{max-width:520px;margin:0 auto;padding:calc(13px + env(safe-area-inset-top)) 16px calc(42px + env(safe-area-inset-bottom))}
a{color:inherit}
button,select,input{font-family:inherit}
.topline{display:flex;justify-content:space-between;align-items:center;gap:8px;font-family:var(--mono);font-size:8.5px;letter-spacing:.14em;color:var(--ink3);text-transform:uppercase}
.topline .dot{width:5px;height:5px;border-radius:50%;background:var(--ochre);display:inline-block;margin-right:5px;vertical-align:1px}
.topline b{font-weight:600;color:var(--ink2);letter-spacing:.06em}
.rule{height:1px;background:var(--ink);opacity:.85;margin:8px 0 12px}
h1{font-family:var(--disp);font-weight:700;font-size:28px;line-height:1.22;margin:0 0 7px;letter-spacing:-.035em}
h1 .hl{position:relative;display:inline-block}
h1 .hl::after{content:"";position:absolute;left:-2px;right:-2px;bottom:1px;height:9px;background:var(--ochre-soft);z-index:-1}
.lede{margin:0 0 10px;color:var(--ink2);font-size:12.5px;line-height:1.55}
.lede b{color:var(--ink);font-weight:650}
.asof{margin:-2px 0 10px;font-size:11px;line-height:1.5;color:var(--ink2);letter-spacing:-.005em}
.asof b{font-family:var(--mono);font-weight:600;color:var(--ink)}

/* ── 필터 ── */
.panel{margin:0 0 8px}
.row-scroll{display:flex;gap:5px;overflow-x:auto;padding:1px 0 3px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.row-scroll::-webkit-scrollbar{display:none}
.chip{appearance:none;flex:none;display:inline-flex;align-items:center;gap:5px;border:1px solid var(--line);background:var(--card);
  color:var(--ink2);border-radius:100px;padding:7px 11px;font-size:12px;line-height:1.2;letter-spacing:-.01em;cursor:pointer;
  -webkit-tap-highlight-color:transparent;white-space:nowrap}
.chip:active{transform:scale(.97)}
.chip .bd{width:6px;height:6px;border-radius:50%;background:var(--bc,#A2703A);display:inline-block;flex:none}
.chip[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--paper);font-weight:650}
.chip[aria-pressed="true"] .bd{box-shadow:0 0 0 1.5px rgba(255,255,255,.35)}
.chip[disabled]{opacity:.32;border-style:dashed;cursor:default;text-decoration:line-through;text-decoration-thickness:1px}
.chip[disabled]:active{transform:none}
.chip[disabled] .bd{opacity:.6}
.seg{display:flex;background:var(--paper2);border:1px solid var(--line);border-radius:100px;padding:3px;margin:2px 0 7px}
.seg button{flex:1;appearance:none;border:0;background:transparent;color:var(--ink2);font-size:12.5px;padding:6px 0;border-radius:100px;cursor:pointer;
  -webkit-tap-highlight-color:transparent}
.seg button[aria-pressed="true"]{background:var(--ink);color:var(--paper);font-weight:650}
.seg button[disabled]{opacity:.32;cursor:default;text-decoration:line-through;text-decoration-thickness:1px}
.stage-note{display:flex;align-items:flex-start;gap:6px;margin:6px 0 0;padding:7px 10px;border:1px dashed var(--line);border-radius:3px;background:var(--paper2);color:var(--ink2);font-size:11.5px;line-height:1.45;letter-spacing:-.01em;word-break:keep-all}
.stage-note[hidden]{display:none}
.stage-note::before{content:"i";flex:none;display:inline-flex;align-items:center;justify-content:center;width:14px;height:14px;border-radius:50%;background:var(--ochre-soft);color:var(--ochre);font-family:var(--mono);font-size:9px;font-weight:700;line-height:1;margin-top:1px}
.stage-note b{color:var(--ink);font-weight:650}
.count-line{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:2px 0 9px;font-family:var(--mono);font-size:9.5px;letter-spacing:.05em;color:var(--ink3)}
.count-line b{color:var(--ink);font-weight:600}
.sort-seg{display:inline-flex;gap:0;border:1px solid var(--line);border-radius:100px;overflow:hidden;background:var(--card)}
.sort-seg button{appearance:none;border:0;background:transparent;color:var(--ink3);font-family:var(--mono);font-size:9px;letter-spacing:.04em;padding:5px 9px;cursor:pointer}
.sort-seg button[aria-pressed="true"]{background:var(--ink);color:var(--paper);font-weight:700}
.btn-more{display:block;width:100%;appearance:none;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:3px;
  padding:11px 0;font-size:12.5px;font-weight:650;letter-spacing:-.01em;cursor:pointer;margin:2px 0 0}
.btn-more:active{transform:translateY(1px)}

/* ── 카드 ── */
.card{background:var(--card);border:1px solid var(--line);border-radius:4px;padding:12px 13px 11px;margin:0 0 9px;box-shadow:var(--shadow)}
.card-head{display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:7px}
.who{display:flex;align-items:center;gap:6px;min-width:0}
.brand-tag{flex:none;font-size:10px;font-weight:700;letter-spacing:.01em;color:#fff;background:var(--bc,#A2703A);padding:2px 6px;border-radius:2px;white-space:nowrap}
.line{font-family:var(--disp);font-size:17px;font-weight:700;letter-spacing:-.02em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tags{display:flex;gap:4px;flex:none}
.tag{font-family:var(--mono);font-size:9px;letter-spacing:.02em;padding:3px 6px;border:1px solid var(--line);border-radius:2px;color:var(--ink2);background:var(--paper2);white-space:nowrap}
.tag.pk{background:var(--ink);color:var(--paper);border-color:var(--ink)}
.card-main{display:flex;justify-content:space-between;align-items:flex-end;gap:8px}
.big-cap{font-family:var(--mono);font-size:8px;letter-spacing:.14em;color:var(--ink3);margin-bottom:3px;text-transform:uppercase}
.big{font-family:var(--mono);font-size:30px;font-weight:700;line-height:1;letter-spacing:-.04em}
.big small{font-family:var(--read);font-size:11px;font-weight:650;margin-left:2px;letter-spacing:-.01em}
.cfg{text-align:right;font-size:11px;color:var(--ink2);line-height:1.5;min-width:0}
.cfg b{display:block;font-family:var(--mono);font-size:12px;color:var(--ink);font-weight:600;letter-spacing:-.01em}
.cfg span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:170px}
.vs{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:9px}
.vs-box{border-radius:3px;padding:7px 8px 6px;min-width:0}
.vs-box.hot{background:var(--paper2);border:1px solid var(--line2)}
.vs-box.hot.beat{background:var(--sage-soft);border-color:var(--sage)}
.vs-box.thr{background:var(--ochre-soft);border:1px solid var(--ochre)}
.vs-k{display:block;font-family:var(--mono);font-size:8px;letter-spacing:.1em;color:var(--ink3);text-transform:uppercase}
.vs-box.hot.beat .vs-k{color:var(--sage)}
.vs-v{display:block;font-family:var(--mono);font-size:16px;font-weight:700;color:var(--ink);margin-top:1px;line-height:1.2;letter-spacing:-.02em}
.vs-box.hot.beat .vs-v{color:var(--sage)}
.vs-v.none{font-family:var(--read);font-size:11.5px;font-weight:500;color:var(--ink3);letter-spacing:-.01em}
.vs-v small{font-family:var(--read);font-size:10px;font-weight:600;letter-spacing:-.01em}
.vs-d{display:block;font-size:10px;color:var(--ink2);margin-top:1px;line-height:1.4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
details.tl{margin-top:8px;border-top:1px dashed var(--line);padding-top:7px}
details.tl summary{font-size:11px;color:var(--ink2);cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;font-weight:600}
details.tl summary::-webkit-details-marker{display:none}
details.tl summary::after{content:"＋";font-family:var(--mono);font-size:12px;color:var(--ink3);font-weight:400}
details.tl[open] summary::after{content:"－"}
.tl-list{list-style:none;margin:7px 0 0;padding:0}
.tl-list li{display:flex;gap:7px;padding:5px 0;border-bottom:1px dotted var(--line2);font-size:11px;line-height:1.45}
.tl-list li:last-child{border-bottom:0;padding-bottom:1px}
.tl-d{font-family:var(--mono);font-size:10px;color:var(--ink3);flex:none;width:32px;padding-top:1px}
.tl-b{flex:1;min-width:0}
.tl-t{display:block;color:var(--ink)}
.tl-m{display:block;color:var(--ink3);font-size:10.5px}
.tl-per{font-family:var(--mono);font-weight:700;color:var(--ochre);font-size:10.5px}
.card-foot{display:flex;flex-direction:column;gap:7px;margin-top:9px}
.shop-note{display:block;font-family:var(--mono);font-size:8.5px;letter-spacing:.04em;color:var(--ink3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cta-row{display:flex;align-items:center;gap:9px;min-width:0}
.cta-coupang{flex:1 1 auto;display:inline-flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;background:var(--ink);color:var(--paper);text-decoration:none;border-radius:3px;padding:9px 11px;font-size:12.5px;font-weight:700;letter-spacing:-.01em;line-height:1.2;white-space:nowrap}
.cta-coupang:active{transform:translateY(1px)}
.cta-coupang .arr{font-family:var(--mono);font-weight:400;flex:none}
.cta-solo{flex:1 1 auto;display:inline-flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;background:var(--ink);color:var(--paper);text-decoration:none;border-radius:3px;padding:9px 11px;font-size:12.5px;font-weight:700;letter-spacing:-.01em;line-height:1.2;white-space:nowrap}
.cta-solo:active{transform:translateY(1px)}
.cta-solo .arr{font-family:var(--mono);font-weight:400;flex:none}
.cta-enuri{flex:none;display:inline-flex;align-items:center;gap:2px;font-size:10.5px;font-weight:650;color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--line);padding-bottom:1px;white-space:nowrap}
.disclosure{margin:9px 0 0;padding:8px 10px;border:1px dashed var(--line);border-radius:3px;background:var(--paper2);font-size:10.5px;line-height:1.55;color:var(--ink2)}
.disclosure b{color:var(--ink);font-weight:650}
.empty{padding:26px 10px;text-align:center;font-size:12.5px;color:var(--ink3)}

/* ── 판독기 ── */
.sheet{background:var(--card);border:1px solid var(--line);border-radius:4px;box-shadow:var(--shadow);padding:2px 14px 15px;margin:22px 0 0}
.sheet-head{display:flex;justify-content:space-between;align-items:center;padding:12px 0 11px;border-bottom:1px solid var(--ink)}
.sheet-head h2{font-size:15px;margin:0;font-weight:700;letter-spacing:-.02em}
.sheet-head em{font-style:normal;font-family:var(--mono);font-size:8.5px;letter-spacing:.16em;color:var(--ink3);text-transform:uppercase}
.f-label{display:block;font-size:11.5px;font-weight:650;color:var(--ink2);margin:13px 0 5px}
.sel{width:100%;appearance:none;border:1px solid var(--line);background:var(--paper2);color:var(--ink);border-radius:3px;
  padding:10px 30px 10px 10px;font-size:13px;line-height:1.35;letter-spacing:-.01em;
  background-image:linear-gradient(45deg,transparent 50%,var(--ink3) 50%),linear-gradient(135deg,var(--ink3) 50%,transparent 50%);
  background-position:calc(100% - 16px) 50%,calc(100% - 11px) 50%;background-size:5px 5px,5px 5px;background-repeat:no-repeat}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.inp{width:100%;border:1px solid var(--line);background:var(--paper2);color:var(--ink);border-radius:3px;padding:11px 10px;font-size:16px;
  font-family:var(--mono);font-weight:600;letter-spacing:-.01em;outline:none;-webkit-appearance:none}
.inp::placeholder{color:var(--ink3);font-weight:400}
.inp:focus{border-color:var(--ochre);background:var(--card)}
.ex-row{display:flex;gap:5px;overflow-x:auto;padding:9px 0 1px;scrollbar-width:none}
.ex-row::-webkit-scrollbar{display:none}
.ex{flex:none;appearance:none;border:1px dashed var(--line);background:transparent;color:var(--ink2);border-radius:100px;padding:6px 10px;font-size:10.5px;cursor:pointer;white-space:nowrap}
.ex:active{transform:scale(.97)}
.btn-main{width:100%;appearance:none;border:0;background:var(--ink);color:var(--paper);border-radius:3px;padding:13px 0;font-size:14px;font-weight:700;letter-spacing:-.01em;margin-top:12px;cursor:pointer}
.btn-main:active{transform:translateY(1px)}
#calcOut{margin-top:13px}
#calcOut:empty{display:none}
.verdict{border:1px solid var(--line);border-radius:3px;padding:13px 13px 12px;background:var(--paper2)}
.verdict.v1{background:var(--sage-soft);border-color:var(--sage)}
.verdict.v2{background:var(--ochre-soft);border-color:var(--ochre)}
.verdict.v4{background:var(--rose-soft);border-color:var(--rose)}
.v-top{display:flex;justify-content:space-between;align-items:flex-end;gap:8px}
.v-per{font-family:var(--mono);font-size:34px;font-weight:700;line-height:1;letter-spacing:-.04em}
.v-per small{font-family:var(--read);font-size:12px;font-weight:650;margin-left:2px;letter-spacing:-.01em}
.v-stamp{flex:none;font-size:13px;font-weight:800;letter-spacing:-.01em;padding:5px 9px;border-radius:2px;border:1.5px solid var(--ink);background:var(--card);white-space:nowrap}
.verdict.v1 .v-stamp{background:var(--sage);border-color:var(--sage);color:#fff}
.verdict.v2 .v-stamp{background:var(--ochre);border-color:var(--ochre);color:#fff}
.verdict.v4 .v-stamp{background:var(--rose);border-color:var(--rose);color:#fff}
.v-cap{font-family:var(--mono);font-size:8px;letter-spacing:.14em;color:var(--ink3);text-transform:uppercase;margin-bottom:4px}
.v-say{margin:10px 0 0;font-size:12.5px;line-height:1.6;color:var(--ink2)}
.v-say b{color:var(--ink)}
.v-table{width:100%;border-collapse:collapse;margin-top:11px;font-size:11.5px}
.v-table th{text-align:left;font-weight:500;color:var(--ink3);padding:5px 0;border-top:1px solid var(--line);white-space:nowrap;width:96px}
.v-table td{text-align:right;padding:5px 0;border-top:1px solid var(--line);font-family:var(--mono);font-weight:600;color:var(--ink)}
.v-table td small{font-family:var(--read);font-weight:500;color:var(--ink3);font-size:10px;margin-left:3px}
.v-bar{height:4px;border-radius:2px;background:var(--line2);margin-top:10px;overflow:hidden}
.v-bar i{display:block;height:100%;background:var(--ink);border-radius:2px}

/* ── 핫딜 타임라인 ── */
.sec-head{display:flex;align-items:baseline;justify-content:space-between;margin:24px 0 0;padding-bottom:8px;border-bottom:1px solid var(--ink)}
.sec-head h2{margin:0;font-family:var(--disp);font-size:18px;font-weight:700;letter-spacing:-.025em}
.sec-head span{font-family:var(--mono);font-size:8.5px;letter-spacing:.12em;color:var(--ink3)}
.deal{display:flex;gap:9px;padding:11px 0 10px;border-bottom:1px solid var(--line2)}
.deal-d{flex:none;width:36px;font-family:var(--mono);font-size:10.5px;font-weight:700;color:var(--ochre);padding-top:1px}
.deal-b{flex:1;min-width:0}
.deal-t{font-size:12.5px;font-weight:650;line-height:1.45;color:var(--ink);letter-spacing:-.015em}
.deal-m{font-size:10.5px;color:var(--ink2);margin-top:2px;line-height:1.5}
.deal-m b{font-family:var(--mono);font-weight:700;color:var(--ink)}
.deal-note{font-size:10.5px;color:var(--ink3);margin-top:2px;line-height:1.45}
.deal-a{flex:none;align-self:flex-start;font-family:var(--mono);font-size:9px;letter-spacing:.02em;color:var(--ink2);text-decoration:none;border:1px solid var(--line);border-radius:2px;padding:3px 6px;white-space:nowrap}
.deal-per{display:inline-block;font-family:var(--mono);font-weight:700;color:var(--ochre);font-size:11px}

/* ── 안내·푸터 ── */
.howto{margin:14px 0 0;border:1px solid var(--line);border-radius:3px;background:var(--paper2);padding:10px 12px;font-size:11px;line-height:1.6;color:var(--ink2)}
.howto summary{font-weight:700;color:var(--ink);font-size:11.5px;cursor:pointer}
.howto b{color:var(--ink)}
.howto p{margin:7px 0 0}
.ad-slot-top{display:none}
.ad-card{display:block;text-decoration:none;background:#242A34;color:#F7F3EB;padding:16px 16px 14px;border-radius:3px;position:relative;overflow:hidden;margin-top:22px}
.ad-card .c-k{font-family:var(--mono);font-size:8.5px;letter-spacing:.2em;opacity:.72;margin:0 0 6px;text-transform:uppercase}
.ad-card .c-t{font-family:var(--disp);font-size:17px;line-height:1.42;margin:0 0 5px;font-weight:600;letter-spacing:-.02em}
.ad-card .c-d{font-size:11.5px;opacity:.78;margin:0;line-height:1.55}
.ad-card .c-go{display:flex;justify-content:space-between;align-items:center;margin-top:11px;font-family:var(--mono);font-size:10px;letter-spacing:.05em;opacity:.92}
.foot{margin:20px 0 0;font-size:10.5px;line-height:1.7;color:var(--ink3)}
.foot b{color:var(--ink2);font-weight:650}
.foot .brand{margin-top:12px;font-family:var(--mono);font-size:9px;letter-spacing:.16em;text-transform:uppercase}
.toast{position:fixed;left:50%;bottom:calc(22px + env(safe-area-inset-bottom));transform:translate(-50%,6px);max-width:86vw;padding:10px 16px;border-radius:999px;background:#1b1b1e;color:#f7f5ef;border:1px solid rgba(255,255,255,.16);box-shadow:0 10px 28px rgba(0,0,0,.28);font-size:12px;line-height:1.4;text-align:center;opacity:0;pointer-events:none;transition:opacity .2s ease,transform .2s ease;z-index:9999}
.toast.is-on{opacity:1;transform:translate(-50%,0)}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
@media (min-width:430px){
  h1{font-size:31px}
  .card{padding:14px 15px 12px}
}
</style>
</head>
<body>
<div class="wrap">
  <div class="topline"><span><i class="dot"></i>OOHAH CHAOS · 육아 살림 도구</span><span><b id="updTop">__UPDATED__</b> 기준</span></div>
  <div class="rule"></div>
  <h1>기저귀 <span class="hl">장당 최저가</span><br>핫딜 추적기</h1>
  <p class="lede"><b>__NBRANDS__개 브랜드 · __NSKUS__개 상품</b>의 __PRICEASOF__ 확인 최저가(장당 · 에누리·다나와)와 최근 30일 핫딜을 한 화면에. 내가 본 딜이 쟁여템인지도 10초면 판독해요.</p>
  <p class="asof" id="priceAsOf">기준 단가 마지막 확인일: <b>__PRICEASOF__</b> (핫딜은 매일 갱신)</p>
  <p class="disclosure" id="coupangNotice"><b>쿠팡 파트너스 고지</b> · 이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>

  <div class="ad-slot ad-slot-top" aria-hidden="true"><!-- AdSense / AdFit 태그 자리 --></div>

  <div class="panel">
    <div class="row-scroll" id="brandRow" role="group" aria-label="브랜드 필터"></div>
    <div class="seg" id="formToggle" role="group" aria-label="밴드·팬티 필터"></div>
    <div class="row-scroll" id="stageRow" role="group" aria-label="단계 필터"></div>
    <p class="stage-note" id="stageNote" role="status" aria-live="polite" hidden></p>
  </div>
  <div class="count-line"><span id="countTxt">불러오는 중</span>
    <span class="sort-seg" id="sortSeg" role="group" aria-label="정렬">
      <button type="button" data-sort="per" aria-pressed="true">장당순</button>
      <button type="button" data-sort="hot" aria-pressed="false">핫딜순</button>
    </span>
  </div>

  <section id="cards" aria-label="브랜드·단계별 장당 최저가 카드"></section>
  <button class="btn-more" id="moreBtn" type="button" style="display:none">더 보기</button>

  <section class="sheet" id="calc" aria-labelledby="calcH">
    <div class="sheet-head"><h2 id="calcH">내 딜 장당 판독기</h2><em>10-sec check</em></div>
    <label class="f-label" for="skuSel">브랜드 · 라인 · 단계</label>
    <select class="sel" id="skuSel" aria-label="브랜드·라인·단계 선택"></select>
    <div class="grid2" style="margin-top:10px">
      <div><label class="f-label" for="amtIn" style="margin-top:0">결제금액 (원)</label><input class="inp" id="amtIn" type="number" inputmode="numeric" min="0" step="100" placeholder="예) 29164"></div>
      <div><label class="f-label" for="cntIn" style="margin-top:0">총 매수 (매)</label><input class="inp" id="cntIn" type="number" inputmode="numeric" min="0" step="1" placeholder="예) 80"></div>
    </div>
    <div class="ex-row" id="exRow" aria-label="예시 채우기"></div>
    <button class="btn-main" id="calcBtn" type="button">이 딜, 쟁여템인가 판독하기 →</button>
    <div id="calcOut" aria-live="polite"></div>
  </section>

  <div class="sec-head"><h2>최근 30일 기저귀 핫딜 타임라인</h2><span id="dealCount">__NDEALS__건</span></div>
  <section id="deals" aria-label="최근 핫딜 타임라인"></section>

  <details class="howto">
    <summary>숫자 읽는 법 · 쟁여템 기준가 계산 공식</summary>
    <p><b>최저가(장당)</b> = __PRICEASOF__ 에누리 가격비교·다나와에서 확인된 가장 싼 구성의 장당 가격(배송비 포함, 카드 청구할인·쿠폰 별도). 에누리 카탈로그에 없는 라인·단계는 다나와 검색 최저가(판매처 링크)나 확인된 직판 최저가로 채웠고, 카드에 <b>에누리 최저가</b>·<b>다나와 최저가</b>처럼 출처를 표시했어요. 카드할인·쿠폰을 적용하면 더 내려갈 수 있어요.</p>
    <p><b>최근 핫딜 최저</b> = __DEALRANGE__ 지름알림·뽐뿌·베이비핫딜·쿠팡 등에서 실제로 확인된 게시물 중 같은 라인·형태·단계(성별이 적힌 상품은 같은 성별)의 장당 최저가. <b>지금 살 수 있는 가격이 아니라 지난 딜 기록</b>이고, 매수 표기가 없는 딜은 장당 비교에서 빼고 타임라인에만 담았어요.</p>
    <p><b>쟁여템 기준가</b> = (최저가 vs 최근 핫딜 최저 중 낮은 값) × 0.95, 10원 단위 내림. 이 가격 이하면 “무조건 구매” 구간이에요.</p>
    <p><b>판독 4단계</b> = 역대급 쟁여템(기준가 이하) / 괜찮은 핫딜(최저 기록 이하) / 최저가 수준(최저가 +5% 이내) / 비쌈·패스.</p>
    <p>핫딜은 카드할인·쿠폰·선착순·타겟쿠폰 여부에 따라 변동·조기 종료될 수 있어요. 결제 전 판매처에서 매수·구성·가격을 꼭 다시 확인하세요.</p>
  </details>

  <a class="ad-card" href="https://link.inpock.co.kr/oohah_chaos" target="_blank" rel="noopener nofollow sponsored">
    <p class="c-k">OOHAH CHAOS PICK</p>
    <p class="c-t">우아한카오스가 모은 생활 큐레이션 링크</p>
    <p class="c-d">육아 살림 도구·여행·맛집·절세 계산기를 한곳에 모아 두었어요.</p>
    <div class="c-go"><span>구경하기</span><span>→</span></div>
  </a>
  <div class="ad-slot ad-slot-bottom" aria-hidden="true"><!-- AdSense / AdFit 태그 자리 --></div>

  <div class="foot">
    <b>데이터 기준일</b> · __UPDATED__ (기준 단가 마지막 확인일 __PRICEASOF__, 상품 카드마다 확인일 표시). 온라인 최저가는 에누리 가격비교·다나와 조회값(일부 직판 확인분 포함), 핫딜은 __DEALRANGE__ 게시·확인분만 담았어요. 확인되지 않은 날짜·가격은 넣지 않았어요. 가격은 매일 바뀌니 결제 전 꼭 확인하세요.<br><br>
    <b>주의</b> · 핫딜은 카드할인·쿠폰·선착순·타겟쿠폰 여부에 따라 변동될 수 있어요. 단계·매수·구성이 다르면 장당 비교가 달라져요.<br><br>
    <b>쿠팡 파트너스 고지</b> · 이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 카드의 최저가는 에누리 가격비교·다나와 조회값이고, <b>쿠팡에서 이 브랜드 보기</b> 버튼은 브랜드별 대표 상품·브랜드 페이지(쿠팡 파트너스)로 연결돼요. 카드에 적힌 단계·매수와 정확히 같은 상품이 아닐 수 있어요. 실제 판매가·재고·구성은 판매처에서 확인하세요.<br><br>
    <span class="brand">우아한카오스 · OOHAH CHAOS</span><br>
    oohah-diaper.pages.dev
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
(function(){
  "use strict";
  var DATA = __DATA__;
  var $ = function(id){ return document.getElementById(id); };
  var STORE = "oohah_diaper_v1";
  var SITE = "https://oohah-diaper.pages.dev";

  var BRAND_COLOR = {
    "하기스":"#3F6C8F","팸퍼스":"#C07A3E","보솜이":"#5E8A72","페넬로페":"#9A5D7A",
    "리베로":"#3F7C7B","네이처러브메레":"#8A7B4F","나비잠":"#666CA0",
    "킨도":"#3D7A8A","모모래빗":"#C05C7A",
    "마미포코":"#8C5C9E","슈퍼대디":"#B2504E","군(GOO.N)":"#4C7A5A","오로라":"#5271A3"
  };
  var SIZE = {2:"소형",3:"중형",4:"대형",5:"특대형",6:"점보형"};
  var STAGE_CHIPS = ["전체","1","2","3","4","5","6"];
  var FORM_CHIPS = ["전체","밴드","팬티"];

  var state = { brand:"전체", form:"전체", stage:"전체", sort:"per" };
  var PAGE = 12;
  var shownLimit = PAGE;
  var lastCalc = null;

  function esc(s){ return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
  function won(n){ return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }
  function md(d){ return d ? d.slice(5).replace("-", ".") : ""; }
  function toNum(v){ var n = parseFloat(String(v == null ? "" : v).replace(/[^\d.]/g, "")); return isNaN(n) ? 0 : n; }

  function toast(msg){
    var t = $("toast"); if (!t) return;
    t.textContent = msg; t.classList.add("is-on");
    clearTimeout(toast._t); toast._t = setTimeout(function(){ t.classList.remove("is-on"); }, 2200);
  }

  // ── 수익화 링크 ─────────────────────────────────────────────────────
  // 카드 하단 CTA: 쿠팡 파트너스 브랜드 링크(13개 브랜드 전부) + 에누리 가격비교 최저가 원문.
  var COUPANG = __COUPANG__;
  function shopUrl(sku){ return sku.link; }
  function coupangUrl(brand){
    if (COUPANG[brand]) return COUPANG[brand];
    var k = String(brand || "").replace(/\(.*\)/, "").trim();
    return COUPANG[k] || "";
  }

  // ── 필터 칩 ────────────────────────────────────────────────────────
  // 브랜드·형태 조합에 상품이 있는 단계/형태만 활성화하고, 없는 단계는 안내 문구로 알린다.
  function formAvailable(brand, form){
    for (var i = 0; i < DATA.skus.length; i++){
      var s = DATA.skus[i];
      if (brand !== "전체" && s.brand !== brand) continue;
      if (s.form === form) return true;
    }
    return false;
  }
  function stageCounts(brand, form){
    var c = {};
    for (var i = 0; i < DATA.skus.length; i++){
      var s = DATA.skus[i];
      if (brand !== "전체" && s.brand !== brand) continue;
      if (form !== "전체" && s.form !== form) continue;
      c[s.stage] = (c[s.stage] || 0) + 1;
    }
    return c;
  }
  function missingStages(brand, form){
    var c = stageCounts(brand, form), miss = [];
    for (var i = 1; i <= 6; i++) if (!c[i]) miss.push(String(i));
    return miss;
  }
  // 받침 유무로 조사 선택 (군(GOO.N) → N[엔] 받침 있음)
  function hasBatchim(word){
    var t = String(word || "").replace(/[\)\]\s]+$/, "");
    var ch = t.charAt(t.length - 1), code = ch.charCodeAt(0);
    if (code >= 0xAC00 && code <= 0xD7A3) return (code - 0xAC00) % 28 !== 0;
    if (code >= 0x3131 && code <= 0x318E) return [0,1,3,6,7,8,11,14,16,17,18].indexOf(code - 0x3131) >= 0;
    return /[LMNRlmr013678]/.test(ch);
  }
  // 브랜드·형태가 바뀌면 그 조합에 상품이 없는 형태·단계 선택을 전체로 되돌린다.
  function normalizeState(silent){
    var changed = false;
    if (state.brand !== "전체" && DATA.brands.indexOf(state.brand) < 0){ state.brand = "전체"; changed = true; }
    if (state.form !== "전체" && !formAvailable(state.brand, state.form)){
      state.form = "전체"; changed = true;
    }
    if (state.stage !== "전체" && !stageCounts(state.brand, state.form)[state.stage]){
      state.stage = "전체"; changed = true;
    }
    if (changed && !silent) toast("선택한 조건에 상품이 없어 전체로 돌아왔어요");
    return changed;
  }
  function renderStageNote(){
    var el = $("stageNote"); if (!el) return;
    var miss = missingStages(state.brand, state.form);
    if (!miss.length){ el.hidden = true; el.innerHTML = ""; return; }
    var head;
    if (state.brand === "전체"){
      head = (state.form === "전체" ? "전체 상품" : state.form + "형") + "에는 ";
    } else if (state.form === "전체"){
      head = esc(state.brand) + (hasBatchim(state.brand) ? "은 " : "는 ");
    } else {
      head = esc(state.brand) + " " + state.form + "형은 ";
    }
    el.innerHTML = "<span>" + head + "현재 등록된 <b>" + esc(miss.join("·")) + "단계</b> 상품이 없어요</span>";
    el.hidden = false;
  }
  function buildFilters(){
    var bHtml = '<button class="chip" data-brand="전체" aria-pressed="' + (state.brand === "전체") + '" type="button">전체</button>';
    DATA.brands.forEach(function(b){
      bHtml += '<button class="chip" data-brand="' + esc(b) + '" style="--bc:' + (BRAND_COLOR[b] || "#A2703A") + '" aria-pressed="' + (state.brand === b) + '" type="button"><i class="bd"></i>' + esc(b) + '</button>';
    });
    $("brandRow").innerHTML = bHtml;

    var fHtml = "";
    FORM_CHIPS.forEach(function(f){
      var off = f !== "전체" && !formAvailable(state.brand, f);
      fHtml += '<button data-form="' + f + '" aria-pressed="' + (state.form === f) + '"' +
        (off ? ' disabled aria-disabled="true" title="등록된 ' + esc(state.brand) + ' ' + f + '형 상품이 없어요"' : '') +
        ' type="button">' + f + '</button>';
    });
    $("formToggle").innerHTML = fHtml;

    var sc = stageCounts(state.brand, state.form);
    var sHtml = '<button class="chip" data-stage="전체" aria-pressed="' + (state.stage === "전체") + '" type="button">전체 단계</button>';
    STAGE_CHIPS.slice(1).forEach(function(s){
      var lab = s === "6" ? "6단계·점보" : (s === "1" ? "1단계·신생아" : s + "단계");
      var off = !sc[s];
      sHtml += '<button class="chip" data-stage="' + s + '" aria-pressed="' + (state.stage === s) + '"' +
        (off ? ' disabled aria-disabled="true"' : '') + ' type="button">' + lab + '</button>';
    });
    $("stageRow").innerHTML = sHtml;
    if (state.stage === "전체") $("stageRow").scrollLeft = 0;

    renderStageNote();
  }

  function pct(a, b){ return Math.round(a / b * 100); }

  // ── 카드 ───────────────────────────────────────────────────────────
  function lineDeals(sku){
    var arr = DATA.deals.filter(function(d){
      return d.brand === sku.brand && d.line === sku.line;
    });
    // 같은 단계 딜 → 단계 무관 딜 → 다른 단계 딜 순, 각 묶음 안에서는 최신순
    function rank(d){ return d.stage === sku.stage ? 0 : (d.stage == null ? 1 : 2); }
    arr.sort(function(a, b){
      if (rank(a) !== rank(b)) return rank(a) - rank(b);
      return a.date < b.date ? 1 : (a.date > b.date ? -1 : 0);
    });
    return arr;
  }

  function dealText(d){
    var p = won(d.price) + "원";
    if (d.count) p += " · " + d.count + "매";
    if (d.per) p += " → <b>" + d.per + "원/매</b>";
    return p;
  }

  function cardHtml(sku){
    var bc = BRAND_COLOR[sku.brand] || "#A2703A";
    var cp = coupangUrl(sku.brand);
    var isPants = sku.form === "팬티";
    var stageTag = sku.stage + "단계" + (sku.stage === 6 ? " 점보" : (sku.stage === 1 ? " 신생아" : ""));
    var genre = sku.gender === "공용" ? "공용" : (sku.gender + " 기준");
    var wt = sku.weight ? " · " + esc(sku.weight) : " · 무게 정보 없음";

    var hotBox;
    if (sku.hot){
      var beat = sku.hot < sku.per;
      hotBox = '<div class="vs-box hot' + (beat ? " beat" : "") + '">' +
        '<span class="vs-k">최근 핫딜 최저' + (beat ? " · 최저가보다 쌌음" : "") + '</span>' +
        '<span class="vs-v">' + sku.hot + '원<small>/매</small></span>' +
        '<span class="vs-d">' + md(sku.hotDate) + " · " + esc(sku.hotSrc) + " · " + esc(sku.hotVia) + '</span>' +
        '</div>';
    } else {
      hotBox = '<div class="vs-box hot">' +
        '<span class="vs-k">최근 핫딜 최저</span>' +
        '<span class="vs-v none">최근 30일 기록 없음</span>' +
        '<span class="vs-d">' + (sku.dealCount ? "라인 핫딜 " + sku.dealCount + "건은 아래 타임라인" : "확인된 핫딜 게시물 없음") + '</span>' +
        '</div>';
    }

    var dl = lineDeals(sku);
    var tl = "";
    if (dl.length){
      var items = dl.slice(0, 5).map(function(d){
        return '<li><span class="tl-d">' + md(d.date) + '</span><span class="tl-b">' +
          '<span class="tl-t">' + esc(d.title) + '</span>' +
          '<span class="tl-m">' + esc(d.src) + " · " + esc(d.via) + " · " + dealText(d) +
          (d.note ? " · " + esc(d.note) : "") + '</span></span></li>';
      }).join("");
      tl = '<details class="tl"><summary><span>최근 핫딜 타임라인 ' + dl.length + '건</span></summary><ul class="tl-list">' + items + '</ul></details>';
    }

    var srcCap = sku.source === "danawa" ? "다나와 최저가" : (sku.source === "enuri" ? "에누리 최저가" : "최저가 확인");
    return '<article class="card" data-sku="' + sku.id + '">' +
      '<div class="card-head">' +
        '<div class="who"><span class="brand-tag" style="--bc:' + bc + '">' + esc(sku.brand) + '</span><span class="line">' + esc(sku.line) + '</span></div>' +
        '<div class="tags"><span class="tag' + (isPants ? " pk" : "") + '">' + sku.form + '</span><span class="tag">' + stageTag + '</span></div>' +
      '</div>' +
      '<div class="card-main">' +
        '<div><div class="big-cap">' + srcCap + ' · 장당</div><div class="big">' + won(sku.per) + '<small>원/매</small></div></div>' +
        '<div class="cfg"><b>' + sku.count + '매 · ' + won(sku.price) + '원</b><span>' + esc(sku.opt) + ' 구성 · ' + genre + wt + '</span><span>' + (sku.checkedOn ? sku.checkedOn.replace(/-/g, ".") : DATA.updated) + ' 확인</span></div>' +
      '</div>' +
      '<div class="vs">' + hotBox +
        '<div class="vs-box thr"><span class="vs-k">쟁여템 기준가</span><span class="vs-v">' + won(sku.thr) + '원<small> 이하</small></span><span class="vs-d">이 가격 이하면 무조건 구매</span></div>' +
      '</div>' +
      tl +
      '<div class="card-foot"><span class="shop-note" title="' + esc(sku.modelName) + '">' + esc(sku.modelName) + '</span>' +
        '<div class="cta-row">' +
          (cp
            ? '<a class="cta-coupang" data-shop="coupang" data-cbrand="' + esc(sku.brand) + '" href="' + esc(cp) + '" target="_blank" rel="noopener noreferrer"><span>쿠팡에서 이 브랜드 보기</span><span class="arr">→</span></a>' +
              '<a class="cta-enuri" data-shop="' + esc(sku.source || "enuri") + '" href="' + esc(shopUrl(sku)) + '" target="_blank" rel="noopener nofollow sponsored">최저가 비교 →</a>'
            : '<a class="cta-solo" data-shop="' + esc(sku.source || "enuri") + '" href="' + esc(shopUrl(sku)) + '" target="_blank" rel="noopener nofollow sponsored"><span>최저가 비교</span><span class="arr">→</span></a>') +
        '</div></div>' +
      '</article>';
  }

  function renderCards(){
    var list = DATA.skus.filter(function(s){
      if (state.brand !== "전체" && s.brand !== state.brand) return false;
      if (state.form !== "전체" && s.form !== state.form) return false;
      if (state.stage !== "전체" && String(s.stage) !== state.stage) return false;
      return true;
    });
    if (state.sort === "hot"){
      // 핫딜이 최저가를 이긴 라인 → 핫딜 기록 있는 라인 → 나머지, 각 묶음 안 장당 낮은 순
      function rank(s){ return s.hot ? (s.hot < s.per ? 0 : 1) : 2; }
      list.sort(function(a, b){
        if (rank(a) !== rank(b)) return rank(a) - rank(b);
        return a.per - b.per;
      });
    } else {
      list.sort(function(a, b){ return a.per - b.per; });
    }
    var hotN = list.filter(function(s){ return s.hot; }).length;
    $("countTxt").innerHTML = "<b>" + list.length + "</b>개 상품 · 핫딜 " + hotN;
    var shown = list.slice(0, shownLimit);
    $("cards").innerHTML = shown.length ? shown.map(cardHtml).join("") :
      '<div class="empty">조건에 맞는 상품이 없어요.<br>브랜드·형태·단계 필터를 바꿔 보세요.</div>';
    var more = $("moreBtn");
    if (list.length > shownLimit){
      more.style.display = "block";
      more.textContent = "더 보기 · 남은 " + (list.length - shownLimit) + "개";
    } else {
      more.style.display = "none";
    }
    Array.prototype.forEach.call(document.querySelectorAll("#sortSeg button"), function(b){
      b.setAttribute("aria-pressed", b.getAttribute("data-sort") === state.sort ? "true" : "false");
    });
  }

  // ── 핫딜 타임라인 ──────────────────────────────────────────────────
  function renderDeals(){
    var list = DATA.deals.filter(function(d){
      return state.brand === "전체" || d.brand === state.brand;
    });
    list.sort(function(a, b){ return a.date < b.date ? 1 : (a.date > b.date ? -1 : 0); });
    $("dealCount").textContent = list.length + "건";
    $("deals").innerHTML = list.map(function(d){
      var meta = esc(d.src) + (d.via ? " · " + esc(d.via) : "") + " · <b>" + won(d.price) + "원</b>" +
        (d.count ? " / " + d.count + "매" : "") + (d.per ? ' <span class="deal-per">' + d.per + "원/매</span>" : "");
      var tags = [d.brand, d.line, d.form, d.stage ? d.stage + "단계" : null].filter(Boolean).join(" · ");
      return '<div class="deal">' +
        '<div class="deal-d">' + md(d.date) + '</div>' +
        '<div class="deal-b"><div class="deal-t">' + esc(d.title) + '</div>' +
        '<div class="deal-m">' + meta + '</div>' +
        '<div class="deal-note">' + esc(tags) + (d.note ? " · " + esc(d.note) : "") + '</div></div>' +
        '<a class="deal-a" href="' + esc(d.url) + '" target="_blank" rel="noopener nofollow sponsored">원문</a>' +
        '</div>';
    }).join("");
  }

  // ── 판독기 ─────────────────────────────────────────────────────────
  function buildSelect(){
    var html = "";
    DATA.brands.forEach(function(b){
      var items = DATA.skus.filter(function(s){ return s.brand === b; });
      if (!items.length) return;
      html += '<optgroup label="' + esc(b) + '">';
      items.forEach(function(s){
        html += '<option value="' + s.id + '">' + esc(s.line) + " " + s.form + " " + s.stage + "단계 · " + won(s.per) + "원/매 (" + s.count + "매 " + won(s.price) + "원)</option>";
      });
      html += '</optgroup>';
    });
    $("skuSel").innerHTML = html;
  }

  function byId(id){ for (var i = 0; i < DATA.skus.length; i++) if (DATA.skus[i].id === id) return DATA.skus[i]; return null; }

  function verdictOf(per, sku){
    var target = sku.hot ? Math.min(sku.per, sku.hot) : sku.per;
    if (per <= sku.thr) return { cls: "v1", stamp: "역대급 쟁여템", msg: "쟁여템 기준가 <b>" + won(sku.thr) + "원 이하</b>를 통과했어요. 이 가격이면 바로 쟁이세요." };
    if (per <= target) return { cls: "v2", stamp: "괜찮은 핫딜", msg: "최근 최저 기록(<b>" + won(target) + "원/매</b>) 이하예요. 필요하면 담아도 좋은 가격이에요." };
    if (per <= sku.per * 1.05) return { cls: "v3", stamp: "최저가 수준", msg: "지금 최저가(<b>" + won(sku.per) + "원/매</b>)와 비슷해요. 급하지 않으면 다음 핫딜을 기다려도 돼요." };
    return { cls: "v4", stamp: "비쌈 · 패스", msg: "최저가 <b>" + won(sku.per) + "원/매</b>보다 비싸요. 다른 구성·다른 단계를 찾아보세요." };
  }

  function renderCalc(){
    var sku = byId($("skuSel").value);
    var amt = toNum($("amtIn").value), cnt = toNum($("cntIn").value);
    var box = $("calcOut");
    if (!sku){ box.innerHTML = ""; return; }
    if (!amt || !cnt){
      box.innerHTML = '<div class="verdict"><div class="v-cap">이 라인의 기준</div>' +
        '<div class="v-per">' + won(sku.per) + '<small>원/매</small></div>' +
        '<p class="v-say">최저가 <b>' + sku.count + '매 ' + won(sku.price) + '원</b>' +
        (sku.hot ? ' · 최근 핫딜 최저 <b>' + won(sku.hot) + '원/매</b> (' + md(sku.hotDate) + ' ' + esc(sku.hotSrc) + ')' : ' · 최근 30일 핫딜 기록 없음') +
        ' · 쟁여템 기준가 <b>' + won(sku.thr) + '원 이하</b>. 결제금액과 총 매수를 넣어 보세요.</p></div>';
      return;
    }
    var per = Math.round(amt / cnt);
    var v = verdictOf(per, sku);
    var target = sku.hot ? Math.min(sku.per, sku.hot) : sku.per;
    var rows = "";
    rows += '<tr><th>내 딜 장당가</th><td>' + won(per) + '원/매<small>' + won(amt) + "원 ÷ " + won(cnt) + "매</small></td></tr>";
    rows += '<tr><th>최저가</th><td>' + won(sku.per) + '원/매<small>' + sku.count + "매 " + won(sku.price) + "원</small></td></tr>";
    rows += '<tr><th>최근 핫딜 최저</th><td>' + (sku.hot ? won(sku.hot) + '원/매<small>' + md(sku.hotDate) + " " + esc(sku.hotSrc) + "</small>" : "기록 없음<small>30일 내</small>") + '</td></tr>';
    rows += '<tr><th>쟁여템 기준가</th><td>' + won(sku.thr) + '원 이하<small>무조건 구매선</small></td></tr>';
    var barW = Math.max(4, Math.min(100, Math.round(target / per * 100)));
    box.innerHTML = '<div class="verdict ' + v.cls + '">' +
      '<div class="v-cap">' + esc(sku.brand) + " " + esc(sku.line) + " " + sku.form + " " + sku.stage + "단계 기준</div>" +
      '<div class="v-top"><div class="v-per">' + won(per) + '<small>원/매</small></div><div class="v-stamp">' + v.stamp + '</div></div>' +
      '<div class="v-bar"><i style="width:' + barW + '%"></i></div>' +
      '<p class="v-say">' + v.msg + ' <span style="color:var(--ink3)">' + (per === target ? "기준선과 같음" : ("기준선 대비 " + (per < target ? (won(target - per) + "원 저렴") : (won(per - target) + "원 비쌈")))) + '</span></p>' +
      '<table class="v-table"><tbody>' + rows + '</tbody></table>' +
      '</div>';
    lastCalc = { id: sku.id, amt: amt, cnt: cnt };
    save();
  }

  function fillExample(i){
    var ex = [["메가드라이 팬티 6단계", 29164, 80], ["매직컴포트 팬티 4단계", 94947, 276], ["터치오브네이처 팬티 5단계", 55240, 120]];
    var e = ex[i]; if (!e) return;
    var hit = DATA.skus.filter(function(s){ return (s.line + " " + s.form + " " + s.stage + "단계") === e[0]; })[0];
    if (hit) $("skuSel").value = hit.id;
    $("amtIn").value = e[1]; $("cntIn").value = e[2];
    renderCalc();
  }

  // ── 저장/복원 ──────────────────────────────────────────────────────
  function save(){
    try {
      localStorage.setItem(STORE, JSON.stringify({ state: state, calc: lastCalc, sel: $("skuSel").value, amt: $("amtIn").value, cnt: $("cntIn").value }));
    } catch (e) {}
  }
  function restore(){
    try {
      var raw = localStorage.getItem(STORE); if (!raw) return;
      var o = JSON.parse(raw);
      if (o.state){
        if (o.state.brand) state.brand = o.state.brand;
        if (o.state.form) state.form = o.state.form;
        if (o.state.stage) state.stage = o.state.stage;
        if (o.state.sort === "hot" || o.state.sort === "per") state.sort = o.state.sort;
      }
      if (o.sel && byId(o.sel)) $("skuSel").value = o.sel;
      if (o.amt) $("amtIn").value = o.amt;
      if (o.cnt) $("cntIn").value = o.cnt;
      lastCalc = o.calc || null;
    } catch (e) {}
  }

  function applyFilterChange(){
    shownLimit = PAGE;
    normalizeState(false);
    buildFilters(); renderCards(); renderDeals(); save();
  }

  // ── 이벤트 ─────────────────────────────────────────────────────────
  function bind(){
    $("brandRow").addEventListener("click", function(e){
      var b = e.target.closest ? e.target.closest("[data-brand]") : null; if (!b || b.disabled) return;
      state.brand = b.getAttribute("data-brand"); applyFilterChange();
    });
    $("formToggle").addEventListener("click", function(e){
      var b = e.target.closest ? e.target.closest("[data-form]") : null; if (!b || b.disabled) return;
      state.form = b.getAttribute("data-form"); applyFilterChange();
    });
    $("stageRow").addEventListener("click", function(e){
      var b = e.target.closest ? e.target.closest("[data-stage]") : null; if (!b || b.disabled) return;
      state.stage = b.getAttribute("data-stage"); shownLimit = PAGE; buildFilters(); renderCards(); save();
    });
    $("sortSeg").addEventListener("click", function(e){
      var b = e.target.closest ? e.target.closest("[data-sort]") : null; if (!b) return;
      state.sort = b.getAttribute("data-sort"); shownLimit = PAGE; renderCards(); save();
    });
    $("moreBtn").addEventListener("click", function(){
      shownLimit += PAGE; renderCards();
    });
    $("calcBtn").addEventListener("click", function(){ renderCalc(); save(); });
    $("skuSel").addEventListener("change", function(){ lastCalc = null; renderCalc(); save(); });
    $("amtIn").addEventListener("input", function(){ renderCalc(); });
    $("cntIn").addEventListener("input", function(){ renderCalc(); });
    $("exRow").addEventListener("click", function(e){
      var b = e.target.closest ? e.target.closest("[data-ex]") : null; if (!b) return;
      fillExample(parseInt(b.getAttribute("data-ex"), 10));
      toast("예시를 채웠어요");
    });
  }

  function boot(){
    $("updTop").textContent = DATA.updated;
    buildFilters(); buildSelect(); bind(); restore();
    // restore 후 필터 UI 다시 반영 (저장된 조건이 지금 데이터에 없으면 전체로 정리)
    normalizeState(true);
    buildFilters(); renderCards(); renderDeals(); renderCalc();
    $("exRow").innerHTML = '<button class="ex" type="button" data-ex="0">보솜이 메가드라이 6단계 · 80매 29,164원</button>' +
      '<button class="ex" type="button" data-ex="1">하기스 매직컴포트 4단계 · 276매 94,947원</button>' +
      '<button class="ex" type="button" data-ex="2">팸퍼스 터치 5단계 · 120매 55,240원</button>';
  }
  boot();
})();
</script>
</body>
</html>
'''

def _dot(d):
    return d.replace("-", ".") if d else ""


def _deal_range(data):
    r = data.get("deal_range") or {}
    a, b = r.get("from"), r.get("to")
    if not (a and b):
        ds = sorted(x["date"] for x in data["deals"] if x.get("date"))
        if not ds:
            return "최근 30일"
        a, b = ds[0], ds[-1]
    return "%s~%s" % (_dot(a), b[5:7] + "." + b[8:10])


DEALRANGE = _deal_range(DATA)
html = HTML.replace("__COUPANG__", COUPANG_JS)
html = html.replace("__DATA__", DATA_JS)
html = html.replace("__UPDATED__", DATA["updated"])
html = html.replace("__PRICEASOF__", DATA.get("priceAsOf") or DATA["updated"])
html = html.replace("__DEALRANGE__", DEALRANGE)
html = html.replace("__NBRANDS__", str(len(DATA["brands"])))
html = html.replace("__NSKUS__", str(len(DATA["skus"])))
html = html.replace("__NDEALS__", str(len(DATA["deals"])))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("wrote", OUT, len(html), "bytes", "| updated", DATA["updated"], "| deals", len(DATA["deals"]), "|", DEALRANGE)
