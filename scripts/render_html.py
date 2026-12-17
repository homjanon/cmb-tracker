#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTML 渲染：值班台（index.html）+ 历史趋势（history.html）。

2026-12-12 改版：index.html 换成「值班台」设计——
 · 深浅双主题跟随系统，可用右下角三态开关覆盖（?theme= > localStorage > auto）
 · bento：排名 1 焦点大卡 → 排名 2/3 横排宽卡 → 排名 4/5/6 并排
 · 每只银行一条「近 30 个交易日股价」曲线（数据来自 history.jsonl 的 price，不是总分）
 · 雪球改成一人一块（名字 → 概括 → 仓位/盈利 → 提及表 → 折叠画像），见 xq_combo_block.py
 · 长文（口径、方法论、免责）收进页面底部折叠

history.html 仍是旧的 Chart.js 版（本次未改版）。
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from my_holdings_block import my_holdings_css, my_holdings_html, my_holdings_js
from xq_combo_block import XQ_COMBO_CSS, XQ_COMBO_HTML, XQ_COMBO_JS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "history.jsonl")

SIGNAL_CN = {
    "STRONG_BUY": ("强烈买入", "buy"),
    "BUY": ("买入", "buy"),
    "HOLD": ("持有", ""),
    "REDUCE": ("减配", "cut"),
    "UNKNOWN": ("未知", ""),
}

DIM_NAMES = ["资产质量", "负债结构", "中间业务", "资本实力", "管理层"]
DIM_KEYS = ["asset_quality", "liability", "intermediary", "capital", "management"]

SPARK_DAYS = 30


