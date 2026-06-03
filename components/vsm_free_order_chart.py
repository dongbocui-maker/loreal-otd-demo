"""Free Order Creation (PLV/Internal via Weda) -- Automation Classification with As-Is / To-Be toggle.

Frontend-design skill applied:
- Typeface: Playfair Display + DM Mono
- Palette: multi-tier automation taxonomy (SYS-API/RPA/MAN-R/MAN-J/GATE for As-Is;
           AGENT-AI/RPA-BOT/MCP-AGENT/ONTO-GATE for To-Be)
- Node data injected via JSON data attribute to keep JS block pure ASCII
- Toggle button switches between As-Is current state and To-Be AI upgrade view
"""

import json
import streamlit as st
import streamlit.components.v1 as components

_NODES = [
    {
        "id": "start", "label": "WEDA\n自动建单", "sublabel": "ID 10",
        "x": 90, "y": 160, "as_is": "sys_api", "to_be": "rpa",
        "role": "System", "sys": "Weda", "prob": "100%", "rule_based": True,
        "desc": "订单在 Weda 中完成审批后状态自动流转，系统集成无人工干预",
        "pain": None,
        "agents": ["UA: Web Operation"],
        "mcp": ["weda:status.monitor"],
        "to_be_desc": "UA Web Operation 维持现有系统集成。要求100%准确率，不适合AI推理层介入。",
        "feasibility": "1.0",
        "fte_as_is": "0", "fte_to_be": "0",
    },
    {
        "id": "approve", "label": "CSR 点击\nApprove", "sublabel": "ID 20",
        "x": 300, "y": 160, "as_is": "rpa_candidate", "to_be": "rpa",
        "role": "CSR", "sys": "Weda", "prob": "100%", "rule_based": True,
        "desc": "CSR 在 Weda 中逐单点击 Approve 释放至 NEO。SOP固化，纯重复性操作，要求100%准确率",
        "pain": "逐单手动点击，无批量操作，高峰期易遗漏",
        "agents": ["UA: Web Operation"],
        "mcp": ["weda:order.batch_approve"],
        "to_be_desc": "RPA (UA: Web Operation)：批量扫描队列并自动 Approve。固化SOP、100%准确率要求，不适合Agentic AI。",
        "feasibility": "0.8",
        "fte_as_is": "0.13", "fte_to_be": "0.03",
    },
    {
        "id": "so", "label": "NEO 自动\n创建 SO", "sublabel": "ID 30",
        "x": 510, "y": 160, "as_is": "sys_api", "to_be": "rpa",
        "role": "System", "sys": "NEO", "prob": "100%", "rule_based": True,
        "desc": "Sales Order 在 NEO 中自动创建，全程无人工介入，100%规则驱动",
        "pain": None,
        "agents": ["UA: API Integration"],
        "mcp": ["neo:so.create"],
        "to_be_desc": "UA API Integration 维持现有自动化。Validation环节要求100%准确率，不引入AI推理。",
        "feasibility": "1.0",
        "fte_as_is": "0", "fte_to_be": "0",
    },
    {
        "id": "decision", "label": "CIQ /\nCSAR?", "sublabel": "ID 31",
        "x": 700, "y": 160, "as_is": "decision", "to_be": "rpa",
        "role": "System", "sys": "-", "prob": "1% / 99%", "rule_based": True,
        "desc": "决策节点：检查订单标志位判断是否涉及CIQ/CSAR。纯规则比对，100%准确率要求",
        "pain": None,
        "agents": ["UA: Data Reconciliation"],
        "mcp": ["neo:order.get_flags"],
        "to_be_desc": "RPA (UA: Data Reconciliation)：读取订单标志位与规则库比对。Validation不适合AI推理，必须100%确定性。",
        "feasibility": "1.0",
        "fte_as_is": "0", "fte_to_be": "0",
    },
    {
        "id": "warehouse", "label": "联系仓库\n虚发货", "sublabel": "ID 40",
        "x": 700, "y": 310, "as_is": "manual_judgment", "to_be": "agentic_ai",
        "role": "CSR", "sys": "Email", "prob": "1%", "rule_based": False,
        "desc": "CIQ/CSAR场景下，CSR判断虚发货方案并生成协调邮件通知仓库。需要推理+内容生成",
        "pain": "纯邮件沟通，协调耗时，无记录可追溯",
        "agents": ["OA: O2C Orchestrator Agent", "SA: Order Mgmt SA", "UA: Email Processing"],
        "mcp": ["email:draft_and_send", "wms:virtual_delivery.create", "ontology:rule.lookup"],
        "to_be_desc": "Agentic AI (OA+SA+Email Processing UA)：Agent推理虚发货方案，Ontology辅助查找CIQ规则，Email Processing UA生成标准化协调邮件内容。",
        "feasibility": "0.8",
        "fte_as_is": "0.04", "fte_to_be": "0.01",
    },
    {
        "id": "check", "label": "核对数量\n订单 vs 库存", "sublabel": "ID 50",
        "x": 920, "y": 310, "as_is": "rpa_candidate", "to_be": "rpa",
        "role": "CSR", "sys": "Weda", "prob": "100%", "rule_based": True,
        "desc": "CSR交叉核对订单数量与库存数量，确保完全一致。Validation环节，100%准确率要求",
        "pain": None,
        "agents": ["UA: Data Reconciliation"],
        "mcp": ["neo:order.get_qty", "wms:stock.get_qty"],
        "to_be_desc": "RPA (UA: Data Reconciliation)：自动拉取NEO订单量与WMS库存量规则比对，差异自动告警。Validation不适合AI，必须100%确定性。",
        "feasibility": "1.0",
        "fte_as_is": "0.03", "fte_to_be": "0",
    },
    {
        "id": "end_happy", "label": "END", "sublabel": "正常结束",
        "x": 890, "y": 160, "as_is": "end", "to_be": "keep",
        "role": "-", "sys": "-", "prob": "-", "rule_based": False,
        "desc": "正常路径：无 CIQ/CSAR，流程结束",
        "pain": None, "agents": [], "mcp": [], "to_be_desc": "-", "feasibility": "-",
        "fte_as_is": "-", "fte_to_be": "-",
    },
    {
        "id": "end_exc", "label": "END", "sublabel": "例外结束",
        "x": 1090, "y": 310, "as_is": "end", "to_be": "keep",
        "role": "-", "sys": "-", "prob": "-", "rule_based": False,
        "desc": "CIQ/CSAR 路径：数量核对完成，流程结束",
        "pain": None, "agents": [], "mcp": [], "to_be_desc": "-", "feasibility": "-",
        "fte_as_is": "-", "fte_to_be": "-",
    },
]

