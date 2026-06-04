"""Tab 5 — Workflow to Dynamic KB Builder
Phase 1: Design Principles + Steps 0-3 (Upload, Extract, Group, Connect)
"""

import sys
import os
import io
import json
import math
import re
import time
import subprocess
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

# ── path helpers ─────────────────────────────────────────────────────────────
PROJ_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SLIDES_DIR = os.path.join(PROJ_ROOT, "slides")
BUILDER_API = os.path.join(SLIDES_DIR, "builder_api.py")

# ── colour tokens (match PPT design system) ───────────────────────────────────
SAGE_HEX   = "#7C9B6E"
LILAC_HEX  = "#8E7CA8"
OLIVE_HEX  = "#8A7B4F"
PEACH_HEX  = "#D08B5E"

# ── heuristic keyword lists for auto-extraction ───────────────────────────────
PEOPLE_KW  = ["csr","officer","customer","kam","ams","manager","team","ar","controller",
               "credit","sales","finance","logistics","3pl","bank","dealer","distributor"]
ACTION_KW  = ["apply","release","reconcile","raise","place","check","approve","block",
               "escalate","ship","invoice","receive","review","validate","confirm","process",
               "submit","notify","update","resolve","follow"]
THINGS_KW  = ["order","evidence","policy","tag","ticket","report","limit","application",
               "contract","data","document","form","record","block","status","master",
               "system","platform","neo","sap","wms","weda","email","attachment"]

STEREO_PEOPLE  = ["Kind","RoleMixin","Role","Phase","Subkind"]
STEREO_ACTIONS = ["ACTION","Event","Activity","Process"]
STEREO_THINGS  = ["Resource","Commitment","Policy","Quality","System","Phase","Artifact"]

VERBS = ["performs","applies to","triggered by","requires","tagged as",
         "owns","overrides","escalates to","produces","supersedes"]

DEFAULT_CQS = [
    ("CQ-01","Who performed this action, and on which order?"),
    ("CQ-02","Which rule or policy triggered the block?"),
    ("CQ-03","What evidence was required to release the block?"),
    ("CQ-04","Who is accountable when the block cannot be auto-resolved?"),
]
DEFAULT_OPS = [
    ("performs",       "PROV-O.wasAssociatedWith"),
    ("appliesTo",      "REA.Duality"),
    ("triggeredBy",    "REA.PolicyDuality"),
    ("requires",       "PROV-O.wasDerivedFrom"),
    ("taggedAs",       "REA.Type"),
    ("overridesLimit", "REA.Override"),
]
DEFAULT_SHACL = [
    {"num":"01","text":"Special tag overrides computed rule limit","scenario":"Scenario A"},
    {"num":"02","text":"Manual release requires attached evidence document","scenario":"Scenario B"},
    {"num":"03","text":"Group allocation required on partial payment","scenario":"Scenario C"},
    {"num":"04","text":"Data interface freshness must be within threshold","scenario":"Scenario C"},
]

# ── Tbox rules (Step 3) ───────────────────────────────────────────────────────
# Three layers of rules, each derived from a workflow step.
# Layer 1 = Business Rule  (human-readable IF/THEN)
# Layer 2 = SHACL          (machine-validated constraint)
# Layer 3 = OWL            (class equivalence / inheritance)

DEFAULT_BUSINESS_RULES = [
    {
        "id": "R_CREDIT_001",
        "name": "信用额度校验",
        "when": "creditExposure > creditLimit",
        "then": "block the order",
        "actor": "Credit System",
        "source": "VSM-OV-CREDIT-03",
    },
    {
        "id": "R_CREDIT_019",
        "name": "信用提前释放",
        "when": "creditState = PendingCash  AND  customer.creditLimit ≥ pendingAmount",
        "then": "escalate to Credit Manager  (deadline: ship-time − 30 min)",
        "actor": "Credit Manager (王经理)",
        "source": "VSM-OV-CREDIT-07",
    },
    {
        "id": "R_CREDIT_023",
        "name": "同日多单聚合",
        "when": "customer.orderCount(today) > 1",
        "then": "aggregate orders, re-evaluate credit, possibly re-block",
        "actor": "Credit Team",
        "source": "VSM-OV-CREDIT-14",
    },
    {
        "id": "R_CREDIT_032",
        "name": "Special Attention 客户",
        "when": "customer.tag = SpecialAttention",
        "then": "override default limit, use credit team override value",
        "actor": "Credit Team",
        "source": "VSM-OV-CREDIT-22",
    },
]

DEFAULT_SHACL_RULES = [
    {
        "id": "SH_001",
        "name": "Credit State Validation",
        "applies_to": "every SalesOrder",
        "must_have": "creditState ∈ { Cleared, PendingCash, Blocked }",
        "fail_msg": "Invalid credit state — order cannot proceed",
        "severity": "Violation",
        "source": "VSM-OV-CREDIT-09",
    },
    {
        "id": "SH_002",
        "name": "Approver Required for Block",
        "applies_to": "every BlockedOrder",
        "must_have": "approver — at least one",
        "fail_msg": "Blocked order missing approver — audit gap",
        "severity": "Violation",
        "source": "VSM-OV-CREDIT-11",
    },
    {
        "id": "SH_003",
        "name": "Service Order Threshold",
        "applies_to": "every ServiceOrder",
        "must_have": "amount ≥ CNY 20",
        "fail_msg": "Below service order minimum — skip credit check",
        "severity": "Warning",
        "source": "VSM-SF-12",
    },
]

DEFAULT_OWL_RULES = [
    {
        "id": "OWL_001",
        "name": "KA 客户子类",
        "logic": "KACustomer ≡ Customer ⊓ (channel = 'KA')",
        "plain": "凡是 channel 为 KA 的客户，自动归类为 KACustomer，无需手工标记。",
        "inferred_for": "屈臣氏 · 丝芙兰 · 万宁",
        "source": "VSM-MASTER-DATA-04",
    },
    {
        "id": "OWL_002",
        "name": "已清账订单等价",
        "logic": "PaidOrder ≡ Order ⊓ (paymentStatus = 'Cleared')",
        "plain": "订单只要 paymentStatus = Cleared，系统自动识别为 PaidOrder，可被信用规则直接放行。",
        "inferred_for": "All orders with paymentStatus = Cleared",
        "source": "VSM-OV-CREDIT-15",
    },
]

# ── state helpers ─────────────────────────────────────────────────────────────