# ---------------------------------------------------------------- 工具
def _price_series(days=SPARK_DAYS):
    """从 history.jsonl 取每只银行最近 N 个交易日的收盘价。{code: [price, ...]}"""
    out = {}
    if not os.path.exists(HISTORY):
        return out
    tail = []
    with open(HISTORY, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                tail.append(json.loads(line))
    for e in tail[-days:]:
        for b in e.get("banks", []):
            if b.get("price"):
                out.setdefault(b["code"], []).append(round(float(b["price"]), 2))
    return out


def _spark(prices, w, h):
    """近 N 日股价走势微图。涨红跌绿（A 股口径，末值 vs 首值）。"""
    if not prices or len(prices) < 2:
        return ""
    mn, mx = min(prices), max(prices)
    rng = (mx - mn) or 1
    pts = []
    n = len(prices)
    for i, v in enumerate(prices):
        x = (i / (n - 1)) * (w - 2) + 1
        y = h - 2 - ((v - mn) / rng) * (h - 4)
        pts.append("%.1f %.1f" % (x, y))
    diff = prices[-1] - prices[0]
    if abs(diff) < 0.005:
        color = "var(--t3)"          # 持平：中性灰（2026-12-12 用户定）
    elif diff > 0:
        color = "var(--acc)"         # 涨：红（A 股口径）
    else:
        color = "var(--green)"       # 跌：绿
    lx, ly = pts[-1].split()
    return (
        '<svg width="%d" height="%d" viewBox="0 0 %d %d" aria-hidden="true">'
        '<path d="M%s" fill="none" stroke="%s" stroke-width="1.3"/>'
        '<circle cx="%s" cy="%s" r="2" fill="%s"/></svg>'
        % (w, h, w, h, " L".join(pts), color, lx, ly, color)
    )


def _zone(price, zl, zh):
    """买入区间状态与位置。返回 (status, cls, pos_pct, lo_seg, hi_seg)。"""
    if zl is None or zh is None or price is None:
        return ("—", "", None, None, None)
    lo, hi = zl * 0.94, zh * 1.06
    span = (hi - lo) or 1
    pos = max(0.0, min(1.0, (price - lo) / span)) * 100
    zlp = ((zl - lo) / span) * 100
    zhp = ((zh - lo) / span) * 100
    if price < zl:
        return ("低于强买线", "cheap", pos, zlp, zhp)
    if price <= zh:
        return ("区间内", "", pos, zlp, zhp)
    return ("高于区间", "out", pos, zlp, zhp)


def _chip(sig):
    cn, cls = SIGNAL_CN.get(sig, ("未知", ""))
    return '<span class="chip %s">%s</span>' % (cls, cn)


def _num(v, d=2, suffix=""):
    return ("—" if v in (None, "") else ("%." + str(d) + "f%s") % (float(v), suffix))


# ---------------------------------------------------------------- 样式
BASE_CSS = """
:root{
  --bg:#0C0D0F;--panel:#141619;--line:#24272B;--line2:#1C1F23;
  --t1:#E8E6E3;--t2:#9AA0A6;--t3:#7F868E;
  --acc:#D23B2E;--green:#4A8A6B;--amber:#D79A45;--bar:#9AA0A6;--hover:#1A1D21;
  --panel2:rgba(255,255,255,.03);
  --mono:ui-monospace,"SF Mono","Cascadia Mono",Consolas,monospace;
  --sans:"PingFang SC","Microsoft YaHei","Noto Sans SC",-apple-system,sans-serif;
  color-scheme:dark;
}
@media (prefers-color-scheme: light){
  :root{
    --bg:#F7F8FA;--panel:#FFFFFF;--line:#DCE0E4;--line2:#E9ECEF;
    --t1:#15181C;--t2:#4B5158;--t3:#6C737A;
    --acc:#B3271E;--green:#3F6B54;--amber:#B57324;--bar:#B7BCC1;--hover:#EDEFF2;
    --panel2:rgba(0,0,0,.025);
    color-scheme:light;
  }
}
:root[data-theme="light"]{
  --bg:#F7F8FA;--panel:#FFFFFF;--line:#DCE0E4;--line2:#E9ECEF;
  --t1:#15181C;--t2:#4B5158;--t3:#6C737A;
  --acc:#B3271E;--green:#3F6B54;--amber:#B57324;--bar:#B7BCC1;--hover:#EDEFF2;
  --panel2:rgba(0,0,0,.025);
  color-scheme:light;
}
:root[data-theme="dark"]{
  --bg:#0C0D0F;--panel:#141619;--line:#24272B;--line2:#1C1F23;
  --t1:#E8E6E3;--t2:#9AA0A6;--t3:#7F868E;
  --acc:#D23B2E;--green:#4A8A6B;--amber:#D79A45;--bar:#9AA0A6;--hover:#1A1D21;
  --panel2:rgba(255,255,255,.03);
  color-scheme:dark;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--t1)}
body{font-family:var(--sans);font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
.wrap{max-width:1280px;margin:0 auto;padding:26px 24px 72px}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums}

.top{display:flex;align-items:baseline;justify-content:space-between;gap:20px;padding-bottom:16px;
  border-bottom:1px solid var(--line)}
.top h1{margin:0;font-size:19px;font-weight:700;letter-spacing:.01em}
.top h1 span{color:var(--t3);font-weight:400;margin-left:8px;font-size:15px}
.top .r{display:flex;gap:22px;align-items:baseline;font-size:12px;color:var(--t3)}
.top .r b{font-family:var(--mono);color:var(--t2);font-weight:500;font-size:14px}
.top .r a{color:var(--t2);text-decoration:none;border-bottom:1px solid var(--line)}
.top .r a:hover{color:var(--t1)}

.bento{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-top:16px}
.card{background:var(--panel);border:1px solid var(--line2);padding:16px 18px;min-width:0;
  position:relative;overflow:hidden}
.card .hd{display:flex;align-items:baseline;gap:8px}
.card .hd b{font-size:15px;font-weight:600}
.card .hd i{font-style:normal;font-family:var(--mono);font-size:12px;color:var(--t3)}
.card .tot{font-family:var(--mono);font-size:30px;font-weight:600;line-height:1;letter-spacing:-.02em;margin-top:10px}
.card .tot small{font-size:12px;color:var(--t3);font-weight:400;margin-left:6px;letter-spacing:0}
.card svg{max-width:100%;height:auto;display:block}
.card .row2{display:flex;justify-content:space-between;align-items:center;font-size:12px;
  color:var(--t2);margin-top:8px;gap:10px}

.focus{grid-column:span 2;grid-row:span 2;display:flex;flex-direction:column;padding:20px 22px}
.focus .big{display:flex;align-items:flex-start;justify-content:space-between;gap:14px;margin-top:6px}
.focus .big .s{font-family:var(--mono);font-size:72px;font-weight:600;line-height:.92;letter-spacing:-.04em}
.focus .big .s small{font-size:12px;color:var(--t3);font-weight:400;letter-spacing:0;margin-left:8px}
.focus .big .meta{text-align:right;font-size:12px;color:var(--t2);line-height:1.9;padding-top:8px}
.focus .big .meta b{font-family:var(--mono);color:var(--t1);font-weight:600;font-size:14px}
.bars{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-top:18px}
.bars .b{display:flex;flex-direction:column;gap:6px}
.bars .b .n{font-size:12px;color:var(--t3);white-space:nowrap}
.bars .b .v{font-family:var(--mono);font-size:12px;color:var(--t2)}
.bars .b .t{height:52px;background:var(--line2);position:relative}
.bars .b .t i{position:absolute;left:0;right:0;bottom:0;background:var(--bar)}

.hcard{grid-column:span 4;display:grid;grid-template-columns:1fr 1.4fr 1fr;gap:18px;align-items:center}
.hcard .wdl{display:grid;gap:6px}
.hcard .wdl .r{display:grid;grid-template-columns:54px 1fr 24px;align-items:center;gap:8px}
.hcard .wdl .n{font-size:12px;color:var(--t3);white-space:nowrap}
.hcard .wdl .t{height:3px;background:var(--line2);position:relative}
.hcard .wdl .t i{position:absolute;left:0;top:0;bottom:0;background:var(--bar)}
.hcard .wdl .v{font-family:var(--mono);font-size:12px;color:var(--t3);text-align:right}
.s3{grid-column:span 2}

.chip{font-size:12px;padding:1px 7px;border:1px solid var(--line);color:var(--t2);white-space:nowrap}
.chip.buy{border-color:var(--acc);color:var(--acc)}
.chip.cut{border-color:var(--green);color:var(--green)}

.panel{background:var(--panel);border:1px solid var(--line2);margin-top:12px}
.panel .ph{display:flex;align-items:baseline;justify-content:space-between;
  padding:14px 18px 12px;border-bottom:1px solid var(--line2)}
.panel .ph h2{margin:0;font-size:14px;font-weight:600;letter-spacing:.01em}
.panel .ph span{font-size:12px;color:var(--t3)}
.panel .pb{padding:0 18px 14px}

.zone{display:flex;justify-content:space-between;font-family:var(--mono);font-size:11px;color:var(--t3)}
.track{position:relative;height:6px;background:var(--line2);margin-top:3px}
.track .seg{position:absolute;top:0;bottom:0;background:var(--bar);opacity:.5}
.track .dot{position:absolute;top:-5px;width:3px;height:16px;background:var(--t1)}
.track .dot.out{background:var(--amber)}
.track .dot.cheap{background:var(--acc)}

.rr{display:grid;grid-template-columns:1.4fr 1fr .9fr;padding:9px 0;
  border-bottom:1px solid var(--line2);font-size:14px;align-items:baseline}
.rr:last-child{border-bottom:0}
.rr .o{color:var(--t3);font-size:13px}
.rr .r{text-align:right;font-family:var(--mono);font-size:12px;color:var(--t3)}

details.cal{margin-top:22px;border-top:1px solid var(--line);padding-top:12px}
details.cal summary{cursor:pointer;font-size:13px;color:var(--t2);list-style:none}
details.cal summary::-webkit-details-marker{display:none}
details.cal summary::before{content:"＋ ";color:var(--t3)}
details.cal[open] summary::before{content:"－ "}
details.cal .c{max-width:84ch;font-size:14px;color:var(--t2);line-height:1.85;margin-top:10px}
details.cal .c b{color:var(--t1)}
details.cal .c p{margin:0 0 10px}

.themeSw{position:fixed;right:16px;bottom:16px;z-index:50;display:flex;align-items:center;gap:2px;
  background:var(--panel);border:1px solid var(--line);padding:4px 6px;box-shadow:0 2px 12px rgba(0,0,0,.16)}
.themeSw .lab{font-size:12px;color:var(--t3);margin-right:6px}
.themeSw button{font:inherit;font-size:12px;color:var(--t3);background:none;border:0;cursor:pointer;
  padding:3px 8px;transition:background .12s,color .12s}
.themeSw button:hover{color:var(--t1);background:var(--hover)}
.themeSw button.on{color:var(--t1);font-weight:600;background:var(--hover)}

@media (max-width:980px){
  .wrap{padding:18px 14px 56px}
  .bento{grid-template-columns:repeat(2,1fr);gap:10px}
  .focus{grid-column:span 2;grid-row:auto}
  .focus .big .s{font-size:56px}
  .hcard{grid-column:span 2;grid-template-columns:1fr;gap:12px}
  .s3{grid-column:span 1}
  .top{flex-direction:column;align-items:flex-start;gap:8px}
  .panel .pb{padding:0 14px 12px}
}
@media (max-width:600px){
  .themeSw{right:10px;bottom:10px;padding:3px 4px}
  .themeSw .lab{display:none}
  .themeSw button{padding:3px 7px}
}
"""

THEME_HEAD_JS = """<script>
(function(){
  var m=(location.search.match(/[?&]theme=(light|dark)/)||[])[1];
  if(!m){try{var v=localStorage.getItem('cmb-theme');if(v==='light'||v==='dark')m=v;}catch(e){}}
  window.__cmbTheme=m||'auto';
  if(m==='light'||m==='dark')document.documentElement.setAttribute('data-theme',m);
})();
</script>"""

THEME_SW_HTML = """
  <div class="themeSw" id="themeSw" role="group" aria-label="主题">
    <span class="lab">主题</span>
    <button type="button" data-mode="auto">自动</button>
    <button type="button" data-mode="light">浅色</button>
    <button type="button" data-mode="dark">深色</button>
  </div>
"""

THEME_SW_JS = """
(function(){
  var KEY='cmb-theme', btns=document.querySelectorAll('#themeSw button');
  function apply(mode){
    var root=document.documentElement;
    if(mode==='auto') root.removeAttribute('data-theme');
    else root.setAttribute('data-theme', mode);
    for(var i=0;i<btns.length;i++){
      var on=btns[i].getAttribute('data-mode')===mode;
      btns[i].className = on?'on':'';
      btns[i].setAttribute('aria-pressed', on?'true':'false');
    }
  }
  for(var j=0;j<btns.length;j++){
    btns[j].addEventListener('click', function(){
      apply(this.getAttribute('data-mode'));
      try{ localStorage.setItem(KEY, this.getAttribute('data-mode')); }catch(e){}
    });
  }
  apply(window.__cmbTheme || 'auto');
})();
"""


# ---------------------------------------------------------------- 卡片
def _focus_card(r, prices):
    sc = r["score"]
    tot = sc["total"]
    status, zcls, pos, zlp, zhp = _zone(r["price"], r["signal"].get("zone_low"),
                                        r["signal"].get("zone_high"))
    bars = "".join(
        '<div class="b"><span class="n">%s</span><span class="v">%d</span>'
        '<span class="t"><i style="height:%d%%"></i></span></div>'
        % (DIM_NAMES[i], round(sc["dims"][k]["score"]), round(sc["dims"][k]["score"] / 20 * 100))
        for i, k in enumerate(DIM_KEYS))
    zone_line = ""
    if pos is not None:
        zone_line = ('<span class="zone"><span>区间 %.2f – %.2f</span></span>'
                     '<div class="track"><div class="seg" style="left:%.0f%%;width:%.0f%%"></div>'
                     '<div class="dot %s" style="left:calc(%.0f%% - 1px)"></div></div>'
                     % (r["signal"]["zone_low"], r["signal"]["zone_high"], zlp, zhp - zlp,
                        zcls, pos))
    return """
<div class="card focus">
  <div class="hd"><b>%s</b><i>%s</i>%s</div>
  <div class="big">
    <div class="s">%.1f<small>/100</small></div>
    <div class="meta">现价 <b>%s</b> 元<br>%s%s</div>
  </div>
  <div class="bars">%s</div>
  <div style="margin-top:auto;padding-top:14px">%s
    <div class="row2"><span style="color:var(--t3)">近 30 个交易日股价</span>
      <span>PE <span class="num">%s</span> · PB <span class="num">%s</span> · 股息 <span class="num">%s%%</span></span></div>
  </div>
</div>""" % (
        r["name"], r["code"],
        '<span class="chip %s" style="margin-left:auto">%s</span>'
        % (SIGNAL_CN.get(r["signal"]["signal"], ("", ""))[1],
           SIGNAL_CN.get(r["signal"]["signal"], ("未知", ""))[0]),
        tot, _num(r["price"]), zone_line, "",
        bars, _spark(prices, 420, 48),
        _num(r["pe"]), _num(r["pb"]), _num(r["div_yield"], 2),
    )


def _hcard(r, prices):
    sc = r["score"]
    dims = "".join(
        '<div class="r"><span class="n">%s</span><span class="t"><i style="width:%d%%"></i></span>'
        '<span class="v">%d</span></div>'
        % (DIM_NAMES[i], round(sc["dims"][k]["score"] / 20 * 100), round(sc["dims"][k]["score"]))
        for i, k in enumerate(DIM_KEYS))
    return """
<div class="card hcard">
  <div>
    <div class="hd"><b>%s</b><i>%s</i></div>
    <div class="tot">%.1f<small>/100</small></div>
    <div class="row2"><span class="num">%s 元</span>%s</div>
  </div>
  <div class="wdl">%s</div>
  <div style="text-align:right">%s
    <div class="row2" style="justify-content:flex-end;gap:14px"><span style="color:var(--t3)">30 日股价</span></div>
    <div class="row2" style="justify-content:flex-end;gap:10px;flex-wrap:wrap"><span>PE <span class="num">%s</span></span><span>PB <span class="num">%s</span></span><span>股息 <span class="num">%s%%</span></span></div>
  </div>
</div>""" % (
        r["name"], r["code"], sc["total"], _num(r["price"]),
        _chip(r["signal"]["signal"]),
        dims, _spark(prices, 180, 38), _num(r["pe"]), _num(r["pb"]), _num(r["div_yield"], 2),
    )


def _scard(r, prices):
    sc = r["score"]
    return """
<div class="card s3">
  <div class="hd"><b>%s</b><i>%s</i></div>
  <div class="tot">%.1f<small>/100</small></div>
  <div style="margin-top:10px">%s</div>
  <div class="row2"><span class="num">%s 元</span>%s</div>
  <div class="row2"><span style="color:var(--t3)">PE %s · PB %s · 股息 %s%%</span></div>
</div>""" % (
        r["name"], r["code"], sc["total"], _spark(prices, 150, 30),
        _num(r["price"]), _chip(r["signal"]["signal"]),
        _num(r["pe"]), _num(r["pb"]), _num(r["div_yield"], 2),
    )


# ---------------------------------------------------------------- 主渲染
def render(rows, fund, t0, out_path, my_holdings=None, xqm_inline=None):
    date_str = t0.strftime("%Y-%m-%d %H:%M")
    series = _price_series()
    srt = sorted(rows, key=lambda r: -r["score"]["total"])
    prices = {r["code"]: series.get(r["code"], []) for r in rows}

    bento = _focus_card(srt[0], prices[srt[0]["code"]])
    if len(srt) > 1:
        bento += _hcard(srt[1], prices[srt[1]["code"]])
    if len(srt) > 2:
        bento += _hcard(srt[2], prices[srt[2]["code"]])
    for r in srt[3:6]:
        bento += _scard(r, prices[r["code"]])

    # 研报（事件字段，不计入评分）
    rr = []
    for r in rows:
        f = fund.get(r["code"], {})
        rr.append(
            '<div class="rr"><div>%s <span class="o">%s</span></div>'
            '<div class="o">%s</div><div class="r">%s</div></div>'
            % (r["name"], f.get("research_rating") or "—",
               f.get("research_institution") or "—", f.get("research_as_of") or "—"))

    n_buy = sum(1 for r in rows if r["signal"]["signal"] in ("BUY", "STRONG_BUY"))
    mx = max(r["score"]["total"] for r in rows)

    body = """
<div class="top">
  <h1>招招五维<span>五大行值班台</span></h1>
  <div class="r">
    <span>__DATE__</span>
    <span>标的 <b>__N__</b></span>
    <span>买入 <b>__BUY__</b></span>
    <span>最高 <b>__MX__</b></span>
    <a href="history.html">历史趋势 →</a>
  </div>
</div>

<div class="bento">__BENTO__</div>

<div class="panel">
  <div class="ph"><h2>小散持仓回撤</h2><span>纯前复权 · 成本为下修后成本 · 锚点滚动 12 个月</span></div>
  <div class="pb">__HOLDINGS__</div>
</div>

<div class="panel">
  <div class="ph"><h2>雪球大V 追踪</h2><span>上游 xueqiu-tracker · 浏览器端实时拉取</span></div>
  __XQ__
</div>

<div class="panel">
  <div class="ph"><h2>分析师研报评级</h2><span>事件更新 · 不计入五维评分</span></div>
  <div class="pb">__RR__</div>
</div>

<details class="cal">
  <summary>口径与方法论</summary>
  <div class="c">
    <p><b>五维评分</b>　资产质量 / 负债结构 / 中间业务 / 资本实力 / 管理层，每维 0–20，总分 0–100。
    财务字段（不良率、拨备覆盖率、非息占比、资本充足率、ROE 等）为季度数据，取自最近一期财报，每日不更新；
    现价 / PE / PB / 股息率每日盘后刷新。买入信号基于 PB 破净程度与股息率，结合五维总分判定。</p>
    <p><b>买入区间</b>　由五维引擎按估值风格算出：收益型（招行 / 四大行）取 PB 0.7~0.9 对应价，
    成长型（宁波）取 PE 6~8 对应价。区间内的刻度条是当日价格在区间里的位置，
    「低于强买线」标红（更划算）、「高于区间」标橙（偏贵）。</p>
    <p><b>持仓回撤</b>　纯前复权（剔除分红），成本为手动维护的下修后成本。
    最高盈利 = 近 12 个月最高价对应盈利；盈利回落 = 最高盈利 − 当前盈利（百分点）。
    提醒按回落幅度四档：≥10 点减仓锁利 / ≥15 点分批接回 / ≥20 点加大买入 / ≥25 点加倍；
    当前盈利 ≤0 时只提示买入类。默认不展示成本与市值。</p>
    <p><b>雪球数据</b>　只摘录大V 点名提到的标的与对应原话，不判断买卖方向；转发引用段（//@ 之后）已剔除。
    数量标「🔒 人工」者为人工维护、不随自动抽取更新；标「?」表示未收录进别名词典，可能与同一标的的其它叫法重复计数。
    超过 60 天未再提及的条目置灰。投资画像由 LLM 依据历史发言每日增量修订，只记录稳定特质，不含行情判断。</p>
    <p><b>数据源</b>　行情 腾讯 / 新浪 / akshare / baostock；雪球 xueqiu-tracker（浏览器端实时拉取）。</p>
    <p><b>免责</b>　本项目仅作个人研究记录，不构成任何投资建议。</p>
  </div>
</details>
"""
    body = (body.replace("__DATE__", date_str)
                .replace("__N__", str(len(rows)))
                .replace("__BUY__", str(n_buy))
                .replace("__MX__", "%.1f" % mx)
                .replace("__BENTO__", bento)
                .replace("__HOLDINGS__", my_holdings_html())
                .replace("__XQ__", XQ_COMBO_HTML)
                .replace("__RR__", "".join(rr)))

    html = ("<!DOCTYPE html>\n<html lang=\"zh-CN\"><head>\n"
            "<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            "<title>招招五维 · 五大行值班台</title>\n"
            + THEME_HEAD_JS
            + "\n<style>\n" + BASE_CSS + my_holdings_css() + XQ_COMBO_CSS + "</style>\n</head>\n<body>\n"
            "<div class=\"wrap\">\n" + body + THEME_SW_HTML + "</div>\n")

    myh_inline = ('<script>window.__MY_HOLDINGS__=' + json.dumps(my_holdings or [], ensure_ascii=False) + ';</script>')
    xqc_inline = ''
    if xqm_inline:
        xqc_inline = ('<script>window.__XQC_INLINE__=' + json.dumps(xqm_inline, ensure_ascii=False) + ';</script>')
    html += (myh_inline + "\n" + xqc_inline + "\n"
             + "<script>" + my_holdings_js() + "</script>\n"
             + "<script>" + XQ_COMBO_JS + "</script>\n"
             + "<script>" + THEME_SW_JS + "</script>\n</body></html>\n")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)