_EDGES = [
    {"from": "start",     "to": "approve",   "label": "",       "labelColor": None,      "curved": False},
    {"from": "approve",   "to": "so",        "label": "",       "labelColor": None,      "curved": False},
    {"from": "so",        "to": "decision",  "label": "",       "labelColor": None,      "curved": False},
    {"from": "decision",  "to": "end_happy", "label": "No 99%", "labelColor": "#3EBD93", "curved": False},
    {"from": "decision",  "to": "warehouse", "label": "Yes 1%", "labelColor": "#D95F3B", "curved": True},
    {"from": "warehouse", "to": "check",     "label": "",       "labelColor": None,      "curved": False},
    {"from": "check",     "to": "end_exc",   "label": "",       "labelColor": None,      "curved": False},
]

# Pure-ASCII JS block — Chinese strings come from JSON only
_JS = r"""
var DATA  = JSON.parse(document.getElementById('flow-data').textContent);
var NODES = DATA.nodes;
var EDGES = DATA.edges;

var C = {
  gold:'#b8862a', coral:'#c96442', green:'#2e7d52', cyan:'#2c7a9a',
  purple:'#7c3aed', amber:'#b8862a', text:'#1a1611', muted:'#9a8e82',
  border:'#e2d9ce', bg:'#f8f5f0'
};

var AS_IS_STYLE = {
  sys_api:         {fill:'#fffdf8', stroke:C.gold,   badge:'SYS-API',   bc:C.gold},
  rpa_candidate:   {fill:'#f0f7ff', stroke:C.cyan,   badge:'RPA?',      bc:C.cyan},
  manual_rule:     {fill:'#f0f4ff', stroke:'#4a70c8', badge:'MAN-R',    bc:'#4a70c8'},
  manual_judgment: {fill:'#fff5f0', stroke:C.coral,  badge:'MAN-J',     bc:C.coral},
  decision:        {fill:'#f0faf4', stroke:C.green,  badge:'GATE',      bc:C.green},
  end:             {fill:'#f8f5f0', stroke:'#c4b8aa', badge:'END',      bc:'#9a8e82'}
};
var TO_BE_STYLE = {
  agentic_ai:    {fill:'#f5f0ff', stroke:C.purple, badge:'AGENT-AI',  bc:C.purple},
  rpa:           {fill:'#f0f7ff', stroke:C.cyan,   badge:'RPA-BOT',   bc:C.cyan},
  mcp_agent:     {fill:'#f0faf4', stroke:C.green,  badge:'MCP-AGENT', bc:C.green},
  ontology_gate: {fill:'#fffdf0', stroke:C.amber,  badge:'ONTO-GATE', bc:C.amber},
  llm_agent:     {fill:'#fff5f0', stroke:C.coral,  badge:'LLM-AGENT', bc:C.coral},
  keep:          {fill:'#f8f5f0', stroke:'#c4b8aa', badge:'END',      bc:'#9a8e82'}
};
var MCP_ICONS = {
  'weda:order.list':'W:list','weda:order.approve_batch':'W:approve',
  'neo:order.get_flags':'N:flags','ontology:rule.evaluate':'O:eval',
  'email:send':'M:send','wms:virtual_delivery.create':'WMS:vdel',
  'teams:notify':'T:notify','neo:order.get_qty':'N:qty','wms:stock.get_qty':'WMS:qty'
};

var canvas = document.getElementById('flow');
var ctx = canvas.getContext('2d');
var DPR = window.devicePixelRatio || 1;
canvas.width  = 1160 * DPR; canvas.height = 400 * DPR;
canvas.style.width = '1160px'; canvas.style.height = '400px';
ctx.scale(DPR, DPR);

var mode = 'asis';

function drawLanes() {
  [{label:'SYSTEM',y:80,h:130,c:'rgba(184,134,42,0.04)'},
   {label:'CSR',y:210,h:160,c:'rgba(44,122,154,0.04)'}].forEach(function(l){
    ctx.fillStyle=l.c; ctx.fillRect(0,l.y,1160,l.h);
    ctx.strokeStyle='rgba(100,80,60,0.10)'; ctx.lineWidth=1;
    ctx.setLineDash([4,4]);
    ctx.beginPath(); ctx.moveTo(0,l.y); ctx.lineTo(1160,l.y); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font='8px monospace'; ctx.fillStyle='rgba(100,80,60,0.25)';
    ctx.textAlign='left'; ctx.fillText(l.label,6,l.y+12);
  });
}

var NW=108, NH=60;
function bounds(n){return{x:n.x-NW/2,y:n.y-NH/2,w:NW,h:NH};}
function findNode(id){return NODES.find(function(n){return n.id===id;});}
function getStyle(n){return mode==='tobe'?(TO_BE_STYLE[n.to_be]||TO_BE_STYLE.keep):(AS_IS_STYLE[n.as_is]||AS_IS_STYLE.end);}

function rr(x,y,w,h,r){
  ctx.beginPath();
  ctx.moveTo(x+r,y);ctx.lineTo(x+w-r,y);ctx.quadraticCurveTo(x+w,y,x+w,y+r);
  ctx.lineTo(x+w,y+h-r);ctx.quadraticCurveTo(x+w,y+h,x+w-r,y+h);
  ctx.lineTo(x+r,y+h);ctx.quadraticCurveTo(x,y+h,x,y+h-r);
  ctx.lineTo(x,y+r);ctx.quadraticCurveTo(x,y,x+r,y);ctx.closePath();
}

function drawEdge(e){
  var s=findNode(e.from),d=findNode(e.to);
  var col=e.labelColor||'#333';
  ctx.strokeStyle=col; ctx.lineWidth=1.5; ctx.setLineDash([]);
  var x1=s.x+NW/2,y1=s.y,x2=d.x-NW/2,y2=d.y;
  ctx.beginPath();
  if(s.x===d.x){ctx.moveTo(s.x,s.y+NH/2);ctx.lineTo(s.x,d.y-NH/2);}
  else if(y1!==y2){ctx.moveTo(x1,y1);ctx.bezierCurveTo(x1+40,y1,x2-40,y2,x2,y2);}
  else{ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);}
  ctx.stroke();
  ctx.fillStyle=col;
  ctx.beginPath();ctx.moveTo(x2,y2);ctx.lineTo(x2-8,y2-4);ctx.lineTo(x2-8,y2+4);ctx.closePath();ctx.fill();
  if(e.label){
    ctx.font='9px monospace';ctx.fillStyle=e.labelColor||C.muted;ctx.textAlign='center';
    ctx.fillText(e.label,(s.x+d.x)/2,Math.min(s.y,d.y)-10);
  }
}

function drawNode(n){
  var b=bounds(n),s=getStyle(n);
  // drop shadow (light mode)
  ctx.shadowColor='rgba(60,40,20,0.10)';ctx.shadowBlur=8;ctx.shadowOffsetY=2;
  rr(b.x,b.y,b.w,b.h,9);ctx.fillStyle=s.fill;ctx.fill();
  ctx.shadowBlur=0;ctx.shadowOffsetY=0;
  ctx.strokeStyle=s.stroke;ctx.lineWidth=1.5;rr(b.x,b.y,b.w,b.h,9);ctx.stroke();
  if(n.as_is==='decision'){
    ctx.strokeStyle=s.stroke;ctx.lineWidth=1;ctx.beginPath();
    ctx.moveTo(n.x,b.y+5);ctx.lineTo(b.x+b.w-5,n.y);
    ctx.lineTo(n.x,b.y+b.h-5);ctx.lineTo(b.x+5,n.y);ctx.closePath();ctx.stroke();
  }
  var lines=n.label.split('\n');
  ctx.fillStyle=C.text;ctx.textAlign='center';ctx.font='500 10px sans-serif';
  if(lines.length===2){ctx.fillText(lines[0],n.x,n.y-6);ctx.fillText(lines[1],n.x,n.y+7);}
  else{ctx.fillText(lines[0],n.x,n.y+4);}
  // Badge
  ctx.font='bold 7px monospace';
  var bw=ctx.measureText(s.badge).width+8;
  ctx.fillStyle=s.stroke+'22';
  if(ctx.roundRect){ctx.beginPath();ctx.roundRect(b.x+b.w-bw-3,b.y+3,bw,13,3);ctx.fill();}
  ctx.fillStyle=s.bc;ctx.textAlign='center';
  ctx.fillText(s.badge,b.x+b.w-bw/2-3,b.y+12);
  // Sublabel
  ctx.font='8px monospace';ctx.fillStyle=s.stroke;ctx.textAlign='center';
  ctx.fillText(n.sublabel,n.x,b.y+b.h+12);
  // Pain dot
  if(n.pain){ctx.beginPath();ctx.arc(b.x+b.w-6,b.y+6,3.5,0,Math.PI*2);ctx.fillStyle=C.coral;ctx.fill();}
  // MCP pills (to-be mode)
  if(mode==='tobe'&&n.mcp&&n.mcp.length>0){
    var pillY=b.y+b.h+20;
    ctx.font='7px monospace';
    var total=n.mcp.reduce(function(a,m){return a+ctx.measureText(MCP_ICONS[m]||m).width+10;},(n.mcp.length-1)*3);
    var sx=n.x-total/2;
    n.mcp.forEach(function(m){
      var lbl=MCP_ICONS[m]||m;
      ctx.font='7px monospace';
      var pw=ctx.measureText(lbl).width+8;
      ctx.fillStyle='rgba(168,85,247,0.15)';
      if(ctx.roundRect){ctx.beginPath();ctx.roundRect(sx,pillY,pw,12,3);ctx.fill();}
      ctx.strokeStyle='rgba(168,85,247,0.4)';ctx.lineWidth=0.5;
      if(ctx.roundRect){ctx.beginPath();ctx.roundRect(sx,pillY,pw,12,3);ctx.stroke();}
      ctx.fillStyle='#A855F7';ctx.textAlign='left';ctx.fillText(lbl,sx+4,pillY+9);
      sx+=pw+3;
    });
  }
}

function hitNode(mx,my){
  return NODES.find(function(n){var b=bounds(n);return mx>=b.x&&mx<=b.x+b.w&&my>=b.y&&my<=b.y+b.h;});
}

var tip=document.getElementById('tooltip');
canvas.addEventListener('mousemove',function(e){
  var rect=canvas.getBoundingClientRect();
  var scaleX=canvas.width/(rect.width*DPR),scaleY=canvas.height/(rect.height*DPR);
  var mx=(e.clientX-rect.left)*scaleX,my=(e.clientY-rect.top)*scaleY;
  var node=hitNode(mx,my);
  if(node){
    canvas.style.cursor='pointer';
    var s=getStyle(node);
    document.getElementById('tt-title').textContent=node.label.replace('\n',' ');
    var badge=document.getElementById('tt-badge');
    badge.textContent=s.badge;badge.style.color=s.bc;badge.style.borderColor=s.bc+'55';
    document.getElementById('tt-role').textContent=node.role;
    document.getElementById('tt-sys').textContent=node.sys;
    document.getElementById('tt-prob').textContent=node.prob;
    document.getElementById('tt-rule').textContent=node.rule_based?'Yes':'No';
    document.getElementById('tt-desc').textContent=node.desc;
    var pe=document.getElementById('tt-pain');
    if(node.pain){pe.textContent=node.pain;pe.style.display='block';}else{pe.style.display='none';}
    document.getElementById('tt-tobe-desc').textContent=node.to_be_desc;
    // Agents
    var ae=document.getElementById('tt-agents');
    if(node.agents&&node.agents.length>0){
      ae.innerHTML=node.agents.map(function(a){return'<span class="agent-pill">'+a+'</span>';}).join('');
      ae.style.display='flex';
    }else{ae.style.display='none';}
    // MCP calls
    var me=document.getElementById('tt-mcp');
    if(node.mcp&&node.mcp.length>0){
      me.innerHTML=node.mcp.map(function(m){return'<span class="mcp-pill">'+m+'</span>';}).join('');
      me.style.display='flex';
    }else{me.style.display='none';}
    // Feasibility
    var fe=document.getElementById('tt-feasibility');
    if(node.feasibility&&node.feasibility!=='-'){
      var pct=Math.round(parseFloat(node.feasibility)*100)+'%';
      fe.textContent='Feasibility: '+pct;fe.style.display='inline-block';
    }else{fe.style.display='none';}
    // Productivity row (per-node FTE)
    var pe2=document.getElementById('tt-prod');
    var ai=parseFloat(node.fte_as_is),bi=parseFloat(node.fte_to_be);
    if(!isNaN(ai)&&ai>0){
      document.getElementById('tt-prod-asis').textContent='As-Is '+ai.toFixed(2)+' FTE';
      document.getElementById('tt-prod-tobe').textContent='To-Be '+bi.toFixed(2)+' FTE';
      var sv=Math.round((1-bi/ai)*100);
      document.getElementById('tt-prod-save').textContent='-'+sv+'%';
      pe2.style.display='flex';
    }else{pe2.style.display='none';}
    document.getElementById('tt-tobe-section').style.display='block';
    tip.style.left=Math.min(e.clientX+14,window.innerWidth-310)+'px';
    tip.style.top=Math.min(e.clientY-10,window.innerHeight-320)+'px';
    tip.classList.add('visible');
  }else{canvas.style.cursor='default';tip.classList.remove('visible');}
});
canvas.addEventListener('mouseleave',function(){tip.classList.remove('visible');});

document.querySelectorAll('.mode-btn').forEach(function(btn){
  btn.addEventListener('click',function(){
    mode=btn.dataset.mode;
    document.querySelectorAll('.mode-btn').forEach(function(b){b.classList.remove('active');});
    btn.classList.add('active');
    var la=document.getElementById('legend-asis'),lt=document.getElementById('legend-tobe');
    if(mode==='tobe'){la.style.display='none';lt.style.display='flex';}
    else{la.style.display='flex';lt.style.display='none';}
    render();
  });
});

function render(){
  ctx.clearRect(0,0,1160,400);
  // Warm parchment background matching Anthropic light palette
  ctx.fillStyle='#f8f5f0';ctx.fillRect(0,0,1160,400);
  // Subtle top accent line
  var grad=ctx.createLinearGradient(0,0,1160,0);
  var accent=mode==='tobe'?C.purple:C.gold;
  grad.addColorStop(0,'transparent');grad.addColorStop(0.3,accent+'88');
  grad.addColorStop(0.7,accent+'88');grad.addColorStop(1,'transparent');
  ctx.fillStyle=grad;ctx.fillRect(0,0,1160,2);
  drawLanes();EDGES.forEach(drawEdge);NODES.forEach(drawNode);
}
render();

(function populateProductivity(){
  var totalAsIs=0,totalToBe=0,rpaSave=0,aiSave=0;
  NODES.forEach(function(n){
    var a=parseFloat(n.fte_as_is),b=parseFloat(n.fte_to_be);
    if(!isNaN(a)){totalAsIs+=a;}
    if(!isNaN(b)){totalToBe+=b;}
    if(!isNaN(a)&&!isNaN(b)&&a>b){
      var s=a-b;
      if(n.to_be==='rpa'){rpaSave+=s;}
      else if(n.to_be==='agentic_ai'){aiSave+=s;}
    }
  });
  var save=totalAsIs>0?(1-totalToBe/totalAsIs)*100:0;
  document.getElementById('prod-asis').textContent=totalAsIs.toFixed(2);
  document.getElementById('prod-tobe').textContent=totalToBe.toFixed(2);
  document.getElementById('prod-save').textContent=Math.round(save)+'%';
  document.getElementById('prod-asis-sub').textContent='FTE / month  ~'+Math.round(totalAsIs*160)+'h';
  document.getElementById('prod-tobe-sub').textContent='FTE / month  ~'+Math.round(totalToBe*160)+'h';
  var totalSave=rpaSave+aiSave;
  var rpaPct=totalSave>0?Math.round(rpaSave/totalSave*100):0;
  var aiPct=100-rpaPct;
  document.getElementById('prod-mix').textContent='RPA '+rpaPct+'%  /  Agentic AI '+aiPct+'%';
  document.getElementById('prod-bar-fill').style.width=Math.round(save)+'%';
  document.getElementById('prod-mix-sub').textContent='Savings: '+rpaSave.toFixed(2)+' FTE RPA + '+aiSave.toFixed(2)+' FTE Agentic';
})();
"""