def _init():
    defaults = {
        "kb_step": 0,
        "kb_source_text": "",
        "kb_source_slides": [],
        "kb_process_name": "",
        "kb_people":  [],
        "kb_actions": [],
        "kb_things":  [],
        "kb_people_groups":  [],
        "kb_actions_groups": [],
        "kb_things_groups":  [],
        "kb_shacl":   list(DEFAULT_SHACL),
        "kb_edges":   [],
        "kb_cqs":     list(DEFAULT_CQS),
        "kb_ops":     list(DEFAULT_OPS),
        "kb_business_rules": [dict(r) for r in DEFAULT_BUSINESS_RULES],
        "kb_shacl_rules":    [dict(r) for r in DEFAULT_SHACL_RULES],
        "kb_owl_rules":      [dict(r) for r in DEFAULT_OWL_RULES],
        "kb_changelog": [],
        "kb_generated": {},
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def _log(step: int, action: str):
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state["kb_changelog"].append({"ts": ts, "step": step, "action": action})

def _reset():
    keys = [k for k in st.session_state if k.startswith("kb_")]
    for k in keys:
        del st.session_state[k]

# ── text extraction ───────────────────────────────────────────────────────────

def _walk_shapes(shapes):
    """Recursively yield (shape, depth, parent_group) — descends into GroupShapes."""
    for sh in shapes:
        yield sh, None
        if hasattr(sh, "shapes"):
            try:
                for inner, _ in _walk_shapes(sh.shapes):
                    yield inner, sh
            except Exception:
                continue

def _shape_text(sh) -> str:
    if not getattr(sh, "has_text_frame", False):
        return ""
    try:
        parts = [p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip()]
        return " ".join(parts)
    except Exception:
        return ""

def _extract_swimlanes_from_pptx(prs) -> list:
    """Extract swimlane labels from left-edge non-step shapes.
    Returns list of {'label': str, 'y': float} sorted by y."""
    import re
    STEP_RE = re.compile(r'^\s*\d{1,4}[\.\)]\s*', re.DOTALL)
    lanes = []
    seen = set()
    for slide in prs.slides:
        for sh in slide.shapes:
            if hasattr(sh, 'shapes'):
                continue  # skip groups
            if not getattr(sh, 'has_text_frame', False):
                continue
            try:
                x = sh.left.inches  if sh.left  is not None else 99
                y = sh.top.inches   if sh.top    is not None else 0
            except Exception:
                continue
            if x > 2.0:
                continue
            t = ' '.join(p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip())
            t = t.replace('|', ' ').strip()
            if not t or len(t) < 4:
                continue
            if STEP_RE.match(t):
                continue
            if t.lower().startswith(('order val', 'l\'oréal', 'loreal')):
                continue
            key = t[:30].lower()
            if key not in seen:
                seen.add(key)
                lanes.append({'label': t[:60], 'y': float(y)})
    lanes.sort(key=lambda l: l['y'])
    return lanes


def _extract_text(uploaded):
    """Return (raw_text, slides_text, structured_groups)
    structured_groups = [{id, label, role, system, x, y}, ...] — VSM step boxes from PPTX groups.
    """
    fname = uploaded.name.lower()
    try: uploaded.seek(0)
    except Exception: pass
    raw = uploaded.read()
    try: uploaded.seek(0)
    except Exception: pass

    if not raw:
        return "[Empty file or stream already consumed]", [], []

    if fname.endswith(".pptx"):
        try:
            from pptx import Presentation
            prs = Presentation(io.BytesIO(raw))
            slides_text = []
            full_text  = []
            groups_out = []

            # regex to recognise a step-id line like "120. Place order in ..."
            STEP_ID_RE = re.compile(r"^\s*(\d{1,4})[\.\)]\s*(.+)$", re.DOTALL)

            for i, slide in enumerate(prs.slides, 1):
                parts = []
                # — flat text per slide (for bucket extraction)
                for sh, _ in _walk_shapes(slide.shapes):
                    t = _shape_text(sh)
                    if t:
                        parts.append(t)

                # — structured groups: find GroupShapes whose first child matches "NNN. label"
                for sh in slide.shapes:
                    if not hasattr(sh, "shapes"):
                        continue
                    inner_texts = []
                    try:
                        inner_texts = [_shape_text(c) for c in sh.shapes if _shape_text(c)]
                    except Exception:
                        continue
                    if not inner_texts:
                        continue
                    m = STEP_ID_RE.match(inner_texts[0])
                    if not m:
                        continue
                    sid, label = m.group(1), m.group(2).replace("|", "·").strip()
                    role   = inner_texts[1] if len(inner_texts) > 1 else None
                    system = inner_texts[2] if len(inner_texts) > 2 else None
                    try:
                        x = sh.left.inches if sh.left is not None else 0
                        y = sh.top.inches  if sh.top  is not None else 0
                    except Exception:
                        x, y = 0, 0
                    groups_out.append({
                        "id":     int(sid),
                        "label":  label[:70],
                        "role":   (role[:24] if role else None),
                        "system": (system[:24] if system else None),
                        "x":      float(x),
                        "y":      float(y),
                    })

                txt = "\n".join(parts)
                slides_text.append((i, txt))
                full_text.append(txt)

            # also catch top-level shapes that match "NNN. label" but aren't in a group
            for slide in prs.slides:
                seen_ids = {g["id"] for g in groups_out}
                for sh in slide.shapes:
                    if hasattr(sh, "shapes"):
                        continue
                    t = _shape_text(sh)
                    m = STEP_ID_RE.match(t) if t else None
                    if m:
                        sid = int(m.group(1))
                        if sid in seen_ids: continue
                        try:
                            x = sh.left.inches if sh.left is not None else 0
                            y = sh.top.inches  if sh.top  is not None else 0
                        except Exception:
                            x, y = 0, 0
                        groups_out.append({
                            "id":     sid,
                            "label":  m.group(2).replace("|","·").strip()[:70],
                            "role":   None,
                            "system": None,
                            "x":      float(x),
                            "y":      float(y),
                        })

            # sort by VSM step id
            groups_out.sort(key=lambda g: g["id"])

            # extract swimlane labels
            swimlanes = _extract_swimlanes_from_pptx(prs)

            return "\n\n".join(full_text), slides_text, groups_out, swimlanes
        except Exception as e:
            return f"[PPTX parse error: {e}]", [], [], []

    if fname.endswith(".pdf"):
        try:
            from pdfminer.high_level import extract_text as pdf_extract
            text = pdf_extract(io.BytesIO(raw))
            return text, [(1, text)], [], []
        except Exception as e:
            return f"[PDF parse error — install pdfminer.six: {e}]", [], [], []

    text = raw.decode("utf-8", errors="replace")
    return text, [(1, text)], [], []

# ── workflow diagram parser + renderer ────────────────────────────────────────

# regex patterns to detect workflow steps in flat text
_STEP_PATTERNS = [
    re.compile(r"(?:step|id)\s*[#:.\-]?\s*(\d+)\s*[—\-·:.]?\s*(.{3,80})", re.IGNORECASE),
    re.compile(r"^(\d{1,3})[\.)]\s+(.{3,80})$"),
]

_ROLE_KW = {
    "csr": ("CSR", SAGE_HEX),
    "officer": ("Credit Officer", SAGE_HEX),
    "credit": ("Credit", SAGE_HEX),
    "ams": ("AMS", SAGE_HEX),
    "kam": ("KAM", SAGE_HEX),
    "customer": ("Customer", LILAC_HEX),
    "system": ("System", OLIVE_HEX),
    "oms": ("OMS", OLIVE_HEX),
    "sap": ("SAP", OLIVE_HEX),
    "ar": ("AR", SAGE_HEX),
}

def _detect_role(text: str):
    """Pick a role tag based on keywords in the step text."""
    low = text.lower()
    for kw, (label, color) in _ROLE_KW.items():
        if kw in low:
            return label, color
    return None, None

def _assign_swimlanes(groups: list, swimlanes: list) -> list:
    """Assign each step to a swimlane based on y-coordinate proximity."""
    if not swimlanes:
        return groups
    # Build lane boundaries: each lane covers from its y to next lane's y
    # Steps whose y is closest to a lane header are assigned to that lane
    for step in groups:
        sy = step.get("y", 0)
        best_lane = swimlanes[0]["label"]
        best_dist = abs(sy - swimlanes[0]["y"])
        for lane in swimlanes[1:]:
            d = abs(sy - lane["y"])
            if d < best_dist:
                best_dist = d
                best_lane = lane["label"]
        step["lane"] = best_lane
    return groups


def _parse_workflow_steps(text: str, slides: list, groups: list = None, swimlanes: list = None) -> list:
    """Parse uploaded document into a list of workflow steps.
    Returns list of {'id', 'label', 'role', 'role_color', 'system'}.
    Priority: structured PPTX groups → regex on flat text → slide-based fallback."""
    steps = []
    seen_ids = set()

    # ── Strategy 1 (best) — structured PPTX groups (VSM-style boxes)
    if groups:
        if swimlanes:
            groups = _assign_swimlanes(groups, swimlanes)
        for g in groups:
            sid = g.get("id")
            if sid is None or sid in seen_ids: continue
            seen_ids.add(sid)
            role_text = g.get("role") or ""
            role, color = _detect_role(role_text or g.get("label", ""))
            steps.append({
                "id":         f"ID {sid}",
                "label":      g.get("label", "")[:60],
                "role":       role or role_text[:18] if role_text else None,
                "role_color": color or SAGE_HEX,
                "system":     g.get("system"),
                "lane":       g.get("lane", ""),
                "x":          g.get("x", 0),
                "y":          g.get("y", 0),
            })
        if steps:
            return steps[:40]

    # ── Strategy 2 — regex match in flat text
    seen_str = set()
    for raw_line in text.split("\n"):
        line = raw_line.strip(" -·•—\t")
        if not line or len(line) < 4:
            continue
        for pat in _STEP_PATTERNS:
            m = pat.match(line)
            if m:
                sid_str, label = m.group(1), m.group(2).strip(" -·•—:")
                if sid_str in seen_str: continue
                seen_str.add(sid_str)
                role, color = _detect_role(label)
                steps.append({
                    "id":         f"ID {sid_str}",
                    "label":      label[:55],
                    "role":       role,
                    "role_color": color or SAGE_HEX,
                    "system":     None,
                })
                break
        if len(steps) >= 18: break
    if steps:
        return steps

    # ── Strategy 3 — slide-based fallback
    if slides and len(slides) >= 2:
        for num, slide_text in slides[:18]:
            lines = [l.strip() for l in slide_text.split("\n") if l.strip()]
            if not lines: continue
            label = lines[0][:55]
            role, color = _detect_role(slide_text)
            steps.append({
                "id":         f"Slide {num}",
                "label":      label,
                "role":       role,
                "role_color": color or SAGE_HEX,
                "system":     None,
            })

    return steps

def _render_workflow_diagram(steps: list):
    """D3 Swimlane workflow diagram — mirrors original PPTX structure.
    Lanes are detected from y-coordinates; steps are arranged left→right within each lane.
    Hover highlights, arrows between sequential steps in same lane.
    """
    if not steps:
        st.info("No workflow steps detected. Upload a VSM PPTX to see the diagram.")
        return

    # Group steps by lane, sort each lane by step ID
    from collections import OrderedDict
    lane_map = OrderedDict()
    for s in steps:
        lane = s.get("lane") or "General"
        if lane not in lane_map:
            lane_map[lane] = []
        lane_map[lane].append(s)
    for lane in lane_map:
        lane_map[lane].sort(key=lambda s: int(s["id"].replace("ID ","").strip()) if s["id"].replace("ID ","").strip().isdigit() else 0)

    # Build D3 data
    d3_lanes = []
    for i, (lane_label, lane_steps) in enumerate(lane_map.items()):
        d3_steps = []
        for s in lane_steps:
            role_c = s.get("role_color") or SAGE_HEX
            d3_steps.append({
                "id":     s["id"],
                "label":  s["label"][:40],
                "role":   s.get("role") or "",
                "system": s.get("system") or "",
                "roleColor": role_c,
            })
        d3_lanes.append({"label": lane_label, "steps": d3_steps})

    lanes_json = json.dumps(d3_lanes, ensure_ascii=False)

    # Lane colors — cycle through a warm palette
    lane_palette = [
        {"bg":"#EEF2EC","border":"#7C9B6E","header":"#D8E2D2","text":"#4E6B45"},
        {"bg":"#EEEBF1","border":"#8E7CA8","header":"#DCD5E3","text":"#6B5A88"},
        {"bg":"#F5F0E6","border":"#8A7B4F","header":"#E6DBC4","text":"#6A5C35"},
        {"bg":"#FDF3E3","border":"#B8862A","header":"#F8E4B4","text":"#8A6010"},
        {"bg":"#EEF4FB","border":"#2C5F8A","header":"#D0E4F5","text":"#1A4A6A"},
        {"bg":"#FDF0EE","border":"#C0392B","header":"#F5C6C0","text":"#A0201A"},
    ]
    palette_json = json.dumps(lane_palette)

    html_template = """<!DOCTYPE html>
<html><head>
<meta charset="utf-8"/>
<script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"></script>
<style>
  *{box-sizing:border-box;margin:0;padding:0;}
  html,body{width:100%;height:100%;background:#faf7f3;
    font-family:'DM Sans',system-ui,sans-serif;overflow:hidden;}
  #wrap{width:100%;height:100%;display:flex;flex-direction:column;}
  #header{flex:0 0 auto;padding:8px 16px;background:#faf7f3;
    border-bottom:1px solid #e2d9ce;font-size:11px;color:#9a8e82;
    display:flex;align-items:center;gap:18px;}
  .hdr-label{font-family:'DM Mono',monospace;font-size:10px;letter-spacing:0.12em;
    font-weight:600;color:#5a5248;}
  .hdr-count{color:#c96442;font-weight:700;}
  .hdr-hint{margin-left:auto;font-style:italic;}
  #canvas{flex:1 1 auto;overflow:auto;background:#f5f0e6;}
  svg{display:block;}

  .lane-bg{rx:6;}
  .lane-header{rx:4 4 0 0;}

  .step-box{rx:5;cursor:pointer;transition:filter .15s;}
  .step-box:hover{filter:drop-shadow(0 2px 8px rgba(0,0,0,0.18));}
  .step-box.dimmed{opacity:0.18;}
  .step-box.highlighted{stroke-width:2.5px !important;filter:drop-shadow(0 2px 8px rgba(201,100,66,0.35));}

  .step-text{font-size:10px;font-weight:600;fill:#1a1611;pointer-events:none;}
  .step-id{font-family:'DM Mono',monospace;font-size:9px;fill:#9a8e82;pointer-events:none;}
  .step-role{font-size:9px;font-weight:600;pointer-events:none;}
  .step-sys{font-size:8px;fill:#9a8e82;pointer-events:none;font-style:italic;}

  .arrow{stroke-opacity:.5;}

  #tooltip{position:fixed;pointer-events:none;
    background:#1a1611;color:#fff;padding:7px 11px;border-radius:6px;
    font-size:11px;line-height:1.5;box-shadow:0 4px 14px rgba(0,0,0,.22);
    opacity:0;transition:opacity .12s;max-width:200px;white-space:pre-wrap;z-index:99;}
  #tooltip.vis{opacity:1;}
</style>
</head><body>
<div id="wrap">
  <div id="header">
    <span class="hdr-label">SWIMLANE WORKFLOW</span>
    <span>__LANE_COUNT__ lanes &nbsp;·&nbsp; <span class="hdr-count">__STEP_COUNT__</span> steps</span>
    <span class="hdr-hint">hover to highlight</span>
  </div>
  <div id="canvas"></div>
  <div id="tooltip"></div>
</div>
<script>
(function(){
var lanes  = __LANES__;
var palette= __PALETTE__;

// Layout constants
var LANE_HEADER_H = 32;
var STEP_W  = 140;
var STEP_H  = 68;
var STEP_GAP= 14;
var LANE_H  = STEP_H + 32;  // step + top/bottom padding
var LANE_PAD_L = 14;
var LANE_MARGIN = 8;

// Compute total canvas width
var maxSteps = d3.max(lanes, function(l){ return l.steps.length; });
var totalW   = Math.max(900, LANE_PAD_L + maxSteps * (STEP_W + STEP_GAP) + 40);
var totalH   = lanes.length * (LANE_HEADER_H + LANE_H + LANE_MARGIN) + 20;

var svg = d3.select('#canvas').append('svg')
  .attr('width',  totalW)
  .attr('height', totalH);

var g = svg.append('g');

var tooltip = document.getElementById('tooltip');
var hovered = null;

function allBoxes(){ return g.selectAll('.step-group'); }

function highlight(stepId){
  allBoxes().each(function(d){
    var box = d3.select(this).select('.step-box');
    if(d.id === stepId){
      box.classed('highlighted', true).classed('dimmed', false);
    } else {
      box.classed('dimmed', true).classed('highlighted', false);
    }
  });
}
function clearHighlight(){
  allBoxes().each(function(){
    d3.select(this).select('.step-box')
      .classed('highlighted',false).classed('dimmed',false);
  });
}

lanes.forEach(function(lane, li){
  var pal    = palette[li % palette.length];
  var laneY  = li * (LANE_HEADER_H + LANE_H + LANE_MARGIN) + 10;
  var laneX  = 10;
  var laneW  = totalW - 20;

  // Lane background
  g.append('rect').attr('class','lane-bg')
    .attr('x', laneX).attr('y', laneY)
    .attr('width', laneW).attr('height', LANE_HEADER_H + LANE_H)
    .attr('fill', pal.bg).attr('stroke', pal.border).attr('stroke-width', 1);

  // Lane header
  g.append('rect').attr('class','lane-header')
    .attr('x', laneX).attr('y', laneY)
    .attr('width', laneW).attr('height', LANE_HEADER_H)
    .attr('fill', pal.header);
  g.append('text')
    .attr('x', laneX + 12).attr('y', laneY + LANE_HEADER_H/2 + 4)
    .attr('font-size', 11).attr('font-weight', 700)
    .attr('fill', pal.text)
    .attr('font-family', "'DM Sans',sans-serif")
    .text(lane.label);

  // Steps
  var stepsY = laneY + LANE_HEADER_H + 8;

  lane.steps.forEach(function(step, si){
    var sx = laneX + LANE_PAD_L + si * (STEP_W + STEP_GAP);
    var sy = stepsY;

    // Arrow to next step
    if(si < lane.steps.length - 1){
      var ax = sx + STEP_W;
      var ay = sy + STEP_H/2;
      g.append('line').attr('class','arrow')
        .attr('x1', ax).attr('y1', ay)
        .attr('x2', ax + STEP_GAP - 4).attr('y2', ay)
        .attr('stroke', pal.border).attr('stroke-width', 1.5)
        .attr('marker-end', 'url(#arrow-' + li + ')');
    }

    var sg = g.append('g').attr('class','step-group').datum(step);

    // Step box
    sg.append('rect').attr('class','step-box')
      .attr('x', sx).attr('y', sy)
      .attr('width', STEP_W).attr('height', STEP_H)
      .attr('fill', '#fff')
      .attr('stroke', pal.border).attr('stroke-width', 1.2)
      .attr('rx', 5);

    // ID label
    sg.append('text').attr('class','step-id')
      .attr('x', sx + 8).attr('y', sy + 14)
      .text(step.id);

    // Step label (wrap at ~22 chars)
    var words = step.label.split(' ');
    var line1 = '', line2 = '';
    words.forEach(function(w){
      if(line1.length + w.length < 22) line1 += (line1 ? ' ' : '') + w;
      else line2 += (line2 ? ' ' : '') + w;
    });
    sg.append('text').attr('class','step-text')
      .attr('x', sx + 8).attr('y', sy + 28)
      .text(line1.substring(0, 24));
    if(line2){
      sg.append('text').attr('class','step-text')
        .attr('x', sx + 8).attr('y', sy + 41)
        .text(line2.substring(0, 24));
    }

    // Role chip
    if(step.role){
      sg.append('text').attr('class','step-role')
        .attr('x', sx + 8).attr('y', sy + STEP_H - 12)
        .attr('fill', step.roleColor || '#7C9B6E')
        .text(step.role.substring(0, 18));
    }
    // System
    if(step.system && !step.role){
      sg.append('text').attr('class','step-sys')
        .attr('x', sx + 8).attr('y', sy + STEP_H - 8)
        .text(step.system.substring(0, 18));
    }

    // Interaction
    sg.on('mouseover', function(event, d){
      if(hovered === d.id) return;
      hovered = d.id;
      highlight(d.id);
      tooltip.innerHTML = '<b>' + d.id + '</b>\\n' + d.label +
        (d.role ? '\\nRole: ' + d.role : '') +
        (d.system ? '\\nSystem: ' + d.system : '');
      tooltip.classList.add('vis');
    });
    sg.on('mousemove', function(event){
      tooltip.style.left = (event.clientX + 14) + 'px';
      tooltip.style.top  = (event.clientY - 10) + 'px';
    });
    sg.on('mouseout', function(){
      hovered = null;
      clearHighlight();
      tooltip.classList.remove('vis');
    });
  });
});

// Arrow markers per lane
var defs = svg.append('defs');
lanes.forEach(function(lane, li){
  var pal = palette[li % palette.length];
  defs.append('marker')
    .attr('id', 'arrow-' + li)
    .attr('viewBox', '0 -4 8 8')
    .attr('refX', 8).attr('refY', 0)
    .attr('markerWidth', 5).attr('markerHeight', 5)
    .attr('orient', 'auto')
    .append('path')
      .attr('d', 'M0,-4L8,0L0,4z')
      .attr('fill', pal.border);
});

})();
</script>
</body></html>"""

    html_doc = (html_template
        .replace("__LANES__",      lanes_json)
        .replace("__PALETTE__",    palette_json)
        .replace("__LANE_COUNT__", str(len(d3_lanes)))
        .replace("__STEP_COUNT__", str(len(steps)))
    )
    components.html(html_doc, height=500, scrolling=False)


# ── auto-extraction ───────────────────────────────────────────────────────────

def _auto_extract(text: str):
    """Heuristic keyword extraction → pre-fill the 3 buckets."""
    words = text.lower().replace(",", " ").replace(".", " ").replace("·", " ").split()
    seen_p, seen_a, seen_t = set(), set(), set()
    people, actions, things = [], [], []

    # sliding 2-gram to catch "Credit Officer" etc.
    tokens = [w.strip("():") for w in words]
    for i, w in enumerate(tokens):
        bigram = (w + " " + tokens[i+1]).title() if i + 1 < len(tokens) else ""
        word   = w.title()

        if w in PEOPLE_KW and word not in seen_p:
            seen_p.add(word)
            people.append({"name": word, "stereotype": "Role"})
        if w in ACTION_KW and word not in seen_a:
            seen_a.add(word)
            actions.append({"name": word, "stereotype": "ACTION", "step_ids": ""})
        if w in THINGS_KW and word not in seen_t:
            seen_t.add(word)
            things.append({"name": word, "stereotype": "Resource", "group": "Artifacts"})

    # cap at reasonable sizes
    st.session_state["kb_people"]  = people[:14]
    st.session_state["kb_actions"] = actions[:12]
    st.session_state["kb_things"]  = things[:16]

    # default groups
    st.session_state["kb_people_groups"] = [
        {"heading": "LEGAL ENTITY",  "items": [p["name"] for p in people[:3]]},
        {"heading": "INTERNAL ROLE", "items": [p["name"] for p in people[3:7]]},
        {"heading": "3RD PARTY",     "items": [p["name"] for p in people[7:]]},
    ]
    st.session_state["kb_actions_groups"] = [
        {"heading": "PRIMARY ACTIONS (STEPS 10–200)",     "items": [a["name"] for a in actions[:5]]},
        {"heading": "RESOLUTION ACTIONS (STEPS 210–410)", "items": [a["name"] for a in actions[5:]]},
    ]
    st.session_state["kb_things_groups"] = [
        {"heading": "COMMITMENTS", "items": [t["name"] for t in things[:3]]},
        {"heading": "ARTIFACTS",   "items": [t["name"] for t in things[3:7]]},
        {"heading": "RULES",       "items": [t["name"] for t in things[7:10]]},
        {"heading": "SYSTEMS",     "items": [t["name"] for t in things[10:]]},
    ]

    # edges will be fully populated when user reaches Step 3
    st.session_state["kb_edges"] = []
    st.session_state["kb_step3_initialized"] = False

# ── shared UI helpers ─────────────────────────────────────────────────────────

def _scroll_to_top_if_step_changed(current_step: int):
    """Force scroll-to-top when wizard step changes. Streamlit otherwise keeps
    the previous scroll position, so users land mid-page on a new step."""
    last = st.session_state.get("kb_last_rendered_step")
    if last != current_step:
        st.session_state["kb_last_rendered_step"] = current_step
        components.html(
            """
            <script>
              (function() {
                var doc = window.parent.document;
                var main = doc.querySelector('section.main')
                        || doc.querySelector('[data-testid="stAppViewContainer"]')
                        || doc.scrollingElement;
                if (main) { main.scrollTo({top: 0, behavior: 'instant'}); }
                doc.documentElement.scrollTo({top: 0, behavior: 'instant'});
                window.scrollTo({top: 0, behavior: 'instant'});
              })();
            </script>
            """,
            height=0,
        )


def _progress_bar(current_step: int):
    steps = ["Upload Workflow", "Extract PAT", "Structure Relations", "Extract & Define Rules", "Export KB"]
    cols = st.columns(len(steps))
    for i, (col, label) in enumerate(zip(cols, steps)):
        step_num = i  # 0-indexed
        with col:
            if step_num < current_step:
                st.markdown(
                    f'<div class="kb-step-chip kb-step-done">✓ {step_num+1}&nbsp;{label}</div>',
                    unsafe_allow_html=True)
            elif step_num == current_step:
                st.markdown(
                    f'<div class="kb-step-chip kb-step-active">{step_num+1}&nbsp;{label}</div>',
                    unsafe_allow_html=True)
            else:
                st.markdown(
                    f'<div class="kb-step-chip kb-step-pending">{step_num+1}&nbsp;{label}</div>',
                    unsafe_allow_html=True)

def _source_sidebar():
    """Show source document in left column (reference panel)."""
    slides = st.session_state.get("kb_source_slides", [])
    raw    = st.session_state.get("kb_source_text", "")
    if not raw:
        st.caption("No document loaded yet.")
        return
    if slides and len(slides) > 1:
        for num, txt in slides:
            with st.expander(f"Slide {num}", expanded=(num == 1)):
                st.text(txt[:600] + ("…" if len(txt) > 600 else ""))
    else:
        st.text_area("Source text", raw[:3000], height=420, disabled=True, label_visibility="collapsed")

def _changelog_expander(step: int):
    log = [e for e in st.session_state.get("kb_changelog", []) if e["step"] == step]
    label = f"📋 Change log — {len(log)} edit{'s' if len(log) != 1 else ''}"
    with st.expander(label, expanded=False):
        if not log:
            st.caption("No changes recorded yet.")
        for entry in reversed(log):
            st.markdown(f'`{entry["ts"]}` &nbsp; {entry["action"]}', unsafe_allow_html=True)

def _nav_buttons(back_label="← Back", next_label="Confirm & Continue →",
                 on_back=None, on_next=None, next_disabled=False):
    c1, _, c2 = st.columns([2, 5, 3])
    with c1:
        if on_back and st.button(back_label, key=f"back_{st.session_state['kb_step']}"):
            on_back()
            st.rerun()
    with c2:
        if st.button(next_label, type="primary", disabled=next_disabled,
                     key=f"next_{st.session_state['kb_step']}"):
            if on_next:
                on_next()
            st.rerun()

# ── DESIGN PRINCIPLES sub-tab ────────────────────────────────────────────────

def _render_design_principles():
    st.markdown(
        '<div class="kb-section-header">Design Principles — the framework behind this KB Builder</div>',
        unsafe_allow_html=True)
    st.caption(
        "Read this before starting the wizard. "
        "Understand what TBox and ABox are, how they relate, and why Agent only queries ABox."
    )

    # ── WORKFLOW OVERVIEW (unchanged) ────────────────────────────────────────
    st.markdown('<div class="kb-sub-header">The Builder Workflow — 5 steps from document to KB</div>',
                unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="kb-workflow-overview">
          <div class="kb-wf-step"><div class="kb-wf-num">0</div>
            <div class="kb-wf-title">Upload</div>
            <div class="kb-wf-body">Drop in a VSM document (PPTX / MD / PDF). The builder parses workflow boxes &amp; swimlanes.</div>
          </div>
          <div class="kb-wf-arrow">→</div>
          <div class="kb-wf-step kb-wf-abox"><div class="kb-wf-num">1</div>
            <div class="kb-wf-title">Extract PAT</div>
            <div class="kb-wf-body">Auto-detect PEOPLE / ACTIONS / THINGS — the <b>instances</b> in your KB.</div>
          </div>
          <div class="kb-wf-arrow">→</div>
          <div class="kb-wf-step kb-wf-abox"><div class="kb-wf-num">2</div>
            <div class="kb-wf-title">Structure Relations</div>
            <div class="kb-wf-body">Group instances, infer workflow relations (performs / applies to / triggered by).</div>
          </div>
          <div class="kb-wf-arrow">→</div>
          <div class="kb-wf-step kb-wf-tbox"><div class="kb-wf-num">3</div>
            <div class="kb-wf-title">Extract &amp; Define Rules</div>
            <div class="kb-wf-body">Define the <b>rules</b>: Business Rules · SHACL · OWL. This is where the intelligence lives.</div>
          </div>
          <div class="kb-wf-arrow">→</div>
          <div class="kb-wf-step kb-wf-export"><div class="kb-wf-num">4</div>
            <div class="kb-wf-title">Export to KB</div>
            <div class="kb-wf-body">Download Cypher / Turtle / JSON — directly importable into Neo4j + RDFLib.</div>
          </div>
        </div>
        <div class="kb-wf-legend">
          <span class="kb-wf-leg kb-wf-leg-abox">Steps 1–2</span> &nbsp;build ABox instances &nbsp;·&nbsp;
          <span class="kb-wf-leg kb-wf-leg-tbox">Step 3</span> &nbsp;defines TBox rules &nbsp;·&nbsp;
          <span class="kb-wf-leg kb-wf-leg-export">Step 4</span> &nbsp;exports real KB files
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    # ── PART 1 · TBOX ────────────────────────────────────────────────────────
    st.markdown(
        f"""<div class="kb-part-banner kb-part-tbox">
          <div class="kb-part-num">PART 1 · TBox — Define the Schema First</div>
          <div class="kb-part-title">Before any data enters the KB, you define what it <b>can be</b>, what's <b>valid</b>, and what <b>type</b> it is.</div>
          <div class="kb-part-sub">
            TBox is the empty spreadsheet with column headers — it defines structure, constraints and rules.
            No data lives here. Think of it as the <b>traffic law handbook</b>: written once, enforced forever,
            never shown on the map itself. Agent never reads TBox directly — but without it,
            the KB has no intelligence.
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="kb-sub-header">1.1 · The 3 Rule Layers — each answers a different question</div>',
                unsafe_allow_html=True)

    tbox_layers = [
        {
            "num": "01", "name": "BUSINESS RULES", "icon": "▸",
            "color": "#c96442", "bg": "#fff5ef",
            "question": "What should the agent DO?",
            "format": "IF [condition] THEN [outcome]",
            "example_id": "R_CREDIT_019",
            "example": "WHEN creditState = PendingCash → escalate to Credit Manager (deadline: ship-time − 30 min)",
            "writer": "Business stakeholders (KAM / Credit Team / Finance)",
            "lives_in": "Neo4j :Rule nodes  ·  exported as <code>.cypher</code> + <code>.json</code>",
            "when_runs": "Agent reads the rule when it hits a decision point in the workflow.",
        },
        {
            "num": "02", "name": "SHACL CONSTRAINTS", "icon": "⚠",
            "color": "#d4a853", "bg": "#fdf7e8",
            "question": "Is this data even VALID?",
            "format": "APPLIES TO [class] · MUST HAVE [property] · ELSE [error]",
            "example_id": "SH_001",
            "example": "Every SalesOrder must have creditState ∈ { Cleared, PendingCash, Blocked }",
            "writer": "Ontology engineer (writes constraints once, KB enforces forever)",
            "lives_in": "RDF Turtle file  ·  exported as <code>.ttl</code>",
            "when_runs": "Automatically on every data write — invalid data never enters the KB.",
        },
        {
            "num": "03", "name": "OWL INFERENCES", "icon": "◇",
            "color": "#7C9B6E", "bg": "#eef2ec",
            "question": "What TYPE of thing is this?",
            "format": "ClassA ≡ ClassB ⊓ (property = value)",
            "example_id": "OWL_001",
            "example": "Any Customer with channel = 'KA' is automatically a KACustomer — no manual tagging",
            "writer": "Ontology engineer (defines class once, KB infers membership)",
            "lives_in": "RDF Turtle file  ·  exported as <code>.ttl</code>",
            "when_runs": "Automatically on every data read — agent always sees the inferred type.",
        },
    ]

    layer_cols = st.columns(3)
    for col, L in zip(layer_cols, tbox_layers):
        with col:
            st.markdown(
                f"""
                <div class="kb-tbox-pp-card" style="border-top:4px solid {L['color']};background:{L['bg']};">
                  <div class="kb-tbox-pp-head">
                    <span class="kb-tbox-pp-icon" style="color:{L['color']};">{L['icon']}</span>
                    <span class="kb-tbox-pp-num" style="color:{L['color']};">{L['num']}</span>
                    <span class="kb-tbox-pp-name" style="color:{L['color']};">{L['name']}</span>
                  </div>
                  <div class="kb-tbox-pp-question">"{L['question']}"</div>
                  <div class="kb-tbox-pp-row-label">FORMAT</div>
                  <div class="kb-tbox-pp-format">{L['format']}</div>
                  <div class="kb-tbox-pp-row-label">EXAMPLE &nbsp;<code>{L['example_id']}</code></div>
                  <div class="kb-tbox-pp-example">{L['example']}</div>
                  <div class="kb-tbox-pp-row-label">WRITTEN BY</div>
                  <div class="kb-tbox-pp-meta">{L['writer']}</div>
                  <div class="kb-tbox-pp-row-label">LIVES IN</div>
                  <div class="kb-tbox-pp-meta">{L['lives_in']}</div>
                  <div class="kb-tbox-pp-row-label">WHEN IT RUNS</div>
                  <div class="kb-tbox-pp-meta">{L['when_runs']}</div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # 1.2 — Execution order
    st.markdown('<div class="kb-sub-header">1.2 · Execution Order — how the 3 layers fire together</div>',
                unsafe_allow_html=True)
    st.markdown(
        f"""<div class="kb-tbox-flow">
          <div class="kb-tbox-flow-step">
            <div class="kb-tbox-flow-num" style="background:#d4a853;">1</div>
            <div class="kb-tbox-flow-name">SHACL gate</div>
            <div class="kb-tbox-flow-body">Data hits the KB. If it violates a shape, it's rejected — agent never even sees it.</div>
          </div>
          <div class="kb-tbox-flow-arrow">→</div>
          <div class="kb-tbox-flow-step">
            <div class="kb-tbox-flow-num" style="background:#7C9B6E;">2</div>
            <div class="kb-tbox-flow-name">OWL classify</div>
            <div class="kb-tbox-flow-body">Reasoner runs. New facts: this Customer is a KACustomer, this Order is a PaidOrder.</div>
          </div>
          <div class="kb-tbox-flow-arrow">→</div>
          <div class="kb-tbox-flow-step">
            <div class="kb-tbox-flow-num" style="background:#c96442;">3</div>
            <div class="kb-tbox-flow-name">Business Rule fires</div>
            <div class="kb-tbox-flow-body">Agent reads <code>R_CREDIT_019</code> → decides to escalate. Decision tagged with rule ID.</div>
          </div>
        </div>
        <div style="font-size:12px;color:#9a8e82;margin-top:10px;">
          Every decision is bound to a Rule ID → bound to a VSM source row — this is what makes AI <b style="color:#c96442;">auditable</b>.
        </div>""",
        unsafe_allow_html=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    # 1.3 — Quick reference table
    st.markdown('<div class="kb-sub-header">1.3 · Quick Reference — when to use which layer</div>',
                unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="kb-export-table-wrap">
        <table class="kb-export-table">
          <thead>
            <tr>
              <th style="width:12%;">Layer</th>
              <th style="width:18%;">Answers</th>
              <th style="width:24%;">When to add one</th>
              <th style="width:24%;">When NOT to use it</th>
              <th style="width:22%;">Storage Format</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><b style="color:#c96442;">Business Rule</b></td>
              <td>"What should I do?"</td>
              <td>Workflow shows a decision diamond — the rule explains how to branch.</td>
              <td>Don't use for data validation (use SHACL) or type assignment (use OWL).</td>
              <td>Cypher · JSON</td>
            </tr>
            <tr>
              <td><b style="color:#d4a853;">SHACL</b></td>
              <td>"Is this data valid?"</td>
              <td>A field is mandatory, has an enum, or has a numeric range.</td>
              <td>Don't use to make decisions — only to reject bad data.</td>
              <td>Turtle (.ttl)</td>
            </tr>
            <tr>
              <td><b style="color:#7C9B6E;">OWL</b></td>
              <td>"What type is this?"</td>
              <td>Subclasses follow from properties — auto-classification saves manual tagging.</td>
              <td>Don't use for procedural logic — only for class membership.</td>
              <td>Turtle (.ttl)</td>
            </tr>
          </tbody>
        </table>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # ── TRANSITION — TBox → ABox ─────────────────────────────────────────────
    st.markdown(
        f"""<div class="kb-transition-banner">
          <div class="kb-transition-left">
            <div class="kb-transition-label">TBox defines the empty table</div>
            <div class="kb-transition-code">
              Customer class → fields: name, channel, creditLimit<br/>
              SalesOrder class → fields: amount, creditState<br/>
              Rule class → fields: condition, outcome, accountable
            </div>
          </div>
          <div class="kb-transition-arrow">→</div>
          <div class="kb-transition-right">
            <div class="kb-transition-label">ABox fills in every row</div>
            <div class="kb-transition-code">
              屈臣氏 WX001, channel=KA, limit=200万<br/>
              SO-0891, amount=128万, creditState=PendingCash<br/>
              R_CREDIT_019, condition=PendingCash, outcome=escalate
            </div>
          </div>
        </div>
        <div style="font-size:12px;color:#9a8e82;text-align:center;margin-top:6px;">
          Agent only queries ABox — TBox runs silently in the background to keep ABox clean, typed, and rule-governed.
        </div>""",
        unsafe_allow_html=True)

    st.markdown("---")

    # ── PART 2 · ABOX ────────────────────────────────────────────────────────
    st.markdown(
        f"""<div class="kb-part-banner kb-part-abox">
          <div class="kb-part-num">PART 2 · ABox — Fill in the Instances</div>
          <div class="kb-part-title">TBox defines what <b>can</b> exist. ABox is what <b>actually</b> exists — the customers, orders, and events Agent will query.</div>
          <div class="kb-part-sub">
            ABox is the real map — every node you see in the Knowledge Graph is an ABox instance.
            Nodes are classified into 3 buckets (PEOPLE · ACTIONS · THINGS) and connected by
            verbs (performs · applies to · triggered by). Agent walks these nodes and edges
            to make every decision.
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="kb-sub-header">2.1 · The 3 Buckets — every node fits exactly one</div>',
                unsafe_allow_html=True)

    buckets = [
        {
            "num": "01", "name": "PEOPLE", "color": SAGE_HEX, "bg": "#EEF2EC",
            "def": "Anyone who does something or is held accountable",
            "test": "Can it sign a document, send an email, or be blamed?",
            "examples": ["Customer (Pre-Paid · Credit · Small B)", "CSR · Credit Officer · KAM · AMS", "Finance AR · 3PL · Bank"],
            "prov": "PROV-O Agent · REA Economic Agent · OntoUML Kind/Role/Phase",
        },
        {
            "num": "02", "name": "ACTIONS", "color": LILAC_HEX, "bg": "#EEEBF1",
            "def": "Anything that happens at a specific moment in time",
            "test": "Did it happen on a day, hour, or at a step number?",
            "examples": ["Place order (steps 10/120/180)", "Apply or release credit block (20·110·250)", "Reconcile payment · Raise AMS ticket"],
            "prov": "PROV-O Activity · REA Economic Action",
        },
        {
            "num": "03", "name": "THINGS", "color": OLIVE_HEX, "bg": "#F5F0E6",
            "def": "Anything you can point at, file, attach, or write down — including rules",
            "test": "Can it be opened, attached, locked, or filed?",
            "examples": ["Order · Payment Evidence (水单) · Credit Block", "Customer Master Data · Special Attention Tag", "Credit Policy · AMS Ticket · Reconciliation Report"],
            "prov": "PROV-O Entity · REA Resource / Commitment / Policy",
        },
    ]
    cols = st.columns(3)
    for col, b in zip(cols, buckets):
        with col:
            st.markdown(
                f"""
                <div class="kb-bucket-card" style="border-top:4px solid {b['color']};background:{b['bg']};">
                  <div class="kb-bucket-num" style="color:{b['color']};">{b['num']}</div>
                  <div class="kb-bucket-name" style="color:{b['color']};">{b['name']}</div>
                  <div class="kb-bucket-def">{b['def']}</div>
                  <div class="kb-one-line-label">ONE-LINE TEST</div>
                  <div class="kb-one-line-test">"{b['test']}"</div>
                  <div class="kb-examples-label">EXAMPLES</div>
                  {''.join(f'<div class="kb-example-item">· {e}</div>' for e in b['examples'])}
                  <div class="kb-prov-label">{b['prov']}</div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    st.markdown('<div class="kb-sub-header">2.2 · Connecting Verbs — how nodes link</div>', unsafe_allow_html=True)
    verb_data = [
        ("performs",     "PEOPLE → ACTIONS", SAGE_HEX,  "PROV-O.wasAssociatedWith"),
        ("applies to",   "ACTIONS → THINGS", LILAC_HEX, "REA.Duality"),
        ("triggered by", "ACTIONS → THINGS", LILAC_HEX, "REA.PolicyDuality"),
        ("requires",     "ACTIONS → THINGS", LILAC_HEX, "PROV-O.wasDerivedFrom"),
        ("tagged as",    "PEOPLE → THINGS",  OLIVE_HEX, "REA.Type"),
        ("overrides",    "THINGS → THINGS",  OLIVE_HEX, "REA.Override"),
    ]
    verb_cols = st.columns(3)
    for i, (verb, pair, col, prim) in enumerate(verb_data):
        with verb_cols[i % 3]:
            st.markdown(
                f"""<div class="kb-verb-chip" style="border-left:3px solid {col};">
                  <span class="kb-verb-label" style="color:{col};">{verb}</span>
                  <span class="kb-verb-pair">{pair}</span>
                  <span class="kb-verb-prim">{prim}</span>
                </div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    st.markdown('<div class="kb-sub-header">2.3 · Mini Example — Agent walking the ABox</div>', unsafe_allow_html=True)
    st.markdown(
        f"""<div class="kb-mini-kg">
          <span class="kb-kg-node" style="background:#EEF2EC;border:1.5px solid {SAGE_HEX};color:#1a1a1a;">Credit Officer<br/><small style="color:{SAGE_HEX};">«Role» · PEOPLE</small></span>
          <span class="kb-kg-arrow" style="color:{SAGE_HEX};">→ <em>performs</em> →</span>
          <span class="kb-kg-node" style="background:#EEEBF1;border:1.5px solid {LILAC_HEX};color:#1a1a1a;">Apply Credit Block<br/><small style="color:{LILAC_HEX};">«ACTION» · ACTIONS</small></span>
          <span class="kb-kg-arrow" style="color:{LILAC_HEX};">→ <em>applies to</em> →</span>
          <span class="kb-kg-node" style="background:#F5F0E6;border:1.5px solid {OLIVE_HEX};color:#1a1a1a;">Customer's Order<br/><small style="color:{OLIVE_HEX};">«Resource» · THINGS</small></span>
          <span class="kb-kg-arrow" style="color:{LILAC_HEX};">← <em>triggered by</em> ←</span>
          <span class="kb-kg-node" style="background:#F5F0E6;border:1.5px solid {OLIVE_HEX};color:#1a1a1a;">R_CREDIT_019<br/><small style="color:{OLIVE_HEX};">«Rule» · THINGS</small></span>
        </div>
        <div style="font-size:12px;color:#9a8e82;margin-top:8px;">
          Agent walks this path entirely in ABox.
          R_CREDIT_019 is an ABox <b>Rule node</b> — its content (condition / outcome) was defined by TBox, but the node itself lives in ABox and is queried directly.
        </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── CLOSING — THE AUDIT STORY ────────────────────────────────────────────
    st.markdown(
        f"""<div class="kb-closing-banner">
          <div class="kb-closing-title">The Audit Story — why this matters for L'Oréal</div>
          <div class="kb-closing-body">
            When the agent decides to block an order, it doesn't just say "blocked." It says:
            <br/><br/>
            <code style="color:#d4a853;">Order SO-2026-0891 blocked by rule R_CREDIT_019 (source: VSM-OV-CREDIT-07)</code>
            <br/><br/>
            Agent queried <b>ABox</b> for the order and the Rule node. TBox's SHACL had already validated
            the data before it entered. TBox's OWL had already classified the customer as KACustomer.
            Every layer left a traceable fingerprint — click the Rule ID → see the VSM row → see who
            wrote it, when, and why.
            <br/><br/>
            <b>This is what neither pure LLM nor Vector RAG can give you.</b>
          </div>
        </div>""",
        unsafe_allow_html=True)

# ── STEP 0 — UPLOAD ───────────────────────────────────────────────────────────

def _render_step0():
    st.markdown('<div class="kb-step-title">Step 0 · Upload Workflow Document</div>', unsafe_allow_html=True)
    st.caption("Accepted formats: .pptx · .pdf · .md · .txt")

    uploaded = st.file_uploader(
        "Drag & drop or click to upload",
        type=["pptx","pdf","md","txt"],
        label_visibility="collapsed",
    )

    name_col, _ = st.columns([3,5])
    with name_col:
        proc_name = st.text_input(
            "Process name (used in file names)",
            value=st.session_state.get("kb_process_name",""),
            placeholder="e.g. Credit Validation",
        )

    if uploaded:
        # Only re-extract when file changes (cache by name + size)
        cache_key = f"{uploaded.name}::{uploaded.size}"
        if st.session_state.get("kb_upload_cache_key") != cache_key:
            with st.spinner("Extracting text & detecting flowchart shapes…"):
                raw, slides, groups, swimlanes = _extract_text(uploaded)
            st.session_state["kb_source_text"]      = raw
            st.session_state["kb_source_slides"]    = slides
            st.session_state["kb_source_groups"]    = groups
            st.session_state["kb_source_swimlanes"] = swimlanes
            st.session_state["kb_upload_cache_key"] = cache_key

        raw       = st.session_state.get("kb_source_text", "")
        slides    = st.session_state.get("kb_source_slides", [])
        groups    = st.session_state.get("kb_source_groups", [])
        swimlanes = st.session_state.get("kb_source_swimlanes", [])
        st.session_state["kb_process_name"] = proc_name or uploaded.name.rsplit(".",1)[0]

        if raw.startswith("["):
            st.error(raw)
        else:
            st.success(f"✓ Extracted {len(raw):,} characters from **{uploaded.name}**")

        # parse steps silently — diagram is rendered later (Step 2)
        steps = _parse_workflow_steps(raw, slides, groups, swimlanes)
        st.session_state["kb_parsed_steps"]    = steps
        st.session_state["kb_source_swimlanes"] = swimlanes

        st.markdown(
            f'<div class="kb-supplement" style="margin-top:14px;">'
            f'  <div class="kb-supp-row">'
            f'    <b>{len(steps)}</b> workflow step(s) detected from '
            f"{('PPTX flowchart shapes' if groups else 'text patterns')}. "
            f'    The full workflow diagram will be drawn in <b>Step 2 · Structure the ABox List</b>.'
            f'  </div>'
            f'</div>',
            unsafe_allow_html=True)

        # raw text fallback (collapsed for power users)
        with st.expander(f"📄 View raw text  ·  {uploaded.name}", expanded=False):
            if slides and len(slides) >= 1:
                shown = 0
                for num, txt in slides:
                    if not txt.strip():
                        continue
                    shown += 1
                    if shown > 6:
                        st.caption(f"… and {len(slides) - shown + 1} more slide(s)")
                        break
                    st.markdown(
                        f'<div style="font-family:var(--font-mono);font-size:10px;'
                        f'color:var(--accent);letter-spacing:0.12em;text-transform:uppercase;'
                        f'margin-top:8px;">Slide {num}</div>',
                        unsafe_allow_html=True)
                    preview = txt[:500] + ("…" if len(txt) > 500 else "")
                    st.markdown(
                        f'<div style="background:#fff;border:1px solid var(--border);'
                        f'border-radius:6px;padding:10px 14px;font-family:var(--font-body);'
                        f'font-size:12px;color:#1a1611;white-space:pre-wrap;line-height:1.5;'
                        f'margin-bottom:8px;max-height:200px;overflow-y:auto;">'
                        f'{preview.replace("<","&lt;").replace(">","&gt;")}</div>',
                        unsafe_allow_html=True)
            else:
                preview = raw[:2000] + ("…" if len(raw) > 2000 else "")
                st.markdown(
                    f'<div style="background:#fff;border:1px solid var(--border);'
                    f'border-radius:6px;padding:12px 16px;font-family:var(--font-body);'
                    f'font-size:12px;color:#1a1611;white-space:pre-wrap;line-height:1.55;'
                    f'max-height:360px;overflow-y:auto;">'
                    f'{preview.replace("<","&lt;").replace(">","&gt;") or "(no readable text extracted)"}</div>',
                    unsafe_allow_html=True)

        st.markdown("---")
        if st.button("Start Extraction →", type="primary"):
            _auto_extract(raw)
            _log(0, f"Uploaded: {uploaded.name} · {len(raw):,} chars")
            st.session_state["kb_step"] = 1
            st.rerun()
    else:
        st.info("Upload a file to get started.")

# ── STEP 1 — EXTRACT 3 BUCKETS ────────────────────────────────────────────────

def _render_step1():
    st.markdown('<div class="kb-step-title">Step 1 · Extract the 3 Buckets</div>', unsafe_allow_html=True)
    st.caption("Review and edit the auto-extracted PEOPLE · ACTIONS · THINGS. All fields are editable.")

    src_col, main_col = st.columns([1, 3])

    with src_col:
        st.markdown('<div class="kb-panel-label">SOURCE REFERENCE</div>', unsafe_allow_html=True)
        _source_sidebar()

    with main_col:
        p_col, a_col, t_col = st.columns(3)

        # ── PEOPLE ──
        with p_col:
            st.markdown(f'<div class="kb-bucket-header" style="color:{SAGE_HEX};">01 · PEOPLE</div>', unsafe_allow_html=True)
            people = st.session_state["kb_people"]
            to_del_p = []
            for i, item in enumerate(people):
                c1, c2, c3 = st.columns([3,2,1])
                with c1:
                    new_name = st.text_input("", item["name"], key=f"pn_{i}", label_visibility="collapsed")
                    if new_name != item["name"]:
                        _log(1, f"Edited PEOPLE: '{item['name']}' → '{new_name}'")
                        people[i]["name"] = new_name
                with c2:
                    new_st = st.selectbox("", STEREO_PEOPLE, index=STEREO_PEOPLE.index(item["stereotype"]) if item["stereotype"] in STEREO_PEOPLE else 0,
                                          key=f"ps_{i}", label_visibility="collapsed")
                    if new_st != item["stereotype"]:
                        _log(1, f"Stereotype PEOPLE '{item['name']}': '{item['stereotype']}' → '{new_st}'")
                        people[i]["stereotype"] = new_st
                with c3:
                    if st.button("✕", key=f"pd_{i}"):
                        to_del_p.append(i)
            for idx in sorted(to_del_p, reverse=True):
                _log(1, f"Deleted PEOPLE: '{people[idx]['name']}'")
                people.pop(idx)
            st.session_state["kb_people"] = people
            if st.button("＋ Add PEOPLE", key="add_p"):
                people.append({"name": "New Person", "stereotype": "Role"})
                _log(1, "Added new PEOPLE node")
                st.rerun()

        # ── ACTIONS ──
        with a_col:
            st.markdown(f'<div class="kb-bucket-header" style="color:{LILAC_HEX};">02 · ACTIONS</div>', unsafe_allow_html=True)
            actions = st.session_state["kb_actions"]
            to_del_a = []
            for i, item in enumerate(actions):
                c1, c2, c3 = st.columns([3,2,1])
                with c1:
                    new_name = st.text_input("", item["name"], key=f"an_{i}", label_visibility="collapsed")
                    if new_name != item["name"]:
                        _log(1, f"Edited ACTIONS: '{item['name']}' → '{new_name}'")
                        actions[i]["name"] = new_name
                with c2:
                    new_st = st.selectbox("", STEREO_ACTIONS, index=STEREO_ACTIONS.index(item["stereotype"]) if item["stereotype"] in STEREO_ACTIONS else 0,
                                          key=f"as_{i}", label_visibility="collapsed")
                    if new_st != item["stereotype"]:
                        actions[i]["stereotype"] = new_st
                with c3:
                    if st.button("✕", key=f"ad_{i}"):
                        to_del_a.append(i)
            for idx in sorted(to_del_a, reverse=True):
                _log(1, f"Deleted ACTIONS: '{actions[idx]['name']}'")
                actions.pop(idx)
            st.session_state["kb_actions"] = actions
            if st.button("＋ Add ACTION", key="add_a"):
                actions.append({"name": "New Action", "stereotype": "ACTION", "step_ids": ""})
                _log(1, "Added new ACTION node")
                st.rerun()

        # ── THINGS ──
        with t_col:
            st.markdown(f'<div class="kb-bucket-header" style="color:{OLIVE_HEX};">03 · THINGS</div>', unsafe_allow_html=True)
            things = st.session_state["kb_things"]
            to_del_t = []
            for i, item in enumerate(things):
                c1, c2, c3 = st.columns([3,2,1])
                with c1:
                    new_name = st.text_input("", item["name"], key=f"tn_{i}", label_visibility="collapsed")
                    if new_name != item["name"]:
                        _log(1, f"Edited THINGS: '{item['name']}' → '{new_name}'")
                        things[i]["name"] = new_name
                with c2:
                    new_st = st.selectbox("", STEREO_THINGS, index=STEREO_THINGS.index(item["stereotype"]) if item["stereotype"] in STEREO_THINGS else 0,
                                          key=f"ts_{i}", label_visibility="collapsed")
                    if new_st != item["stereotype"]:
                        things[i]["stereotype"] = new_st
                with c3:
                    if st.button("✕", key=f"td_{i}"):
                        to_del_t.append(i)
            for idx in sorted(to_del_t, reverse=True):
                _log(1, f"Deleted THINGS: '{things[idx]['name']}'")
                things.pop(idx)
            st.session_state["kb_things"] = things
            if st.button("＋ Add THING", key="add_t"):
                things.append({"name": "New Thing", "stereotype": "Resource", "group": "Artifacts"})
                _log(1, "Added new THINGS node")
                st.rerun()

        # right supplement
        st.markdown("---")
        st.markdown(
            f"""<div class="kb-supplement">
              <div class="kb-supp-title">How to classify</div>
              <div class="kb-supp-row"><span style="color:{SAGE_HEX};">PEOPLE</span> → "Can it be blamed or sign off?"</div>
              <div class="kb-supp-row"><span style="color:{LILAC_HEX};">ACTIONS</span> → "Did it happen at a point in time?"</div>
              <div class="kb-supp-row"><span style="color:{OLIVE_HEX};">THINGS</span> → "Can it be attached or filed?"</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    _changelog_expander(1)

    def on_back():
        st.session_state["kb_step"] = 0

    def on_next():
        _log(1, f"Confirmed Step 1: {len(st.session_state['kb_people'])} PEOPLE · {len(st.session_state['kb_actions'])} ACTIONS · {len(st.session_state['kb_things'])} THINGS")
        st.session_state["kb_step"] = 2

    _nav_buttons(on_back=on_back, on_next=on_next,
                 next_label="Confirm Buckets → Continue")

# ── STEP 2 — GROUP & STRUCTURE ────────────────────────────────────────────────

def _build_ontology_graph():
    """Build {nodes, edges} for the ontology view from extracted bucket classes
    + workflow steps. Edges inferred by substring-matching each workflow step's
    role / label / system against PEOPLE / ACTIONS / THINGS class names.

    IDs are namespaced ('people/Csr') to keep buckets distinct when the same
    class name appears in two buckets (e.g. 'Block' in both ACTIONS and THINGS).
    """
    people  = [p["name"] for p in st.session_state.get("kb_people",  []) if p.get("name")]
    actions = [a["name"] for a in st.session_state.get("kb_actions", []) if a.get("name")]
    things  = [t["name"] for t in st.session_state.get("kb_things",  []) if t.get("name")]
    steps   = st.session_state.get("kb_parsed_steps", [])
    user_edges = st.session_state.get("kb_edges", [])

    # bucket-aware id helper
    def _nid(bucket, name): return f"{bucket}/{name}"

    def _match_one(text, candidates):
        if not text or not candidates: return None
        low = text.lower()
        # longest-first → prefer specific match ("CreditOfficer" over "Credit")
        for c in sorted(candidates, key=lambda c: -len(c or "")):
            if c and c.lower() in low:
                return c
        return None

    edges_set = set()
    edges_list = []
    def _add_edge(src_bucket, src_name, tgt_bucket, tgt_name, verb):
        if not src_name or not tgt_name: return
        src_id = _nid(src_bucket, src_name)
        tgt_id = _nid(tgt_bucket, tgt_name)
        if src_id == tgt_id: return
        key = (src_id, tgt_id)
        if key in edges_set: return
        edges_set.add(key)
        edges_list.append({"from": src_id, "to": tgt_id, "label": verb,
                           "src_bucket": src_bucket})

    # heuristic: each workflow step → role → label → system
    for s in steps:
        role_text   = s.get("role")   or ""
        label_text  = s.get("label")  or ""
        system_text = s.get("system") or ""

        p_name = _match_one(role_text,   people)  or _match_one(label_text, people)
        a_name = _match_one(label_text,  actions) or _match_one(role_text,  actions)
        t_name = _match_one(system_text, things)  or _match_one(label_text, things)

        if p_name and a_name: _add_edge("people",  p_name, "actions", a_name, "performs")
        if a_name and t_name: _add_edge("actions", a_name, "things",  t_name, "applies to")
        if p_name and t_name: _add_edge("people",  p_name, "things",  t_name, "uses")

    # Detect user-edges' bucket (best effort — use first bucket the name appears in)
    def _detect_bucket(name):
        if name in people:  return "people"
        if name in actions: return "actions"
        if name in things:  return "things"
        return None

    for e in user_edges:
        s_name, t_name = e.get("src"), e.get("tgt")
        sb = _detect_bucket(s_name)
        tb = _detect_bucket(t_name)
        if sb and tb:
            _add_edge(sb, s_name, tb, t_name, e.get("verb", "related to"))

    # degree per node id
    degree = {}
    for e in edges_list:
        degree[e["from"]] = degree.get(e["from"], 0) + 1
        degree[e["to"]]   = degree.get(e["to"], 0) + 1

    nodes_list = []
    for name in people:
        nid = _nid("people", name); d = degree.get(nid, 0)
        nodes_list.append({"id": nid, "label": name, "group": "people",
                           "value": max(d, 1), "degree": d})
    for name in actions:
        nid = _nid("actions", name); d = degree.get(nid, 0)
        nodes_list.append({"id": nid, "label": name, "group": "actions",
                           "value": max(d, 1), "degree": d})
    for name in things:
        nid = _nid("things", name); d = degree.get(nid, 0)
        nodes_list.append({"id": nid, "label": name, "group": "things",
                           "value": max(d, 1), "degree": d})

    return nodes_list, edges_list


def _layout_force_directed(nodes, edges, width=1180, height=580, iterations=220):
    """Pure-Python Fruchterman-Reingold force-directed layout.
    Bucket-aware seeding: PEOPLE clustered left, ACTIONS middle, THINGS right.
    Returns {node_id: [x, y]}."""
    if not nodes:
        return {}
    n_count = len(nodes)
    # ideal edge length
    k = math.sqrt((width * height) / max(n_count, 1)) * 0.55

    # seed positions in 3 bucket clusters
    cx, cy = width / 2, height / 2
    cluster_x = {"people": width * 0.20, "actions": cx, "things": width * 0.80}
    pos = {}
    by_bucket = {"people": [], "actions": [], "things": []}
    for nd in nodes:
        by_bucket[nd["group"]].append(nd)
    for bucket, items in by_bucket.items():
        bx = cluster_x[bucket]
        m = len(items)
        for i, nd in enumerate(items):
            angle = 2 * math.pi * (i / max(m, 1))
            r = 70 + (i % 4) * 22
            pos[nd["id"]] = [
                bx + r * math.cos(angle),
                cy + r * math.sin(angle),
            ]

    temperature = width / 14
    cooling = temperature / iterations
    node_ids = list(pos.keys())

    for _ in range(iterations):
        disp = {nid: [0.0, 0.0] for nid in node_ids}

        # repulsive forces between every pair
        for i in range(len(node_ids)):
            ux, uy = pos[node_ids[i]]
            for j in range(i + 1, len(node_ids)):
                vx, vy = pos[node_ids[j]]
                dx = ux - vx
                dy = uy - vy
                d = math.hypot(dx, dy) or 0.01
                if d > 4 * k:
                    continue
                force = (k * k) / d
                fx = (dx / d) * force
                fy = (dy / d) * force
                disp[node_ids[i]][0] += fx
                disp[node_ids[i]][1] += fy
                disp[node_ids[j]][0] -= fx
                disp[node_ids[j]][1] -= fy

        # attractive forces along edges
        for e in edges:
            if e["from"] not in pos or e["to"] not in pos:
                continue
            ux, uy = pos[e["from"]]
            vx, vy = pos[e["to"]]
            dx = ux - vx
            dy = uy - vy
            d = math.hypot(dx, dy) or 0.01
            force = (d * d) / k
            fx = (dx / d) * force
            fy = (dy / d) * force
            disp[e["from"]][0] -= fx
            disp[e["from"]][1] -= fy
            disp[e["to"]][0] += fx
            disp[e["to"]][1] += fy

        # weak gravity toward center
        for nid in node_ids:
            px, py = pos[nid]
            disp[nid][0] += (cx - px) * 0.012
            disp[nid][1] += (cy - py) * 0.012

        # apply with temperature cap
        for nid in node_ids:
            dx, dy = disp[nid]
            d = math.hypot(dx, dy) or 0.01
            step = min(d, temperature)
            pos[nid][0] += (dx / d) * step
            pos[nid][1] += (dy / d) * step
            # clamp
            pos[nid][0] = max(60, min(width - 60, pos[nid][0]))
            pos[nid][1] = max(70, min(height - 60, pos[nid][1]))

        temperature = max(temperature - cooling, 0.5)

    return pos


def _esc(s):
    return (str(s) if s is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _render_ontology_view():
    """D3 v7 Force-Directed knowledge graph.
    - Node size = degree (number of connections)
    - Colors: PEOPLE=sage / ACTIONS=lilac / THINGS=olive
    - Hover: connected nodes stay bright, others dim
    - Click: pin highlight; click again or click background to release
    - Drag nodes, drag canvas to pan
    """
    nodes, edges = _build_ontology_graph()

    if not nodes:
        st.info("Nothing to display yet — finish Step 1 to extract the 3 buckets first.")
        return

    counts = {"people": 0, "actions": 0, "things": 0}
    for n in nodes:
        counts[n["group"]] += 1
    max_deg, max_node = 0, "—"
    for n in nodes:
        if n["degree"] > max_deg:
            max_deg, max_node = n["degree"], n["label"]

    # Build D3-compatible data: nodes need 'id', edges need 'source'/'target'
    d3_nodes = [{"id": n["id"], "label": n["label"],
                 "group": n["group"], "degree": n["degree"]} for n in nodes]
    d3_edges = [{"source": e["from"], "target": e["to"],
                 "label": e["label"], "bucket": e["src_bucket"]} for e in edges]

    nodes_json = json.dumps(d3_nodes, ensure_ascii=False)
    edges_json = json.dumps(d3_edges, ensure_ascii=False)

    html_template = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"></script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%;
    background: #fff;
    font-family: 'DM Sans', system-ui, sans-serif;
    overflow: hidden;
  }
  #wrap { display: flex; flex-direction: column; width: 100%; height: 100%; }
  #legend {
    flex: 0 0 auto;
    display: flex; align-items: center; gap: 20px; flex-wrap: wrap;
    padding: 9px 16px;
    background: #faf7f3;
    border-bottom: 1px solid #e2d9ce;
    font-size: 11px; color: #5a5248;
  }
  .leg-item { display: inline-flex; align-items: center; gap: 6px;
    font-weight: 600; font-family: 'DM Mono', monospace; letter-spacing: 0.06em; }
  .leg-dot  { width: 13px; height: 13px; border-radius: 50%; border: 1.5px solid; display:inline-block; }
  .leg-hint { margin-left: auto; color: #9a8e82; font-style: italic; }
  .leg-hint b { color: #c96442; font-style: normal; }
  #canvas { flex: 1 1 auto; overflow: hidden; position: relative; }
  svg { width: 100%; height: 100%; display: block; }

  .link { stroke-opacity: 0.45; }
  .link.dimmed { stroke-opacity: 0.05; }
  .link.highlighted { stroke-opacity: 0.9; stroke-width: 2.5px !important; }

  .node circle {
    cursor: pointer;
    stroke-width: 2px;
    transition: filter 0.15s;
  }
  .node.dimmed circle { opacity: 0.12; }
  .node.dimmed text   { opacity: 0.12; }
  .node.pinned circle { stroke-width: 3.5px; filter: drop-shadow(0 0 6px rgba(201,100,66,0.5)); }

  .node text {
    font-size: 11px;
    font-weight: 600;
    fill: #1a1611;
    pointer-events: none;
    user-select: none;
  }

  /* Tooltip */
  #tooltip {
    position: absolute;
    pointer-events: none;
    background: #1a1611;
    color: #fff;
    padding: 7px 11px;
    border-radius: 6px;
    font-size: 11px;
    line-height: 1.5;
    box-shadow: 0 4px 14px rgba(0,0,0,0.22);
    opacity: 0;
    transition: opacity 0.15s;
    max-width: 220px;
    white-space: pre-wrap;
    z-index: 10;
  }
  #tooltip.visible { opacity: 1; }

  /* Arrow marker */
  marker path { }
</style>
</head>
<body>
<div id="wrap">
  <div id="legend">
    <span class="leg-item">
      <span class="leg-dot" style="background:#D8E2D2;border-color:#4E6B45;"></span>
      PEOPLE &nbsp;__PC__
    </span>
    <span class="leg-item">
      <span class="leg-dot" style="background:#DCD5E3;border-color:#8E7CA8;"></span>
      ACTIONS &nbsp;__AC__
    </span>
    <span class="leg-item">
      <span class="leg-dot" style="background:#E6DBC4;border-color:#8A7B4F;"></span>
      THINGS &nbsp;__TC__
    </span>
    <span class="leg-hint">
      __EC__ relations &nbsp;·&nbsp; biggest hub: <b>__MN__</b> (__MD__ links)
      &nbsp;·&nbsp; drag nodes &nbsp;·&nbsp; click=pin
    </span>
  </div>
  <div id="canvas">
    <div id="tooltip"></div>
  </div>
</div>

<script>
(function() {

var nodesData = __NODES__;
var edgesData = __EDGES__;

if (!nodesData.length) return;

// ── colour maps ───────────────────────────────────────────────────────────────
var fillColor   = { people:'#D8E2D2', actions:'#DCD5E3', things:'#E6DBC4' };
var strokeColor = { people:'#4E6B45', actions:'#8E7CA8', things:'#8A7B4F' };
var edgeColor   = { people:'#7C9B6E', actions:'#8E7CA8', things:'#8A7B4F' };

// ── sizing ────────────────────────────────────────────────────────────────────
var maxDeg = d3.max(nodesData, function(d){ return d.degree; }) || 1;
function nodeRadius(d) { return 14 + (d.degree / maxDeg) * 30; }

// ── SVG setup ─────────────────────────────────────────────────────────────────
var container = document.getElementById('canvas');
var W = container.clientWidth  || 900;
var H = container.clientHeight || 560;

var svg = d3.select('#canvas').append('svg')
  .attr('width',  '100%')
  .attr('height', '100%');

// Arrow markers per bucket colour
var defs = svg.append('defs');
['people','actions','things'].forEach(function(b) {
  defs.append('marker')
    .attr('id',         'arrow-' + b)
    .attr('viewBox',    '0 -5 10 10')
    .attr('refX',       10)
    .attr('refY',       0)
    .attr('markerWidth',  6)
    .attr('markerHeight', 6)
    .attr('orient',     'auto')
    .append('path')
      .attr('d',    'M0,-5L10,0L0,5')
      .attr('fill', edgeColor[b])
      .attr('opacity', 0.7);
});

var g = svg.append('g');

// ── Simulation ────────────────────────────────────────────────────────────────
var sim = d3.forceSimulation(nodesData)
  .force('link',   d3.forceLink(edgesData).id(function(d){ return d.id; })
                    .distance(120).strength(0.4))
  .force('charge', d3.forceManyBody().strength(-320))
  .force('center', d3.forceCenter(W / 2, H / 2))
  .force('collide',d3.forceCollide().radius(function(d){ return nodeRadius(d) + 8; }))
  .force('x',      d3.forceX(W / 2).strength(0.04))
  .force('y',      d3.forceY(H / 2).strength(0.04));

// ── Links ─────────────────────────────────────────────────────────────────────
var link = g.append('g').attr('class','links')
  .selectAll('line')
  .data(edgesData)
  .join('line')
    .attr('class',   'link')
    .attr('stroke',  function(d){ return edgeColor[d.bucket] || '#ccc'; })
    .attr('stroke-width', 1.5)
    .attr('marker-end', function(d){
      return 'url(#arrow-' + (d.bucket || 'people') + ')';
    });

// ── Edge labels (verb) ────────────────────────────────────────────────────────
var edgeLabel = g.append('g')
  .selectAll('text')
  .data(edgesData)
  .join('text')
    .attr('text-anchor', 'middle')
    .attr('font-size',   9)
    .attr('fill',        '#9a8e82')
    .attr('pointer-events', 'none')
    .text(function(d){ return d.label; });

// ── Nodes ─────────────────────────────────────────────────────────────────────
var tooltip = document.getElementById('tooltip');
var pinnedId = null;

var node = g.append('g').attr('class','nodes')
  .selectAll('g')
  .data(nodesData)
  .join('g')
    .attr('class','node')
    .call(
      d3.drag()
        .on('start', function(event, d) {
          if (!event.active) sim.alphaTarget(0.3).restart();
          d.fx = d.x; d.fy = d.y;
        })
        .on('drag',  function(event, d) { d.fx = event.x; d.fy = event.y; })
        .on('end',   function(event, d) {
          if (!event.active) sim.alphaTarget(0);
          d.fx = null; d.fy = null;
        })
    );

node.append('circle')
  .attr('r',      nodeRadius)
  .attr('fill',   function(d){ return fillColor[d.group]   || '#eee'; })
  .attr('stroke', function(d){ return strokeColor[d.group] || '#999'; });

node.append('text')
  .attr('dy', function(d){ return nodeRadius(d) + 13; })
  .attr('text-anchor','middle')
  .style('font-size', function(d){ return Math.max(9, 9 + (d.degree / maxDeg) * 4) + 'px'; })
  .text(function(d){ return d.label; });

// ── Interaction helpers ───────────────────────────────────────────────────────
function getNeighbourIds(nodeId) {
  var ids = new Set([nodeId]);
  edgesData.forEach(function(e) {
    if (e.source.id === nodeId) ids.add(e.target.id);
    if (e.target.id === nodeId) ids.add(e.source.id);
  });
  return ids;
}

function applyHighlight(focusId) {
  var neighbours = getNeighbourIds(focusId);
  node.classed('dimmed',     function(d){ return !neighbours.has(d.id); });
  node.classed('highlighted',function(d){ return neighbours.has(d.id); });
  link.classed('dimmed',     function(d){
    return !(d.source.id === focusId || d.target.id === focusId);
  });
  link.classed('highlighted',function(d){
    return d.source.id === focusId || d.target.id === focusId;
  });
  edgeLabel.style('opacity', function(d){
    return (d.source.id === focusId || d.target.id === focusId) ? 1 : 0;
  });
}

function clearHighlight() {
  node.classed('dimmed',      false);
  node.classed('highlighted', false);
  node.classed('pinned',      false);
  link.classed('dimmed',      false);
  link.classed('highlighted', false);
  edgeLabel.style('opacity', 0);
  pinnedId = null;
}

// Hover
node.on('mouseover', function(event, d) {
  if (pinnedId) return;
  applyHighlight(d.id);
  tooltip.innerHTML = '<b>' + d.label + '</b>' +
    '\\nType: ' + d.group.toUpperCase() +
    '\\nConnections: ' + d.degree;
  tooltip.classList.add('visible');
});
node.on('mousemove', function(event) {
  var rect = container.getBoundingClientRect();
  var x = event.clientX - rect.left + 12;
  var y = event.clientY - rect.top  - 10;
  tooltip.style.left = x + 'px';
  tooltip.style.top  = y + 'px';
});
node.on('mouseout', function() {
  if (pinnedId) return;
  clearHighlight();
  tooltip.classList.remove('visible');
});

// Click → pin / unpin
node.on('click', function(event, d) {
  event.stopPropagation();
  if (pinnedId === d.id) {
    clearHighlight();
    tooltip.classList.remove('visible');
  } else {
    pinnedId = d.id;
    applyHighlight(d.id);
    node.classed('pinned', function(n){ return n.id === d.id; });
    tooltip.innerHTML = '<b>' + d.label + '</b>' +
      '\\nType: ' + d.group.toUpperCase() +
      '\\nConnections: ' + d.degree + ' &nbsp;(pinned)';
    tooltip.classList.add('visible');
  }
});

// Click background → clear pin
svg.on('click', function() {
  clearHighlight();
  tooltip.classList.remove('visible');
});

// Hide edge labels by default
edgeLabel.style('opacity', 0);

// ── Tick ─────────────────────────────────────────────────────────────────────
sim.on('tick', function() {
  link
    .attr('x1', function(d){ return d.source.x; })
    .attr('y1', function(d){ return d.source.y; })
    .attr('x2', function(d){
      var dx = d.target.x - d.source.x;
      var dy = d.target.y - d.source.y;
      var dist = Math.sqrt(dx*dx + dy*dy) || 1;
      var r    = nodeRadius(d.target) + 6;
      return d.target.x - (dx / dist) * r;
    })
    .attr('y2', function(d){
      var dx = d.target.x - d.source.x;
      var dy = d.target.y - d.source.y;
      var dist = Math.sqrt(dx*dx + dy*dy) || 1;
      var r    = nodeRadius(d.target) + 6;
      return d.target.y - (dy / dist) * r;
    });

  edgeLabel
    .attr('x', function(d){ return (d.source.x + d.target.x) / 2; })
    .attr('y', function(d){ return (d.source.y + d.target.y) / 2; });

  node.attr('transform', function(d){
    return 'translate(' + d.x + ',' + d.y + ')';
  });
});

})();
</script>
</body>
</html>"""

    html_doc = (html_template
        .replace("__NODES__", nodes_json)
        .replace("__EDGES__", edges_json)
        .replace("__PC__",    str(counts["people"]))
        .replace("__AC__",    str(counts["actions"]))
        .replace("__TC__",    str(counts["things"]))
        .replace("__EC__",    str(len(edges)))
        .replace("__MN__",    _esc(max_node))
        .replace("__MD__",    str(max_deg))
    )

    components.html(html_doc, height=640, scrolling=False)


def _render_step2():
    st.markdown('<div class="kb-step-title">Step 2 · Structure the Workflow &amp; Relations</div>', unsafe_allow_html=True)
    st.caption("Review the workflow and the Ontology schema. Confirm to generate Slide 2.")

    # ── 1. Auto-Drawn Workflow Diagram ────────────────────────────────────
    steps = st.session_state.get("kb_parsed_steps", [])
    if steps:
        st.markdown(
            '<div class="kb-sub-header" style="margin-top:14px;">'
            'Auto-Drawn Workflow Diagram'
            '</div>',
            unsafe_allow_html=True)
        st.caption(
            f"**{len(steps)}** workflow step(s) reconstructed from the uploaded document."
        )
        _render_workflow_diagram(steps)
        st.markdown("<br/>", unsafe_allow_html=True)

    # ── Ontology View ────────────────────────────────────────────────────
    st.markdown(
        '<div class="kb-sub-header" style="margin-top:8px;">'
        'Ontology View  ·  3 Buckets &amp; their Relations'
        '</div>',
        unsafe_allow_html=True)
    st.caption(
        "Every fact in the KB is a path through these labeled arrows  ·  "
        "stereotypes follow W3C PROV-O (Agent / Activity / Entity)."
    )
    _render_ontology_view()

    st.markdown("---")
    _changelog_expander(2)

    def on_back():
        st.session_state["kb_step"] = 1

    def on_next():
        _log(2, "Confirmed Step 2: ABox structure and workflow relations")
        st.session_state["kb_step"] = 3

    _nav_buttons(on_back=on_back, on_next=on_next,
                 next_label="Confirm Structure → Continue")

# ── STEP 3 — DEFINE THE TBOX (RULES) ─────────────────────────────────────────

def _render_rule_card(rule: dict, layer: str, idx: int) -> bool:
    """Render one editable rule card. Layer: 'business' / 'shacl' / 'owl'.
    Returns True if the user clicked delete."""
    deleted = False

    layer_meta = {
        "business": {"badge": "BUSINESS RULE", "icon": "▸", "css": "biz"},
        "shacl":    {"badge": "SHACL CONSTRAINT", "icon": "⚠", "css": "shacl"},
        "owl":      {"badge": "OWL INFERENCE", "icon": "◇", "css": "owl"},
    }[layer]

    with st.container():
        # ── Card header (read-only display) ────────────────────────────────
        st.markdown(
            f'<div class="kb-rule-card kb-rule-{layer_meta["css"]}">'
            f'  <div class="kb-rule-head">'
            f'    <span class="kb-rule-badge">{layer_meta["icon"]} &nbsp;{layer_meta["badge"]}</span>'
            f'    <span class="kb-rule-id">{rule["id"]}</span>'
            f'  </div>'
            f'  <div class="kb-rule-name">{rule["name"]}</div>',
            unsafe_allow_html=True,
        )

        # ── Layer-specific body (read-only IF/THEN style) ──────────────────
        if layer == "business":
            st.markdown(
                f'<div class="kb-rule-body">'
                f'  <div class="kb-rule-line"><span class="kw">WHEN</span> &nbsp; {rule["when"]}</div>'
                f'  <div class="kb-rule-line"><span class="kw">THEN</span> &nbsp; {rule["then"]}</div>'
                f'  <div class="kb-rule-meta">accountable: <b>{rule["actor"]}</b></div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        elif layer == "shacl":
            sev_color = "#c96442" if rule["severity"] == "Violation" else "#d4a853"
            st.markdown(
                f'<div class="kb-rule-body">'
                f'  <div class="kb-rule-line"><span class="kw">APPLIES TO</span> &nbsp; {rule["applies_to"]}</div>'
                f'  <div class="kb-rule-line"><span class="kw">MUST HAVE</span> &nbsp; {rule["must_have"]}</div>'
                f'  <div class="kb-rule-line"><span class="kw">ELSE</span> &nbsp; "{rule["fail_msg"]}"</div>'
                f'  <div class="kb-rule-meta">severity: <b style="color:{sev_color};">{rule["severity"]}</b></div>'
                f'</div>',
                unsafe_allow_html=True,
            )
        else:  # owl
            st.markdown(
                f'<div class="kb-rule-body">'
                f'  <div class="kb-rule-line"><span class="kw">FORMAL</span> &nbsp; <code>{rule["logic"]}</code></div>'
                f'  <div class="kb-rule-line kb-rule-plain">{rule["plain"]}</div>'
                f'  <div class="kb-rule-meta">auto-applies to: <b>{rule["inferred_for"]}</b></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        st.markdown(
            f'  <div class="kb-rule-source">↩ source: <code>{rule["source"]}</code></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # ── Inline edit toggle ─────────────────────────────────────────────
        edit_key = f"edit_{layer}_{idx}"
        is_editing = st.session_state.get(edit_key, False)

        c_edit, c_del, _spacer = st.columns([1, 1, 6])
        with c_edit:
            label = "Done" if is_editing else "Edit"
            if st.button(label, key=f"{layer}_edit_btn_{idx}",
                         use_container_width=True):
                st.session_state[edit_key] = not is_editing
                st.rerun()
        with c_del:
            if st.button("Delete", key=f"{layer}_del_btn_{idx}",
                         use_container_width=True):
                deleted = True

        if is_editing:
            with st.expander("Edit fields", expanded=True):
                new_name = st.text_input("Name", rule["name"], key=f"{layer}_name_{idx}")
                if new_name != rule["name"]:
                    _log(3, f"{layer.upper()} {rule['id']}: name updated")
                    rule["name"] = new_name

                if layer == "business":
                    nw = st.text_input("WHEN", rule["when"], key=f"{layer}_when_{idx}")
                    nt = st.text_input("THEN", rule["then"], key=f"{layer}_then_{idx}")
                    na = st.text_input("Accountable", rule["actor"], key=f"{layer}_actor_{idx}")
                    for fld, new_val, old_val in (("when", nw, rule["when"]),
                                                  ("then", nt, rule["then"]),
                                                  ("actor", na, rule["actor"])):
                        if new_val != old_val:
                            _log(3, f"{rule['id']}: {fld} updated")
                            rule[fld] = new_val
                elif layer == "shacl":
                    na = st.text_input("Applies to", rule["applies_to"], key=f"{layer}_appl_{idx}")
                    nm = st.text_input("Must have", rule["must_have"], key=f"{layer}_must_{idx}")
                    nf = st.text_input("Fail message", rule["fail_msg"], key=f"{layer}_fail_{idx}")
                    ns = st.selectbox("Severity", ["Violation","Warning","Info"],
                                      index=["Violation","Warning","Info"].index(rule["severity"]),
                                      key=f"{layer}_sev_{idx}")
                    for fld, new_val, old_val in (("applies_to", na, rule["applies_to"]),
                                                  ("must_have", nm, rule["must_have"]),
                                                  ("fail_msg", nf, rule["fail_msg"]),
                                                  ("severity", ns, rule["severity"])):
                        if new_val != old_val:
                            _log(3, f"{rule['id']}: {fld} updated")
                            rule[fld] = new_val
                else:  # owl
                    nl = st.text_input("Logic expression", rule["logic"], key=f"{layer}_logic_{idx}")
                    np = st.text_area("Plain-language", rule["plain"], height=80,
                                      key=f"{layer}_plain_{idx}")
                    ni = st.text_input("Inferred for", rule["inferred_for"], key=f"{layer}_inf_{idx}")
                    for fld, new_val, old_val in (("logic", nl, rule["logic"]),
                                                  ("plain", np, rule["plain"]),
                                                  ("inferred_for", ni, rule["inferred_for"])):
                        if new_val != old_val:
                            _log(3, f"{rule['id']}: {fld} updated")
                            rule[fld] = new_val

                ns2 = st.text_input("Source (VSM ref)", rule["source"], key=f"{layer}_src_{idx}")
                if ns2 != rule["source"]:
                    _log(3, f"{rule['id']}: source updated")
                    rule["source"] = ns2

        st.markdown('<div style="height:14px;"></div>', unsafe_allow_html=True)

    return deleted


def _render_step3():
    st.markdown('<div class="kb-step-title">Step 3 · Extract &amp; Define the Rules</div>',
                unsafe_allow_html=True)
    st.caption(
        "The workflow only shows the happy path. Real intelligence lives in the rules. "
        "Three layers — Business Rules, SHACL constraints, OWL inferences — extracted from the same workflow."
    )

    # ── Keep edges populated for downstream Slide 3 generation ────────────
    if not st.session_state.get("kb_step3_initialized"):
        _, inferred_edges = _build_ontology_graph()
        populated, seen = [], set()
        for e in inferred_edges:
            src = e["from"].split("/")[-1]
            tgt = e["to"].split("/")[-1]
            key = (src, e["label"], tgt)
            if key not in seen:
                seen.add(key)
                populated.append({
                    "src": src, "tgt": tgt, "verb": e["label"],
                    "color_key": e["src_bucket"].upper(), "dashed": False,
                })
        st.session_state["kb_edges"] = populated
        st.session_state["kb_step3_initialized"] = True

    # ── Top: explainer banner ─────────────────────────────────────────────
    st.markdown(
        '<div class="kb-tbox-banner">'
        '  <div class="kb-tbox-banner-title">Why this matters</div>'
        '  <div class="kb-tbox-banner-body">'
        '    Ontology like a <b>map</b>. Rules like <b>traffic laws</b> on that map. '
        '    Without rules, the Agent knows the roads — but doesn\'t know when to stop, who can override, or what triggers a block. '
        '    Every rule below traces back to a specific VSM step (<code>↩ source</code>).'
        '  </div>'
        '</div>',
        unsafe_allow_html=True,
    )

    rule_col, supp_col = st.columns([3, 2])

    with rule_col:
        # ── Layer 1: Business Rules ───────────────────────────────────────
        biz_rules = st.session_state["kb_business_rules"]
        st.markdown(
            f'<div class="kb-tbox-section">'
            f'  <div class="kb-tbox-section-head">'
            f'    <span class="kb-tbox-num">01</span>'
            f'    <span class="kb-tbox-title">Business Rules</span>'
            f'    <span class="kb-tbox-count">{len(biz_rules)} rules</span>'
            f'  </div>'
            f'  <div class="kb-tbox-section-sub">Human-readable IF/THEN — directly from workflow decision points.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        to_del = []
        for i, rule in enumerate(biz_rules):
            if _render_rule_card(rule, "business", i):
                to_del.append(i)
        for idx in sorted(to_del, reverse=True):
            _log(3, f"Deleted business rule {biz_rules[idx]['id']}")
            biz_rules.pop(idx)
        if st.button("＋ Add Business Rule", key="add_biz_rule"):
            new_id = f"R_NEW_{len(biz_rules)+1:03d}"
            biz_rules.append({
                "id": new_id, "name": "新规则",
                "when": "condition here", "then": "action here",
                "actor": "Responsible Team", "source": "VSM-?",
            })
            _log(3, f"Added new business rule {new_id}")
            st.rerun()
        st.session_state["kb_business_rules"] = biz_rules

        st.markdown('<div style="height:24px;"></div>', unsafe_allow_html=True)

        # ── Layer 2: SHACL Constraints ────────────────────────────────────
        shacl_rules = st.session_state["kb_shacl_rules"]
        st.markdown(
            f'<div class="kb-tbox-section">'
            f'  <div class="kb-tbox-section-head">'
            f'    <span class="kb-tbox-num">02</span>'
            f'    <span class="kb-tbox-title">SHACL Constraints</span>'
            f'    <span class="kb-tbox-count">{len(shacl_rules)} constraints</span>'
            f'  </div>'
            f'  <div class="kb-tbox-section-sub">Machine-verifiable shapes — the KB auto-rejects any data that violates these.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        to_del = []
        for i, rule in enumerate(shacl_rules):
            if _render_rule_card(rule, "shacl", i):
                to_del.append(i)
        for idx in sorted(to_del, reverse=True):
            _log(3, f"Deleted SHACL constraint {shacl_rules[idx]['id']}")
            shacl_rules.pop(idx)
        if st.button("＋ Add SHACL Constraint", key="add_shacl_rule"):
            new_id = f"SH_{len(shacl_rules)+1:03d}"
            shacl_rules.append({
                "id": new_id, "name": "新约束",
                "applies_to": "TargetClass",
                "must_have": "property constraint",
                "fail_msg": "violation message",
                "severity": "Violation", "source": "VSM-?",
            })
            _log(3, f"Added new SHACL constraint {new_id}")
            st.rerun()
        st.session_state["kb_shacl_rules"] = shacl_rules

        st.markdown('<div style="height:24px;"></div>', unsafe_allow_html=True)

        # ── Layer 3: OWL Inferences ───────────────────────────────────────
        owl_rules = st.session_state["kb_owl_rules"]
        st.markdown(
            f'<div class="kb-tbox-section">'
            f'  <div class="kb-tbox-section-head">'
            f'    <span class="kb-tbox-num">03</span>'
            f'    <span class="kb-tbox-title">OWL Inferences</span>'
            f'    <span class="kb-tbox-count">{len(owl_rules)} class rules</span>'
            f'  </div>'
            f'  <div class="kb-tbox-section-sub">Auto-classification — define a class once, the KB infers membership forever.</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        to_del = []
        for i, rule in enumerate(owl_rules):
            if _render_rule_card(rule, "owl", i):
                to_del.append(i)
        for idx in sorted(to_del, reverse=True):
            _log(3, f"Deleted OWL inference {owl_rules[idx]['id']}")
            owl_rules.pop(idx)
        if st.button("＋ Add OWL Inference", key="add_owl_rule"):
            new_id = f"OWL_{len(owl_rules)+1:03d}"
            owl_rules.append({
                "id": new_id, "name": "新推理",
                "logic": "ClassA ≡ ClassB ⊓ (property = value)",
                "plain": "natural-language explanation",
                "inferred_for": "examples", "source": "VSM-?",
            })
            _log(3, f"Added new OWL inference {new_id}")
            st.rerun()
        st.session_state["kb_owl_rules"] = owl_rules

    with supp_col:
        st.markdown(
            f"""<div class="kb-supplement kb-tbox-supp">
              <div class="kb-supp-title">3 Layers, 1 Goal</div>
              <div class="kb-supp-row" style="margin-bottom:14px;">
                Each layer answers a different question — together they make every AI decision <b>auditable</b>.
              </div>

              <div class="kb-tbox-layer-card kb-tbox-layer-biz">
                <div class="kb-tbox-layer-head">▸ BUSINESS RULE</div>
                <div class="kb-tbox-layer-body">
                  <i>"What should the agent <b>do</b> here?"</i><br/>
                  IF / THEN logic that business users wrote.
                </div>
              </div>

              <div class="kb-tbox-layer-card kb-tbox-layer-shacl">
                <div class="kb-tbox-layer-head">⚠ SHACL CONSTRAINT</div>
                <div class="kb-tbox-layer-body">
                  <i>"Is this data even <b>valid</b>?"</i><br/>
                  Machine-checkable gates — the KB throws errors when violated.
                </div>
              </div>

              <div class="kb-tbox-layer-card kb-tbox-layer-owl">
                <div class="kb-tbox-layer-head">◇ OWL INFERENCE</div>
                <div class="kb-tbox-layer-body">
                  <i>"What <b>type</b> of thing is this?"</i><br/>
                  Define once, KB auto-classifies forever.
                </div>
              </div>

              <div style="margin-top:18px; padding-top:14px; border-top:1px solid #e2d9ce;">
                <div class="kb-supp-row" style="font-size:11px; color:#9a8e82;">
                  <b style="color:#c96442;">↩ source</b> traces every rule back to its origin —
                  a specific row in the L'Oréal VSM document. This is what makes AI decisions
                  <b>defensible in audit</b>.
                </div>
              </div>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    _changelog_expander(3)

    def on_back():
        st.session_state["kb_step"] = 2

    def on_next():
        n_biz = len(st.session_state["kb_business_rules"])
        n_sh  = len(st.session_state["kb_shacl_rules"])
        n_owl = len(st.session_state["kb_owl_rules"])
        _log(3, f"Confirmed Tbox: {n_biz} business · {n_sh} SHACL · {n_owl} OWL")
        st.session_state["kb_step"] = 4

    _nav_buttons(on_back=on_back, on_next=on_next,
                 next_label="Confirm Tbox → Export KB")

# ── KB EXPORT GENERATORS ──────────────────────────────────────────────────────
# Produce real, importable artifacts for an ontology platform.
# ABox  → Cypher (Neo4j)         · instance nodes + relationships
# TBox  → Turtle (RDF / SHACL / OWL)  · schema + constraints + inferences
# Rules → JSON                   · Business Rules (loaded as Rule nodes)

def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (name or "process").lower()).strip("_") or "process"

def _safe_id(name: str) -> str:
    """Cypher / Turtle identifier-safe form of a label."""
    return re.sub(r"\W+", "_", (name or "").strip()).strip("_") or "node"


def _build_abox_cypher() -> str:
    """ABox as Neo4j Cypher CREATE statements — directly runnable in cypher-shell."""
    proc = st.session_state.get("kb_process_name", "Process")
    people  = st.session_state.get("kb_people",  [])
    actions = st.session_state.get("kb_actions", [])
    things  = st.session_state.get("kb_things",  [])
    edges   = st.session_state.get("kb_edges",   [])

    lines = [
        f"// Neo4j ABox export — {proc}",
        f"// Generated by L'Oréal O2D KB Builder",
        f"// Import:  cypher-shell -u neo4j -p <pwd> < {_slugify(proc)}_abox.cypher",
        "",
        "// ── Clear existing process scope (optional, remove if appending) ──",
        f"// MATCH (n {{process: \"{proc}\"}}) DETACH DELETE n;",
        "",
        "// ── PEOPLE instances ─────────────────────────────────────────────",
    ]
    for p in people:
        nid = _safe_id(p.get("name"))
        label = (p.get("name") or "").replace('"', '\\"')
        stereo = (p.get("stereotype") or "Role").replace('"', '\\"')
        lines.append(
            f'CREATE (p_{nid}:PEOPLE:{stereo} '
            f'{{name: "{label}", stereotype: "{stereo}", process: "{proc}"}});'
        )

    lines += ["", "// ── ACTIONS instances ────────────────────────────────────────────"]
    for a in actions:
        nid = _safe_id(a.get("name"))
        label = (a.get("name") or "").replace('"', '\\"')
        stereo = (a.get("stereotype") or "ACTION").replace('"', '\\"')
        sid = (a.get("step_ids") or "").replace('"', '\\"')
        lines.append(
            f'CREATE (a_{nid}:ACTION:{stereo} '
            f'{{name: "{label}", stereotype: "{stereo}", stepIds: "{sid}", process: "{proc}"}});'
        )

    lines += ["", "// ── THINGS instances ─────────────────────────────────────────────"]
    for t in things:
        nid = _safe_id(t.get("name"))
        label = (t.get("name") or "").replace('"', '\\"')
        stereo = (t.get("stereotype") or "Resource").replace('"', '\\"')
        grp = (t.get("group") or "").replace('"', '\\"')
        lines.append(
            f'CREATE (t_{nid}:THINGS:{stereo} '
            f'{{name: "{label}", stereotype: "{stereo}", group: "{grp}", process: "{proc}"}});'
        )

    lines += ["", "// ── Relationships (edges from Step 3 inference) ──────────────────"]
    for e in edges:
        src = (e.get("src") or "").replace('"', '\\"')
        tgt = (e.get("tgt") or "").replace('"', '\\"')
        rel = _safe_id(e.get("verb"))
        if not (src and tgt and rel):
            continue
        lines.append(
            f'MATCH (s {{name: "{src}"}}), (t {{name: "{tgt}"}}) '
            f'CREATE (s)-[:{rel}]->(t);'
        )

    return "\n".join(lines) + "\n"


def _build_business_rules_cypher() -> str:
    """Business Rules as Neo4j Rule nodes — each rule becomes a queryable node."""
    proc = st.session_state.get("kb_process_name", "Process")
    rules = st.session_state.get("kb_business_rules", [])
    lines = [
        f"// Neo4j Business Rules export — {proc}",
        f"// Each rule becomes a :Rule node, queryable by RuleID and traceable to VSM.",
        "",
    ]
    for r in rules:
        rid = r.get("id", "R_UNKNOWN").replace('"', '\\"')
        name = (r.get("name") or "").replace('"', '\\"')
        when = (r.get("when") or "").replace('"', '\\"')
        then = (r.get("then") or "").replace('"', '\\"')
        actor = (r.get("actor") or "").replace('"', '\\"')
        src = (r.get("source") or "").replace('"', '\\"')
        lines.append(
            f'CREATE (:Rule:BusinessRule {{'
            f'ruleId: "{rid}", name: "{name}", '
            f'condition: "{when}", outcome: "{then}", '
            f'accountable: "{actor}", source: "{src}", process: "{proc}"}});'
        )
    return "\n".join(lines) + "\n"


def _build_shacl_ttl() -> str:
    """SHACL constraints as RDF Turtle (.ttl) — importable via pySHACL / RDFLib."""
    proc = st.session_state.get("kb_process_name", "Process")
    rules = st.session_state.get("kb_shacl_rules", [])
    out = [
        f"# SHACL constraints — {proc}",
        f"# Validate with: pyshacl -s {_slugify(proc)}_shacl.ttl -d <data.ttl>",
        "",
        "@prefix sh:     <http://www.w3.org/ns/shacl#> .",
        "@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .",
        "@prefix loreal: <http://loreal.com/ontology#> .",
        "",
    ]
    for r in rules:
        rid = r.get("id", "SH_000")
        name = (r.get("name") or "").replace('"', '\\"')
        applies = (r.get("applies_to") or "").replace('"', '\\"')
        must = (r.get("must_have") or "").replace('"', '\\"')
        fail = (r.get("fail_msg") or "").replace('"', '\\"')
        sev = (r.get("severity") or "Violation")
        src = (r.get("source") or "").replace('"', '\\"')
        # Extract target class — best effort: take last CamelCase token of "applies_to"
        target_match = re.findall(r"[A-Z][A-Za-z]+", applies)
        target_cls = target_match[-1] if target_match else "Thing"
        sev_iri = {"Violation": "sh:Violation",
                   "Warning":   "sh:Warning",
                   "Info":      "sh:Info"}.get(sev, "sh:Violation")
        out += [
            f"# ── {rid} · {name}",
            f"loreal:{rid} a sh:NodeShape ;",
            f'    rdfs:label "{name}" ;',
            f"    sh:targetClass loreal:{target_cls} ;",
            f"    sh:property [",
            f"        sh:path loreal:hasConstraint ;",
            f'        sh:message "{fail}" ;',
            f"        sh:severity {sev_iri} ;",
            f'        rdfs:comment "{must}"',
            f"    ] ;",
            f'    loreal:vsmSource "{src}" .',
            "",
        ]
    return "\n".join(out)


def _build_owl_ttl() -> str:
    """OWL class definitions as RDF Turtle — for OWL-RL / HermiT / RDFLib."""
    proc = st.session_state.get("kb_process_name", "Process")
    rules = st.session_state.get("kb_owl_rules", [])
    out = [
        f"# OWL class inferences — {proc}",
        f"# Reason with: owl-rl / HermiT / Pellet",
        "",
        "@prefix owl:    <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix loreal: <http://loreal.com/ontology#> .",
        "",
    ]
    for r in rules:
        rid = r.get("id", "OWL_000")
        name = (r.get("name") or "").replace('"', '\\"')
        logic = (r.get("logic") or "").replace('"', '\\"')
        plain = (r.get("plain") or "").replace('"', '\\"')
        inferred = (r.get("inferred_for") or "").replace('"', '\\"')
        src = (r.get("source") or "").replace('"', '\\"')
        # Extract class name from logic — first CamelCase token
        cls_match = re.findall(r"[A-Z][A-Za-z]+", logic)
        cls_name = cls_match[0] if cls_match else rid
        out += [
            f"# ── {rid} · {name}",
            f"loreal:{cls_name} a owl:Class ;",
            f'    rdfs:label "{name}" ;',
            f'    rdfs:comment "{logic}" ;',
            f'    loreal:plainLanguage "{plain}" ;',
            f'    loreal:inferredFor "{inferred}" ;',
            f'    loreal:vsmSource "{src}" .',
            "",
        ]
    return "\n".join(out)


def _build_business_rules_json() -> str:
    """Business Rules as JSON — portable to any rules engine."""
    proc = st.session_state.get("kb_process_name", "Process")
    payload = {
        "process": proc,
        "exportedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "ruleCount": len(st.session_state.get("kb_business_rules", [])),
        "rules": st.session_state.get("kb_business_rules", []),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _build_changelog_md() -> str:
    proc = st.session_state.get("kb_process_name", "Process")
    log = st.session_state.get("kb_changelog", [])
    md = [f"# KB Builder Change Log — {proc}", ""]
    for e in log:
        md.append(f"- `[Step {e['step']}] {e['ts']}` {e['action']}")
    return "\n".join(md) + "\n"


def _build_kb_bundle_zip() -> bytes:
    """Zip all KB export files together."""
    import zipfile
    proc_slug = _slugify(st.session_state.get("kb_process_name", "process"))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{proc_slug}_abox.cypher",           _build_abox_cypher())
        zf.writestr(f"{proc_slug}_business_rules.cypher", _build_business_rules_cypher())
        zf.writestr(f"{proc_slug}_business_rules.json",   _build_business_rules_json())
        zf.writestr(f"{proc_slug}_shacl.ttl",             _build_shacl_ttl())
        zf.writestr(f"{proc_slug}_owl.ttl",               _build_owl_ttl())
        zf.writestr(f"{proc_slug}_changelog.md",          _build_changelog_md())
    return buf.getvalue()


# ── STEP 4 — EXPORT TO ONTOLOGY PLATFORM ─────────────────────────────────────

def _render_step4():
    proc = st.session_state.get("kb_process_name", "process")
    slug = _slugify(proc)

    n_people  = len(st.session_state.get("kb_people",  []))
    n_actions = len(st.session_state.get("kb_actions", []))
    n_things  = len(st.session_state.get("kb_things",  []))
    n_edges   = len(st.session_state.get("kb_edges",   []))
    n_biz     = len(st.session_state.get("kb_business_rules", []))
    n_shacl   = len(st.session_state.get("kb_shacl_rules",    []))
    n_owl     = len(st.session_state.get("kb_owl_rules",      []))

    n_abox_total = n_people + n_actions + n_things
    n_tbox_total = n_biz + n_shacl + n_owl

    st.markdown(
        '<div class="kb-step-title">✓ Export to Knowledge Base</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"Knowledge Base for **{proc}** is ready. Download the files below and import "
        "them into your knowledge base (Neo4j + RDFLib / pySHACL)."
    )

    # ── Summary metrics ─────────────────────────────────────────────────────
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("ABox Instances",       n_abox_total,
              f"{n_people} people · {n_actions} actions · {n_things} things")
    m2.metric("ABox Relationships",   n_edges, "from workflow")
    m3.metric("TBox Rules",           n_tbox_total,
              f"{n_biz} biz · {n_shacl} SHACL · {n_owl} OWL")
    m4.metric("Export Files",         6, "Cypher · Turtle · JSON · MD")

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)

    # ── File summary table ───────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="kb-export-table-wrap">
        <table class="kb-export-table">
          <thead>
            <tr>
              <th style="width:8%;">Layer</th>
              <th style="width:24%;">File</th>
              <th style="width:10%;">Format</th>
              <th style="width:36%;">Content</th>
              <th style="width:22%;">Target Platform</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><span class="kb-pill kb-pill-abox">ABox</span></td>
              <td><code>{slug}_abox.cypher</code></td>
              <td>Cypher</td>
              <td>{n_abox_total} instance nodes (PEOPLE / ACTIONS / THINGS) + {n_edges} relationships</td>
              <td>Neo4j / Memgraph</td>
            </tr>
            <tr>
              <td><span class="kb-pill kb-pill-abox">ABox</span></td>
              <td><code>{slug}_business_rules.cypher</code></td>
              <td>Cypher</td>
              <td>{n_biz} :Rule nodes (IF/THEN logic, queryable by ruleId)</td>
              <td>Neo4j / Memgraph</td>
            </tr>
            <tr>
              <td><span class="kb-pill kb-pill-tbox">TBox</span></td>
              <td><code>{slug}_business_rules.json</code></td>
              <td>JSON</td>
              <td>{n_biz} portable business rules (for any rule engine / LangGraph agent)</td>
              <td>LangGraph / Python</td>
            </tr>
            <tr>
              <td><span class="kb-pill kb-pill-tbox">TBox</span></td>
              <td><code>{slug}_shacl.ttl</code></td>
              <td>Turtle (RDF)</td>
              <td>{n_shacl} SHACL NodeShapes — machine-validated constraints</td>
              <td>pySHACL / TopBraid / Stardog</td>
            </tr>
            <tr>
              <td><span class="kb-pill kb-pill-tbox">TBox</span></td>
              <td><code>{slug}_owl.ttl</code></td>
              <td>Turtle (RDF)</td>
              <td>{n_owl} OWL class definitions — auto-classification rules</td>
              <td>OWL-RL / HermiT / Protégé</td>
            </tr>
            <tr>
              <td><span class="kb-pill kb-pill-meta">Audit</span></td>
              <td><code>{slug}_changelog.md</code></td>
              <td>Markdown</td>
              <td>Full timestamped edit history across all steps (for compliance)</td>
              <td>Git / SharePoint</td>
            </tr>
          </tbody>
        </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)

    # ── Download buttons ────────────────────────────────────────────────────
    st.markdown('<div class="kb-sub-header">Download Files</div>', unsafe_allow_html=True)

    r1c1, r1c2, r1c3 = st.columns(3)
    with r1c1:
        st.download_button(
            "⬇  ABox · Cypher",
            data=_build_abox_cypher(),
            file_name=f"{slug}_abox.cypher",
            mime="text/plain",
            key="dl_abox_cy",
            use_container_width=True,
        )
    with r1c2:
        st.download_button(
            "⬇  Business Rules · Cypher",
            data=_build_business_rules_cypher(),
            file_name=f"{slug}_business_rules.cypher",
            mime="text/plain",
            key="dl_biz_cy",
            use_container_width=True,
        )
    with r1c3:
        st.download_button(
            "⬇  Business Rules · JSON",
            data=_build_business_rules_json(),
            file_name=f"{slug}_business_rules.json",
            mime="application/json",
            key="dl_biz_json",
            use_container_width=True,
        )

    r2c1, r2c2, r2c3 = st.columns(3)
    with r2c1:
        st.download_button(
            "⬇  SHACL · Turtle",
            data=_build_shacl_ttl(),
            file_name=f"{slug}_shacl.ttl",
            mime="text/turtle",
            key="dl_shacl",
            use_container_width=True,
        )
    with r2c2:
        st.download_button(
            "⬇  OWL · Turtle",
            data=_build_owl_ttl(),
            file_name=f"{slug}_owl.ttl",
            mime="text/turtle",
            key="dl_owl",
            use_container_width=True,
        )
    with r2c3:
        st.download_button(
            "⬇  Change Log · Markdown",
            data=_build_changelog_md(),
            file_name=f"{slug}_changelog.md",
            mime="text/markdown",
            key="dl_log",
            use_container_width=True,
        )

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
    bundle_col, _, reset_col = st.columns([3, 4, 2])
    with bundle_col:
        st.download_button(
            "📦  Download All as ZIP",
            data=_build_kb_bundle_zip(),
            file_name=f"{slug}_kb_bundle.zip",
            mime="application/zip",
            key="dl_zip",
            use_container_width=True,
            type="primary",
        )
    with reset_col:
        if st.button("↺ Start New Process", key="reset_btn",
                     use_container_width=True):
            _reset()
            st.rerun()

    # ── File preview (collapsed) ────────────────────────────────────────────
    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
    with st.expander("👁  Preview generated files", expanded=False):
        tabs = st.tabs(["ABox.cypher", "BizRules.cypher", "BizRules.json",
                        "SHACL.ttl", "OWL.ttl", "Changelog.md"])
        with tabs[0]: st.code(_build_abox_cypher(),           language="cypher")
        with tabs[1]: st.code(_build_business_rules_cypher(), language="cypher")
        with tabs[2]: st.code(_build_business_rules_json(),   language="json")
        with tabs[3]: st.code(_build_shacl_ttl(),             language="turtle")
        with tabs[4]: st.code(_build_owl_ttl(),               language="turtle")
        with tabs[5]: st.code(_build_changelog_md(),          language="markdown")

# ── MAIN RENDER ──────────────────────────────────────────────────────────────

def render():
    _init()

    subtab_a, subtab_b = st.tabs(["📐  Design Principles", "🏗️  Builder Wizard"])

    with subtab_a:
        _render_design_principles()

    with subtab_b:
        step = st.session_state["kb_step"]
        _scroll_to_top_if_step_changed(step)
        _progress_bar(step)
        st.markdown("<br/>", unsafe_allow_html=True)

        if step == 0:
            _render_step0()
        elif step == 1:
            _render_step1()
        elif step == 2:
            _render_step2()
        elif step == 3:
            _render_step3()
        elif step >= 4:
            _render_step4()