# ---------------------------------------------------------------- 历史页（未改版）
# ---------------------------------------------------------------- 历史页
HIST_CSS = """
.hist-top{display:flex;align-items:baseline;justify-content:space-between;gap:20px;
  padding-bottom:16px;border-bottom:1px solid var(--line)}
.hist-top h1{margin:0;font-size:19px;font-weight:700;letter-spacing:.01em}
.hist-top h1 span{color:var(--t3);font-weight:400;margin-left:8px;font-size:15px}
.hist-top .r{display:flex;gap:18px;align-items:baseline;font-size:12px;color:var(--t3)}
.hist-top .r b{font-family:var(--mono);color:var(--t2);font-weight:500}
.hist-top a{color:var(--t2);text-decoration:none;border-bottom:1px solid var(--line)}
.hist-top a:hover{color:var(--t1)}
.chartbox{position:relative;height:340px;padding-top:6px}
.chartbox canvas{width:100% !important;height:100% !important}
.wrap{padding-bottom:120px}
@media (max-width:980px){ .chartbox{height:260px} }
"""

# 6 条序列的中点色（在深底与浅底上都站得住；红只给招行，其余走低饱和）
HIST_COLORS = ["#B3271E", "#3F6B54", "#B57324", "#4B6A8A", "#6B5B7B", "#8A7A5C"]