def _build_html(nodes_json: str, edges_json: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8"/>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=DM+Mono:wght@300;400&display=swap');
  *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0;}}
  :root{{--bg:#f8f5f0;--bg-card:#ffffff;--bg-soft:#f2ede6;--border:#e2d9ce;
        --gold:#b8862a;--coral:#c96442;--green:#2e7d52;--cyan:#2c7a9a;
        --purple:#7c3aed;--amber:#b8862a;--text:#1a1611;--muted:#9a8e82;}}
  body{{background:var(--bg);
        font-family:'DM Sans','Inter',sans-serif;color:var(--text);
        border-radius:14px;overflow:hidden;
        border:1px solid var(--border);}}
  .chart-header{{padding:16px 26px 13px;border-bottom:1px solid var(--border);
    display:flex;align-items:center;gap:14px;background:var(--bg-card);}}
  .chart-title{{font-family:'Fraunces','Playfair Display',serif;font-size:17px;
    font-weight:400;color:var(--text);letter-spacing:-0.02em;}}
  .chart-title span{{color:var(--gold);}}
  .chart-meta{{font-family:'DM Mono',monospace;font-size:9px;color:var(--muted);
    letter-spacing:0.12em;text-transform:uppercase;margin-top:3px;}}
  .mode-toggle{{display:flex;gap:3px;margin-left:auto;background:var(--bg-soft);
    border:1px solid var(--border);border-radius:8px;padding:3px;}}
  .mode-btn{{font-family:'DM Mono',monospace;font-size:9px;letter-spacing:0.1em;
    text-transform:uppercase;padding:5px 12px;border-radius:5px;
    border:1px solid transparent;background:transparent;color:var(--muted);
    cursor:pointer;transition:all 0.2s;}}
  .mode-btn:hover{{color:var(--text);}}
  .mode-btn.active[data-mode="asis"]{{background:#fff8ec;border-color:var(--gold);color:var(--gold);}}
  .mode-btn.active[data-mode="tobe"]{{background:#f5f0ff;border-color:var(--purple);color:var(--purple);}}
  .legend{{display:flex;flex-wrap:wrap;gap:8px 18px;padding:9px 26px;
    border-bottom:1px solid var(--border);background:var(--bg-soft);}}
  .legend-set{{display:flex;flex-wrap:wrap;gap:8px 18px;}}
  .legend-item{{display:flex;align-items:center;gap:6px;font-size:10px;
    color:var(--muted);font-family:'DM Mono',monospace;letter-spacing:0.05em;}}
  .lbadge{{font-size:8px;font-family:'DM Mono',monospace;font-weight:500;
    padding:1px 6px;border-radius:3px;border:1px solid;background:#fff;}}
  .canvas-wrap{{overflow-x:auto;padding:5px 26px 14px;background:var(--bg);}}
  canvas#flow{{display:block;border-radius:8px;}}
  .tooltip{{position:fixed;background:#ffffff;border:1px solid var(--border);border-radius:12px;
    padding:13px 15px;max-width:300px;pointer-events:none;opacity:0;
    transition:opacity 0.15s ease;z-index:999;
    box-shadow:0 8px 32px rgba(60,40,20,0.12),0 2px 8px rgba(60,40,20,0.06);}}
  .tooltip.visible{{opacity:1;}}
  .tt-title{{font-family:'Fraunces','Playfair Display',serif;font-size:13px;font-weight:400;
    margin-bottom:7px;color:var(--text);letter-spacing:-0.01em;}}
  .tt-badge{{display:inline-block;font-family:'DM Mono',monospace;font-size:9px;
    font-weight:500;letter-spacing:0.1em;padding:1px 7px;border-radius:4px;
    background:var(--bg-soft);margin-bottom:7px;border:1px solid;}}
  .tt-row{{display:flex;gap:8px;font-size:11px;margin-bottom:3px;font-family:'DM Mono',monospace;}}
  .tt-key{{color:var(--muted);min-width:68px;}}
  .tt-val{{color:var(--text);}}
  .tt-desc{{margin-top:7px;font-size:11px;color:#6b6055;line-height:1.55;
    border-top:1px solid var(--border);padding-top:7px;}}
  .tt-pain{{margin-top:6px;font-size:11px;color:var(--coral);
    background:#fff5f0;border:1px solid #e8c0a8;border-radius:6px;
    padding:5px 8px;line-height:1.5;}}
  .tt-tobe-section{{margin-top:8px;border-top:1px solid var(--border);padding-top:7px;}}
  .tt-tobe-label{{font-family:'DM Mono',monospace;font-size:9px;letter-spacing:0.1em;
    color:var(--purple);text-transform:uppercase;margin-bottom:5px;}}
  .tt-tobe-desc{{font-size:11px;color:#5a4a7a;line-height:1.55;margin-bottom:6px;}}
  .tt-agents{{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:5px;}}
  .agent-pill{{font-family:'DM Mono',monospace;font-size:9px;
    background:#eff8fb;color:var(--cyan);
    border:1px solid #a8d8e8;border-radius:4px;padding:1px 6px;}}
  .tt-mcp{{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:5px;}}
  .mcp-pill{{font-family:'DM Mono',monospace;font-size:9px;
    background:#f5f0ff;color:var(--purple);
    border:1px solid #c8a8f0;border-radius:4px;padding:1px 6px;}}
  .tt-feasibility{{font-family:'DM Mono',monospace;font-size:9px;
    background:#edf7f1;color:var(--green);
    border:1px solid #a8d8b8;border-radius:4px;padding:1px 7px;}}
  .tt-prod{{display:flex;gap:6px;align-items:center;margin-top:7px;
    background:#edf7f1;border:1px solid #a8d8b8;
    border-radius:6px;padding:5px 8px;font-family:'DM Mono',monospace;font-size:10px;}}
  .tt-prod-asis{{color:var(--coral);}}
  .tt-prod-arrow{{color:var(--muted);}}
  .tt-prod-tobe{{color:var(--green);}}
  .tt-prod-save{{margin-left:auto;background:#d0f0dc;
    color:var(--green);border-radius:4px;padding:1px 6px;font-weight:600;}}
  .overview-section{{margin:14px 26px;background:var(--bg-card);
    border:1px solid var(--border);border-radius:10px;padding:14px 18px;
    border-top:2px solid var(--gold);
    box-shadow:0 2px 8px rgba(60,40,20,0.05);}}
  .overview-tag{{font-family:'DM Mono',monospace;font-size:9px;letter-spacing:0.18em;
    color:var(--gold);text-transform:uppercase;margin-bottom:6px;}}
  .overview-title{{font-family:'Fraunces','Playfair Display',serif;font-size:15px;
    font-weight:400;color:var(--text);margin-bottom:6px;letter-spacing:-0.01em;}}
  .overview-body{{font-size:12px;color:#6b6055;line-height:1.65;}}
  .overview-meta{{display:flex;gap:18px;margin-top:9px;font-family:'DM Mono',monospace;
    font-size:9px;color:var(--muted);flex-wrap:wrap;border-top:1px solid var(--border);
    padding-top:8px;}}
  .overview-meta span b{{color:var(--text);font-weight:400;}}
  .prod-section{{padding:0 26px 18px;}}
  .prod-card{{background:var(--bg-card);border:1px solid #a8d8b8;border-radius:10px;
    padding:14px 20px;display:grid;grid-template-columns:1fr 1fr 1fr 1.2fr;gap:18px;
    border-top:2px solid var(--green);
    box-shadow:0 2px 8px rgba(60,40,20,0.05);}}
  .prod-label{{font-family:'DM Mono',monospace;font-size:9px;letter-spacing:0.15em;
    color:var(--muted);text-transform:uppercase;margin-bottom:5px;}}
  .prod-value{{font-family:'Fraunces','Playfair Display',serif;font-size:26px;
    font-weight:300;line-height:1.1;letter-spacing:-0.03em;}}
  .prod-value.asis{{color:var(--coral);}}
  .prod-value.tobe{{color:var(--green);}}
  .prod-value.save{{color:var(--green);}}
  .prod-value.bar{{font-size:11px;font-family:'DM Mono',monospace;font-weight:400;
    color:var(--muted);}}
  .prod-sub{{font-family:'DM Mono',monospace;font-size:10px;
    color:var(--muted);margin-top:3px;}}
  .prod-bar-wrap{{margin-top:8px;height:5px;background:#e8f5ee;border-radius:3px;
    overflow:hidden;border:1px solid #c0e0cc;}}
  .prod-bar-fill{{height:100%;background:linear-gradient(90deg,#2e7d52,#44a872);}}
  .pain-section{{padding:0 26px 18px;display:grid;grid-template-columns:1fr 1fr;gap:10px;}}
  .pain-card{{background:#fff8f5;border:1px solid #e8c0a8;border-radius:10px;
    padding:11px 13px;border-top:2px solid var(--coral);}}
  .pain-card-tag{{font-family:'DM Mono',monospace;font-size:9px;letter-spacing:0.1em;
    color:var(--coral);margin-bottom:4px;}}
  .pain-card-title{{font-family:'Fraunces','Playfair Display',serif;font-size:12px;
    font-weight:400;color:var(--text);margin-bottom:5px;}}
  .pain-card-body{{font-size:11px;color:#6b6055;line-height:1.6;}}
  .onto-note{{margin:0 26px 22px;background:#eef4fb;
    border:1px solid #a8c8e8;border-radius:10px;padding:12px 16px;
    font-size:11px;color:#3a5a7a;line-height:1.7;border-top:2px solid var(--cyan);}}
  .onto-note b{{color:#2c5f8a;}}
  code{{background:#f0f4ff;color:#5a3a9a;padding:1px 5px;border-radius:4px;
    font-family:'DM Mono',monospace;font-size:10px;border:1px solid #c8b8f0;}}
</style>
</head>
<body>
<script id="flow-data" type="application/json">
{{"nodes":{nodes_json},"edges":{edges_json}}}
</script>

<div class="chart-header">
  <div>
    <div class="chart-title">Free Order Creation &mdash; <span>PLV / Internal via Weda</span></div>
    <div class="chart-meta">VSM File 3 &middot; Automation Classification &middot; As-Is vs To-Be AI</div>
  </div>
  <div class="mode-toggle">
    <button class="mode-btn active" data-mode="asis">&#9679; As-Is</button>
    <button class="mode-btn"        data-mode="tobe">&#10024; To-Be AI</button>
  </div>
</div>

<div class="overview-section">
  <div class="overview-tag">Process Overview</div>
  <div class="overview-title">PLV / Internal Free Order &mdash; 自动建单与 CIQ/CSAR 例外协调</div>
  <div class="overview-body">
    Free Order（PLV 礼品订单 / Internal 内部订单）由 Weda 完成建单审批后流转至 CSR，
    CSR 点击 Approve 释放至 NEO 触发 SO 自动创建。99% 订单走标准路径自动闭环；
    1% 触发 CIQ/CSAR 异常路径，需 CSR 与仓库邮件协调虚发货并人工核对订单 vs 库存数量。
    痛点集中在 ID 20 逐单点击（无批量）与 ID 40 邮件协调（无审计链）。
  </div>
  <div class="overview-meta">
    <span>SOURCE: <b>VSM Template &middot; Free Order Creation - PLV / Internal via Weda</b></span>
    <span>STAKEHOLDERS: <b>CSR &middot; Warehouse</b></span>
    <span>VOLUME: <b>~1% CIQ/CSAR exceptions</b></span>
    <span>FTE: <b>0.20 (As-Is)</b></span>
  </div>
</div>

<div class="legend">
  <div class="legend-set" id="legend-asis">
    <div class="legend-item"><span class="lbadge" style="color:#C9A84C;border-color:#C9A84C;">SYS-API</span>System Integration</div>
    <div class="legend-item"><span class="lbadge" style="color:#22D3EE;border-color:#22D3EE;">RPA?</span>RPA Candidate</div>
    <div class="legend-item"><span class="lbadge" style="color:#D95F3B;border-color:#D95F3B;">MAN-J</span>Manual (Judgment)</div>
    <div class="legend-item"><span class="lbadge" style="color:#3EBD93;border-color:#3EBD93;">GATE</span>Decision Gate</div>
  </div>
  <div class="legend-set" id="legend-tobe" style="display:none;">
    <div class="legend-item"><span class="lbadge" style="color:#A855F7;border-color:#A855F7;">AGENT-AI</span>Agentic AI</div>
    <div class="legend-item"><span class="lbadge" style="color:#22D3EE;border-color:#22D3EE;">RPA-BOT</span>RPA Bot</div>
    <div class="legend-item"><span class="lbadge" style="color:#3EBD93;border-color:#3EBD93;">MCP-AGENT</span>MCP Agent</div>
    <div class="legend-item"><span class="lbadge" style="color:#F59E0B;border-color:#F59E0B;">ONTO-GATE</span>Ontology Gate</div>
  </div>
</div>

<div class="canvas-wrap">
  <canvas id="flow" width="1160" height="400"></canvas>
</div>

<div class="prod-section">
  <div class="prod-card">
    <div>
      <div class="prod-label">As-Is Total</div>
      <div class="prod-value asis" id="prod-asis">&mdash;</div>
      <div class="prod-sub" id="prod-asis-sub">FTE / month</div>
    </div>
    <div>
      <div class="prod-label">To-Be Total</div>
      <div class="prod-value tobe" id="prod-tobe">&mdash;</div>
      <div class="prod-sub" id="prod-tobe-sub">FTE / month</div>
    </div>
    <div>
      <div class="prod-label">Productivity Gain</div>
      <div class="prod-value save" id="prod-save">&mdash;</div>
      <div class="prod-sub">FTE saved by automation</div>
    </div>
    <div>
      <div class="prod-label">Coverage Mix</div>
      <div class="prod-value bar" id="prod-mix">RPA &middot; Agentic AI</div>
      <div class="prod-bar-wrap"><div class="prod-bar-fill" id="prod-bar-fill" style="width:0%;"></div></div>
      <div class="prod-sub" id="prod-mix-sub">savings distribution</div>
    </div>
  </div>
</div>

<div class="pain-section">
  <div class="pain-card">
    <div class="pain-card-tag">ID 20 &middot; RPA Candidate &rarr; RPA-BOT</div>
    <div class="pain-card-title">Approve 无法批量操作</div>
    <div class="pain-card-body">UA Web Operation：<code>weda:order.batch_approve</code> 批量扫描队列自动释放。SOP 固化、100% 准确率要求，适合 RPA 而非 AI 推理。</div>
  </div>
  <div class="pain-card">
    <div class="pain-card-tag">ID 40 &middot; Manual Judgment &rarr; AGENT-AI</div>
    <div class="pain-card-title">CIQ/CSAR 虚发货协调</div>
    <div class="pain-card-body">OA + SA + Email Processing UA：Agent 推理虚发货方案，<code>ontology:rule.lookup</code> 查找 CIQ 规则，<code>email:draft_and_send</code> 生成协调邮件。Ontology 提供可审计决策路径。</div>
  </div>
</div>

<div class="onto-note">
  <b>To-Be 升级原则：</b>&nbsp;
  <b>RPA</b>（ID 20 / 31 / 50）适用于 SOP 固化、要求 100% 准确率的 Validation 步骤，不引入 AI 推理层。
  <b>Agentic AI</b>（ID 40）适用于需要推理与内容生成的判断型环节——Agent 调用
  <code>ontology:rule.lookup</code> 查找 CIQ 规则，<code>email:draft_and_send</code> 生成协调邮件。
  Ontology 作为辅助层提供可追溯的决策路径，是 Ontology Agent 优于纯 LLM 的关键差异。
</div>

<div id="tooltip" class="tooltip">
  <div class="tt-title" id="tt-title"></div>
  <div><span class="tt-badge" id="tt-badge"></span></div>
  <div class="tt-row"><span class="tt-key">Role</span><span class="tt-val" id="tt-role"></span></div>
  <div class="tt-row"><span class="tt-key">System</span><span class="tt-val" id="tt-sys"></span></div>
  <div class="tt-row"><span class="tt-key">Prob</span><span class="tt-val" id="tt-prob"></span></div>
  <div class="tt-row"><span class="tt-key">Rule-Based</span><span class="tt-val" id="tt-rule"></span></div>
  <div class="tt-desc" id="tt-desc"></div>
  <div class="tt-pain" id="tt-pain" style="display:none"></div>
  <div class="tt-tobe-section" id="tt-tobe-section">
    <div class="tt-tobe-label">&#10024; To-Be AI Upgrade</div>
    <div class="tt-tobe-desc" id="tt-tobe-desc"></div>
    <div class="tt-agents" id="tt-agents"></div>
    <div class="tt-mcp" id="tt-mcp"></div>
    <span class="tt-feasibility" id="tt-feasibility"></span>
    <div class="tt-prod" id="tt-prod" style="display:none;">
      <span class="tt-prod-asis" id="tt-prod-asis"></span>
      <span class="tt-prod-arrow">&rarr;</span>
      <span class="tt-prod-tobe" id="tt-prod-tobe"></span>
      <span class="tt-prod-save" id="tt-prod-save"></span>
    </div>
  </div>
</div>

<script>
{_JS}
</script>
</body>
</html>"""


def render_free_order_flowchart():
    nodes_json = json.dumps(_NODES, ensure_ascii=True)
    edges_json = json.dumps(_EDGES, ensure_ascii=True)
    html = _build_html(nodes_json, edges_json)

    st.markdown(
        "<div style='font-size:11px;color:#6B6459;letter-spacing:2px;"
        "text-transform:uppercase;margin-bottom:10px;'>"
        "PROCESS INTELLIGENCE &nbsp;&middot;&nbsp; FREE ORDER CREATION "
        "&nbsp;&middot;&nbsp; AUTOMATION CLASSIFICATION</div>",
        unsafe_allow_html=True,
    )
    components.html(html, height=1180, scrolling=False)
