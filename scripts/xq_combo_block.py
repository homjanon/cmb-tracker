"""雪球大V 合并区块：CSS + HTML 容器 + 渲染脚本（2026-12-12 改版）。

为什么合并
----------
旧版是两个独立区块（xq_table_block 的「提及表」+ vip_profile_block 的「画像卡」），
各自遍历全部用户 → 页面上必然是「张三画像、李四画像、张三提及表、李四提及表」，
读的人得来回对名字。改版后一人一块：**名字 → 一句话概括 → 仓位/盈利 → 提及表 →（折叠）画像**。

数据源（两份都来自 xueqiu-tracker）：
  data/mentions.json      标的提及（xqm 那套逻辑原样搬过来：历史展开、60 天置灰、🔒 人工角标、? 未收录）
  data/vip_profiles.json  画像（summary 一句话 + 5 维长文 + 近期演化）
取数链沿用旧模块：CF 代理 → GitHub Contents API → jsDelivr。
"""

XQ_COMBO_CSS = """
 .xqc-daily{padding:12px 18px 13px;border-bottom:1px solid var(--line2,#eef0f3);
   font-size:13px;line-height:1.8;color:var(--t2,#3a4a5e)}
 .xqc-daily:empty{display:none}
 .xqc-daily-hd{display:flex;align-items:baseline;justify-content:space-between;
   font-size:12px;color:var(--t3,#8a94a6);margin-bottom:4px;letter-spacing:.03em}
 .xqc-daily-at{font-family:var(--mono,monospace);font-size:11px}
 .xqc-dl{padding:1px 0}
 .xqc-dl b{color:var(--t1,#333);font-weight:600;margin-right:8px}
 .xqc-daily-empty{color:var(--t3,#aaa);font-size:12px}
 .xqc{display:grid;grid-template-columns:1fr 1fr;gap:0}
 .xqc>div{padding:0 18px;border-right:1px solid var(--line2,#eef0f3);min-width:0}
 .xqc>div:last-child{border-right:0}
 .xqc-user{margin-bottom:6px}
 .xqc-user:last-child{margin-bottom:0}
 .xqc-hd{display:flex;align-items:baseline;justify-content:space-between;gap:10px;padding:12px 0 5px}
 .xqc-name{font-size:14px;font-weight:600;color:var(--t1,#333)}
 .xqc-date{font-size:12px;color:var(--t3,#aaa);font-variant-numeric:tabular-nums}
 .xqc-sum{font-size:13px;line-height:1.7;color:var(--t2,#3a4a5e);margin:0 0 9px}
 .xqc-acc{font-size:12px;line-height:1.9;color:var(--t2,#3a4a5e);margin-bottom:9px}
 .xqc-acc-row{display:flex;align-items:baseline;gap:8px}
 .xqc-acc-k{flex:0 0 32px;color:var(--t3,#8a94a6)}
 .xqc-acc-v{color:var(--t2,#3a4a5e)}
 .xqc-acc-d{color:var(--t3,#b0b8c4);font-size:11px;font-variant-numeric:tabular-nums}
 .xqc-acc-q{color:var(--amber,#e6a23c);font-size:11px;margin-left:2px}
 .xqc table{width:100%;border-collapse:collapse;margin:0;table-layout:fixed}
 .xqc th:nth-child(1),.xqc td:nth-child(1){width:23%}
 .xqc th:nth-child(2),.xqc td:nth-child(2){width:20%}
 .xqc th:nth-child(3),.xqc td:nth-child(3){width:11%}
 .xqc th:nth-child(5),.xqc td:nth-child(5){width:18%}
 .xqc th:nth-child(6),.xqc td:nth-child(6){width:9%}
 .xqc th{font-size:12px;font-weight:400;color:var(--t3,#8a94a6);text-align:left;
   padding:0 8px 6px 0;border-bottom:1px solid var(--line,#e1ded6)}
 .xqc td{font-size:14px;padding:7px 8px 7px 0;border-bottom:1px solid var(--line2,#eef0f3);
   vertical-align:top;color:var(--t1,#333)}
 .xqc td.n{font-family:var(--mono,monospace);font-size:12px;color:var(--t3,#8a94a6);white-space:nowrap}
 .xqc td.q{color:var(--t2,#444);line-height:1.6;overflow-wrap:anywhere}
 .xqc .clamp{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
 .xqc tr.stale td{opacity:.6}
 .xqc-sym{font-weight:600;white-space:nowrap}
 .xqc-unk{color:var(--amber,#e6a23c);font-size:11px;margin-left:2px;cursor:help}
 .xqc-qty{color:var(--acc,#c23531);font-weight:600}
 .xqc-lock{margin-left:4px;padding:0 4px;border:1px solid var(--line,#e1ded6);color:var(--t3,#8a94a6);
   font-size:11px;white-space:nowrap;font-weight:400}
 .xqc-n button{border:none;background:none;color:var(--t2,#3a4a5e);font:inherit;font-size:12px;
   cursor:pointer;padding:0 2px;text-decoration:underline dotted;text-underline-offset:3px}
 .xqc-n button.flat{text-decoration:none;color:var(--t3,#bbb);cursor:default}
 .xqc-his td{background:var(--panel2,rgba(0,0,0,.02));font-size:12px;color:var(--t3,#777);
   padding:6px 8px 6px 18px}
 .xqc-his .h{display:flex;gap:8px;padding:2px 0}
 .xqc-his .h span{white-space:nowrap;font-variant-numeric:tabular-nums}
 .xqc-more{margin:10px 0 14px}
 .xqc-more summary{cursor:pointer;font-size:13px;color:var(--t2,#3a4a5e);list-style:none}
 .xqc-more summary::-webkit-details-marker{display:none}
 .xqc-more summary::before{content:"＋ ";color:var(--t3,#aaa)}
 .xqc-more[open] summary::before{content:"－ "}
 .xqc-det{margin-top:8px;padding-left:12px;border-left:1px solid var(--line,#e1ded6)}
 .xqc-row{display:flex;gap:10px;padding:5px 0}
 .xqc-k{flex:0 0 118px;color:var(--t3,#8a94a6);font-size:12px;font-weight:600}
 .xqc-v{flex:1;color:var(--t2,#3a4a5e);font-size:13px;line-height:1.75}
 .xqc-evo{margin-top:8px;font-size:12px;color:var(--t3,#999);line-height:1.8}
 .xqc-evo .t{font-weight:600;margin-right:6px}
 .xqc-empty{color:var(--t3,#aaa);font-size:13px;padding:10px 0}
@media(max-width:980px){
 .xqc{grid-template-columns:1fr}
 .xqc>div{border-right:0;border-bottom:1px solid var(--line2,#eef0f3);padding:0}
 .xqc>div:last-child{border-bottom:0}
 .xqc td.q{max-width:none}
 .xqc th.c-age,.xqc td.c-age{display:none}
}
"""