def _hist_cfg(dates, datasets_total, datasets_pb):
    def cfg(ds):
        return {
            "type": "line",
            "data": {"labels": dates, "datasets": ds},
            "options": {
                "responsive": True,
                "maintainAspectRatio": False,
                "interaction": {"mode": "index", "intersect": False},
                "plugins": {
                    "legend": {"position": "bottom",
                               "labels": {"boxWidth": 12, "boxHeight": 2,
                                          "usePointStyle": True, "pointStyle": "line", "padding": 14}},
                    "tooltip": {"mode": "index", "intersect": False},
                },
                "scales": {
                    "x": {"ticks": {"maxTicksLimit": 8, "autoSkip": True, "maxRotation": 0},
                          "grid": {"display": False}},
                    "y": {"beginAtZero": False, "ticks": {"maxTicksLimit": 6}},
                },
            },
        }
    return cfg(datasets_total), cfg(datasets_pb)


HIST_JS = r"""
(function(){
  var ct=null, cp=null;
  function cssv(n){ return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }
  function restyle(){
    var t1=cssv('--t1'), t2=cssv('--t2'), t3=cssv('--t3'),
        grid=cssv('--line2'), panel=cssv('--panel'), line=cssv('--line');
    [ct,cp].forEach(function(c){
      if(!c) return;
      var o=c.options;
      o.scales.x.ticks.color=t3;
      o.scales.y.ticks.color=t3;
      o.scales.x.grid.color=grid;
      o.scales.y.grid.color=grid;
      if(o.scales.x.border) o.scales.x.border.color=line;
      if(o.scales.y.border) o.scales.y.border.color=line;
      o.plugins.legend.labels.color=t2;
      o.plugins.tooltip.backgroundColor=panel;
      o.plugins.tooltip.titleColor=t1;
      o.plugins.tooltip.bodyColor=t2;
      o.plugins.tooltip.borderColor=line;
      o.plugins.tooltip.borderWidth=1;
      c.update('none');
    });
  }
  ct=new Chart(document.getElementById('t'), __CFG_T__);
  cp=new Chart(document.getElementById('p'), __CFG_P__);
  restyle();
  new MutationObserver(restyle).observe(document.documentElement,
    {attributes:true, attributeFilter:['data-theme']});
  try{ matchMedia('(prefers-color-scheme: light)').addEventListener('change', restyle); }catch(e){}
})();
"""


