"""小散持仓回撤表：CSS + HTML 容器 + 渲染脚本。

单一事实来源：本地预览与 cmb-tracker/scripts/render_html.py 共用。
列（2026-12-12 改版，与值班台设计对齐）：标的（含代码）/ 最高盈利 / 当前盈利 /
盈利回落（百分点）/ 提醒 —— 表头带列名，不再靠 data-label 只在手机上出现。
不展示成本、不展示市值、不展示价格（仅百分比）。
提醒＝按「回落幅度」四档：≥10减仓锁利 / ≥15分批接回 / ≥20加大买入 / ≥25加倍；
     当前盈利≤0 只提示买入类（不提示减仓）；滞回带防边界闪烁。
基准＝近12个月前复权最高，跨年不重置、滑出窗口自动重播。
成本＝GitHub Secret 手动维护的下修后成本。

配色全部走 CSS 变量（带浅色兜底），深浅主题由页面 :root 决定。
"""


def my_holdings_css():
    return """
 .myh{margin:0}
 .myh-hd{display:none}
 .myh table{width:100%;border-collapse:collapse;margin:0}
 .myh thead th{font-size:12px;font-weight:400;color:var(--t3,#8a94a6);text-align:left;
   letter-spacing:.03em;padding:10px 20px 8px 0;border-bottom:1px solid var(--line,#e1ded6)}
 .myh thead th.n{text-align:right}
 .myh td{padding:11px 20px 11px 0;font-size:14px;vertical-align:middle;
   border-bottom:1px solid var(--line2,#eef0f3);color:var(--t1,#333)}
 .myh thead th:last-child,.myh td:last-child{padding-right:0}
 .myh tr:last-child td{border-bottom:0}
 .myh-sym{font-weight:400;color:var(--t1,#333)}
 .myh-code{font-style:normal;font-family:var(--mono,monospace);font-size:12px;
   color:var(--t3,#8a94a6);margin-left:6px}
 .myh-num{text-align:right;white-space:nowrap;font-family:var(--mono,monospace);
   font-size:14px;font-variant-numeric:tabular-nums}
 .myh-pos{color:var(--t1,#c23531)}          /* 盈利为正：主文字（红只留给信号与超标） */
 .myh-neg{color:var(--t3,#1a9e57)}          /* 盈利为负：弱化 */
 .myh-dd0{color:var(--t3,#bbb)}
 .myh-dd1{color:var(--amber,#e08e0b);font-weight:600}
 .myh-dd2{color:var(--acc,#c23531);font-weight:700}
 .myh-cell-rem{font-size:13px;line-height:1.5;color:var(--t2,#444)}
 .myh-cell-rem.on{color:var(--acc,#c23531)}
 .myh-empty{color:var(--t3,#aaa);font-size:13px;padding:10px 0}
 .myh-foot{display:none}

@media(max-width:980px){
 .myh thead{display:none}
 .myh tbody,.myh tr{display:block}
 .myh tr{display:grid;grid-template-columns:1.3fr .8fr .8fr;column-gap:10px;row-gap:6px;padding:12px 0}
 .myh td{border:none;padding:0}
 .myh td.cell-main{grid-column:1/2}
 .myh td[data-label="最高盈利"]{grid-column:2/3}
 .myh td[data-label="当前盈利"]{grid-column:3/4}
 .myh td.myh-cell-dd{grid-column:1/-1}
 .myh td.myh-cell-rem{grid-column:1/-1}
 .myh td.myh-cell-rem:empty{display:none}
 .myh td::before{content:attr(data-label);display:block;color:var(--t3,#8a94a6);
   font-size:12px;margin-bottom:2px}
 .myh td.cell-main::before,.myh td.myh-cell-rem::before{content:none}
}
"""


def my_holdings_html():
    return """
<div class="myh" id="myh-root">
  <div class="myh-empty">持仓回撤数据加载中…</div>
</div>
<div class="myh-foot"></div>
"""


def my_holdings_js():
    return r"""
(function(){
  function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
  function pct(v,cls){
    if(v==null||isNaN(v)) return '<span style="color:var(--t3,#bbb)">—</span>';
    var sign = v>0?'+':'';
    return '<span class="'+cls+'">'+sign+v.toFixed(2)+'%</span>';
  }
  function ddCell(v){
    if(v==null||isNaN(v)) return '<span style="color:var(--t3,#bbb)">—</span>';
    var cls = v>=20?'myh-dd2':(v>=10?'myh-dd1':'myh-dd0');
    var sign = v>=0.005?'−':'';
    return '<span class="'+cls+'">'+sign+Math.abs(v).toFixed(2)+' pp</span>';
  }
  function rowHtml(h){
    var on = !!h.reminder;
    return '<tr>'+
      '<td class="cell-main"><span class="myh-sym">'+esc(h.name)+'</span>'+
        '<i class="myh-code">'+esc(h.code)+'</i></td>'+
      '<td class="myh-num" data-label="最高盈利">'+pct(h.ytd_high_profit_pct,'myh-pos')+'</td>'+
      '<td class="myh-num" data-label="当前盈利">'+pct(h.current_profit_pct, h.current_profit_pct>=0?'myh-pos':'myh-neg')+'</td>'+
      '<td class="myh-cell-dd" data-label="盈利回落（百分点）">'+ddCell(h.profit_drawdown_pct)+'</td>'+
      '<td class="myh-cell-rem'+(on?' on':'')+'" data-label="提醒">'+(on?esc(h.reminder):'—')+'</td>'+
      '</tr>';
  }
  function render(list){
    var root=document.getElementById('myh-root');
    if(!root) return;
    if(!list || !list.length){root.innerHTML='<div class="myh-empty">（暂无持仓回撤数据）</div>';return;}
    root.innerHTML='<table><thead><tr>'+
      '<th>标的</th>'+
      '<th class="n">最高盈利</th>'+
      '<th class="n">当前盈利</th>'+
      '<th>盈利回落（百分点）</th>'+
      '<th>提醒</th>'+
      '</tr></thead><tbody>'+list.map(rowHtml).join("")+'</tbody></table>';
  }
  if(window.__MY_HOLDINGS__) { render(window.__MY_HOLDINGS__); return; }
})();
"""