XQ_COMBO_HTML = """
<div class="xqc-daily" id="xqc-daily"><span class="xqc-daily-empty">当日观点汇总加载中…</span></div>
<div class="xqc" id="xqc-root"><div class="xqc-empty">雪球数据加载中…</div></div>
"""

XQ_COMBO_JS = r"""
(function(){
  var BASE="homjanon/xueqiu-tracker/main/data/";
  var PROXY="https://proxy.hellohopo.dpdns.org/?url="+encodeURIComponent("https://raw.githubusercontent.com/"+BASE);
  var MENT_API="https://api.github.com/repos/homjanon/xueqiu-tracker/contents/data/mentions.json";
  var MENT_CDN="https://cdn.jsdelivr.net/gh/homjanon/xueqiu-tracker@main/data/mentions.json";
  var PROF_PROXY="https://proxy.hellohopo.dpdns.org/?url="+encodeURIComponent("https://raw.githubusercontent.com/"+BASE+"vip_profiles.json");
  var PROF_API="https://api.github.com/repos/homjanon/xueqiu-tracker/contents/data/vip_profiles.json";
  var PROF_CDN="https://cdn.jsdelivr.net/gh/homjanon/xueqiu-tracker@main/data/vip_profiles.json";
  var LATEST_PROXY="https://proxy.hellohopo.dpdns.org/?url="+encodeURIComponent("https://raw.githubusercontent.com/"+BASE+"latest.json");
  var LATEST_API="https://api.github.com/repos/homjanon/xueqiu-tracker/contents/data/latest.json";
  var LATEST_CDN="https://cdn.jsdelivr.net/gh/homjanon/xueqiu-tracker@main/data/latest.json";
  var STALE_DAYS=60;
  var DIMS=["投资理念","选股与分析方法","交易与仓位习惯","关注领域与常谈标的","风险态度与心理特质"];

  function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
  function pad(n){return n<10?"0"+n:""+n;}
  function fmt(ts){if(!ts) return "";var d=new Date(ts);
    return pad(d.getMonth()+1)+"-"+pad(d.getDate())+" "+pad(d.getHours())+":"+pad(d.getMinutes());}
  function ageDays(ts){return Math.floor((Date.now()-ts)/86400000);}

  function accRows(acc){
    if(!acc) return "";
    var out="";
    if(acc.position){
      out+='<div class="xqc-acc-row"><span class="xqc-acc-k">仓位</span>'+
        '<span class="xqc-acc-v">'+esc(acc.position)+'</span>'+
        (acc.position_at?'<span class="xqc-acc-d">'+fmt(acc.position_at)+'</span>':'')+
        (acc.position_quoted?'<span class="xqc-acc-q">引述</span>':'')+'</div>';
    }
    if(acc.pnl){
      out+='<div class="xqc-acc-row"><span class="xqc-acc-k">盈利</span>'+
        '<span class="xqc-acc-v">'+esc(acc.pnl)+'</span>'+
        (acc.pnl_at?'<span class="xqc-acc-d">'+fmt(acc.pnl_at)+'</span>':'')+
        (acc.pnl_quoted?'<span class="xqc-acc-q">引述</span>':'')+'</div>';
    }
    return out?'<div class="xqc-acc">'+out+'</div>':"";
  }

  function symRow(name,s,idx){
    var L=s.latest||{}, age=ageDays(L.at), stale=age>STALE_DAYS, his=s.history||[];
    var qty=L.qty?esc(L.qty)+(L.qty_locked?'<span class="xqc-lock" title="人工维护，不随自动抽取更新">🔒 人工</span>':""):"—";
    var n=his.length?'<button type="button" data-t="'+idx+'">'+s.mention_count+'</button>'
                    :'<button type="button" class="flat">'+s.mention_count+'</button>';
    var h='<tr'+(stale?' class="stale"':'')+'>'+
      '<td class="xqc-sym">'+esc(name)+(s.normalized?"":'<span class="xqc-unk" title="未收录进别名词典">?</span>')+'</td>'+
      '<td class="n">'+fmt(L.at)+'</td>'+
      '<td class="n c-age" style="text-align:right">'+age+'天</td>'+
      '<td class="q"><span class="clamp" title="'+esc(L.quote)+'">'+esc(L.quote||"—")+'</span></td>'+
      '<td class="n xqc-qty" style="text-align:right">'+qty+'</td>'+
      '<td class="n xqc-n" style="text-align:right">'+n+'</td></tr>';
    if(his.length){
      var inner=his.map(function(r){
        return '<div class="h"><span>'+fmt(r.at)+'</span><em style="font-style:normal">'+
               esc(r.quote)+(r.qty?'（'+esc(r.qty)+'）':'')+'</em></div>';}).join("");
      h+='<tr class="xqc-his" id="xqc-h'+idx+'" style="display:none"><td colspan="6">'+inner+'</td></tr>';
    }
    return h;
  }

  function userBlock(u,p,seq){
    var syms=u.symbols||{}, keys=Object.keys(syms).sort(function(a,b){
      return ((syms[b].latest||{}).at||0)-((syms[a].latest||{}).at||0);});
    var body;
    if(!keys.length){
      body='<div class="xqc-empty">暂无点名提及的标的</div>';
    }else{
      var rows=keys.map(function(k,i){return symRow(k,syms[k],seq+"_"+i);}).join("");
      body='<table><thead><tr>'+
        '<th>标的</th><th>最近提及</th><th class="c-age" style="text-align:right">距今</th>'+
        '<th>原文摘录</th><th style="text-align:right">数量</th><th style="text-align:right">次数</th>'+
        '</tr></thead><tbody>'+rows+'</tbody></table>';
    }
    var prof=(p&&p.profile)||{}, det="";
    DIMS.forEach(function(k){
      if(prof[k]) det+='<div class="xqc-row"><span class="xqc-k">'+k+'</span>'+
        '<span class="xqc-v">'+esc(prof[k])+'</span></div>';
    });
    var evo=((p&&p.evolution)||[]).slice(-3).map(function(l){return "<div>"+esc(l)+"</div>";}).join("");
    if(det||evo){
      body+='<details class="xqc-more"><summary>投资画像</summary><div class="xqc-det">'+det+
        (evo?'<div class="xqc-evo"><span class="t">近期演化</span>'+evo+'</div>':'')+'</div></details>';
    }
    return '<div class="xqc-user">'+
      '<div class="xqc-hd"><span class="xqc-name">'+esc(u.name||"")+'</span>'+
      (p&&p.last_profile_date?'<span class="xqc-date">画像 '+esc(p.last_profile_date)+'</span>':'')+'</div>'+
      (p&&p.summary?'<div class="xqc-sum">'+esc(p.summary)+'</div>':'')+
      accRows(u.account)+body+'</div>';
  }

  // 当日观点汇总（上游 latest.json 的 daily_summary；每人一行「名字：内容」）
  function renderDaily(d){
    var el=document.getElementById("xqc-daily");
    if(!el) return;
    var s=(d&&d.daily_summary)?String(d.daily_summary).trim():"";
    if(!s){
      el.innerHTML='<div class="xqc-daily-hd">当日观点汇总</div>'+
        '<div class="xqc-daily-empty">（今日暂无大V观点汇总）</div>';
      return;
    }
    var lines=s.split(/\r?\n+/).map(function(t){
      t=t.trim(); if(!t) return "";
      var m=t.match(/^([^：:]{1,24})[：:]\s*(.*)$/);
      if(m) return '<div class="xqc-dl"><b>'+esc(m[1])+'</b>'+esc(m[2])+'</div>';
      return '<div class="xqc-dl">'+esc(t)+'</div>';
    }).join("");
    var at=(d&&d.fetched_at)?'<span class="xqc-daily-at">'+esc(d.fetched_at)+'</span>':"";
    el.innerHTML='<div class="xqc-daily-hd"><span>当日观点汇总</span>'+at+'</div>'+lines;
  }

  function render(ment,pf){
    var root=document.getElementById("xqc-root");
    if(!root) return;
    var users=(ment&&ment.users)?ment.users:{};
    var profs=(pf&&pf.users)?pf.users:{};
    var keys=Object.keys(users);
    if(!keys.length){root.innerHTML='<div class="xqc-empty">（暂无雪球数据）</div>';return;}
    root.innerHTML=keys.map(function(k,i){return userBlock(users[k],profs[k],i);}).join("");
    root.addEventListener("click",function(e){
      var b=e.target.closest("button[data-t]"); if(!b) return;
      var tr=document.getElementById("xqc-h"+b.getAttribute("data-t"));
      if(tr) tr.style.display=(tr.style.display==="none")?"":"none";
    });
  }

  function b64ToObj(b64){
    var bin=atob(b64.replace(/\s/g,"")), bytes=new Uint8Array(bin.length);
    for(var i=0;i<bin.length;i++) bytes[i]=bin.charCodeAt(i);
    return JSON.parse(new TextDecoder("utf-8").decode(bytes));
  }
  function tryUrl(url,isApi){
    return fetch(url,{cache:"no-store"}).then(function(r){
      if(!r.ok) throw new Error(r.status); return r.json();
    }).then(function(d){
      return isApi?(d&&d.content?b64ToObj(d.content):(function(){throw new Error("empty");})()):d;
    });
  }
  function first(urls){
    var i=0;
    function next(){
      if(i>=urls.length) return Promise.reject(new Error("all failed"));
      var u=urls[i++];
      return tryUrl(u[0],u[1]).catch(next);
    }
    return next();
  }

  // 兼容两种内联形态：{m,p} 双文档；或直接是 mentions 文档（build_my_preview.py 传的就是后者）
  if(window.__XQC_INLINE__){
    var I=window.__XQC_INLINE__;
    render(I.m||I, I.p||null);
    renderDaily(I.s||null);
    return;
  }
  Promise.all([
    first([[MENT_API,true],[MENT_CDN,false]]).catch(function(){return {users:{}};}),
    first([[PROF_PROXY,false],[PROF_API,true],[PROF_CDN,false]]).catch(function(){return {users:{}};}),
    first([[LATEST_PROXY,false],[LATEST_API,true],[LATEST_CDN,false]]).catch(function(){return null;})
  ]).then(function(r){
    renderDaily(r[2]);
    if((!r[0]||!r[0].users||!Object.keys(r[0].users).length) &&
       (!r[1]||!r[1].users||!Object.keys(r[1].users).length)){
      document.getElementById("xqc-root").innerHTML='<div class="xqc-empty">（雪球数据暂不可得）</div>';
      return;
    }
    render(r[0],r[1]);
  }).catch(function(){
    renderDaily(null);
    var root=document.getElementById("xqc-root");
    if(root) root.innerHTML='<div class="xqc-empty">（雪球数据暂不可得）</div>';
  });
})();
"""