def render_history(history_path, out_path):
    """历史趋势页（2026-12-12 改版：与值班台共用同一套 token 与主题开关）。"""
    if not os.path.exists(history_path):
        return
    rows = []
    with open(history_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))

    # 只显示「当年」：跨年从 1 月 1 日重新累积（history.jsonl 本身照旧全量追加，
    # 这里只是渲染时截断，改判断不影响历史数据）
    year = rows[-1]["date"][:4] if rows else datetime.now().strftime("%Y")
    rows = [e for e in rows if str(e.get("date", ""))[:4] == year]

    dates, series, names = [], {}, {}
    for e in rows:
        dates.append(e["date"])
        for b in e["banks"]:
            names[b["code"]] = b["name"]
            series.setdefault(b["code"], {})
            series[b["code"]][e["date"]] = {"total": b["total"], "pb": b["pb"]}

    codes = list(series.keys())
    total_ds, pb_ds = [], []
    for i, c in enumerate(codes):
        col = HIST_COLORS[i % len(HIST_COLORS)]
        common = {"label": names.get(c, c), "borderColor": col, "backgroundColor": col,
                  "tension": .25, "borderWidth": 1.6,
                  "pointRadius": 0, "pointHoverRadius": 3, "pointHoverBackgroundColor": col}
        total_ds.append(dict(common, data=[series[c].get(d, {}).get("total") for d in dates]))
        pb_ds.append(dict(common, data=[series[c].get(d, {}).get("pb") for d in dates]))

    cfg_t, cfg_p = _hist_cfg(dates, total_ds, pb_ds)
    span = "%s → %s" % (dates[0], dates[-1]) if dates else "—"

    body = """
<div class="hist-top">
  <h1>招招五维<span>五维总分 / PB 年内趋势</span></h1>
  <div class="r">
    <span>__YEAR__ 年内 · <b>__SPAN__</b></span>
    <span>交易日 <b>__N__</b></span>
    <a href="index.html">← 返回值班台</a>
  </div>
</div>

<div class="panel">
  <div class="ph"><h2>五维总分</h2><span>满分 100 · 每维 0–20 相加 · __YEAR__ 年内</span></div>
  <div class="pb"><div class="chartbox"><canvas id="t"></canvas></div></div>
</div>

<div class="panel">
  <div class="ph"><h2>PB（市净率）</h2><span>破净程度直接决定收益型的买入区间 · __YEAR__ 年内</span></div>
  <div class="pb"><div class="chartbox"><canvas id="p"></canvas></div></div>
</div>
"""
    body = (body.replace("__SPAN__", span)
                .replace("__N__", str(len(dates)))
                .replace("__YEAR__", year))

    html = ("<!DOCTYPE html>\n<html lang=\"zh-CN\"><head>\n"
            "<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            "<title>招招五维 · 历史趋势</title>\n"
            "<script src=\"vendor/chart.umd.min.js\"></script>\n"
            + THEME_HEAD_JS
            + "\n<style>\n" + BASE_CSS + HIST_CSS + "</style>\n</head>\n<body>\n"
            "<div class=\"wrap\">\n" + body + THEME_SW_HTML + "</div>\n"
            "<script>" + HIST_JS.replace("__CFG_T__", json.dumps(cfg_t, ensure_ascii=False))
                                  .replace("__CFG_P__", json.dumps(cfg_p, ensure_ascii=False))
            + "</script>\n"
            "<script>" + THEME_SW_JS + "</script>\n</body></html>\n")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
