"""VSM Process Flowchart — parsed from VSM L4-L5 data, rendered with Plotly.

Anthropic-style dark theme, horizontal layout (LR), swimlane by role,
with rich hover annotations: role, system, automation status, pain points.
"""

import math
import streamlit as st
import plotly.graph_objects as go
from typing import Optional


# ── Color palette (Anthropic-style) ─────────────────────────────────────────
_BG = "#0D0D0D"
_PANEL_BG = "#161616"
_BORDER = "#2A2A2A"

_NODE_COLORS = {
    "auto":      {"fill": "#7C3AED", "stroke": "#A855F7", "text": "#FFFFFF"},  # violet — automated
    "manual":    {"fill": "#1D3461", "stroke": "#3B82F6", "text": "#FFFFFF"},  # blue — manual
    "decision":  {"fill": "#0F3A2A", "stroke": "#10B981", "text": "#FFFFFF"},  # green — decision gate
    "pain":      {"fill": "#4A1A0A", "stroke": "#F97316", "text": "#FFFFFF"},  # orange-red — pain point
    "start_end": {"fill": "#1A1A1A", "stroke": "#6B7280", "text": "#9CA3AF"},  # grey — terminal
}

_SWIMLANE_COLORS = {
    "KA":    "#1A1025",
    "CSR":   "#0D1A2E",
    "KAM":   "#0D2020",
    "KASC":  "#1A1A0D",
    "NEO":   "#1A0D25",
    "-":     "#131313",
}

_EDGE_COLOR = "#4B5563"
_EDGE_ACTIVE = "#A855F7"


# ── VSM data: KA EDI Order Creation process ─────────────────────────────────
# Parsed from: VSM Template - Order Creation - KA via app EDI PaaS & Manual vF
# Each node: id, label, description, responsible, system, automation, has_pain, predecessor, successor

VSM_KA_EDI_NODES = [
    {
        "id": "start_edi",
        "label": "EDI Start",
        "description": "KA EDI订单流程开始",
        "responsible": "-",
        "system": "-",
        "automation": "auto",
        "has_pain": False,
        "predecessor": [],
        "successor": ["n10"],
    },
    {
        "id": "n10",
        "label": "KA下单",
        "description": "KA客户通过KA平台下单",
        "responsible": "KA",
        "system": "Client Platform",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["start_edi"],
        "successor": ["n20"],
        "annotation": "客户自行在KA平台（屈臣氏/天猫等）\n操作下单，Likelihood: 97%",
    },
    {
        "id": "n20",
        "label": "NEO自动建单",
        "description": "订单自动集成至NEO系统，Sales Order创建",
        "responsible": "系统",
        "system": "NEO",
        "automation": "auto",
        "has_pain": False,
        "predecessor": ["n10"],
        "successor": ["n30"],
        "annotation": "全自动集成，Likelihood: 100%\n可扩展性: 高",
    },
    {
        "id": "n30",
        "label": "CSR核查集成",
        "description": "CSR手动登录各KA平台核查订单是否成功集成至NEO",
        "responsible": "CSR",
        "system": "NEO / Client Platform",
        "automation": "manual",
        "has_pain": True,
        "predecessor": ["n20"],
        "successor": ["n40", "n50", "n60", "n70"],
        "annotation": "⚠️ 痛点：\n① 须逐一登录各KA平台（无法批量）\n② 真人登录验证阻断自动化\n③ KA订单时效紧，须持续人工盯盘",
    },
    {
        "id": "n40",
        "label": "查EDI失败报告",
        "description": "CSR查看EDI Failing Report（每日9:00/11:00自动邮件触发）",
        "responsible": "CSR",
        "system": "Auto-Email",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n30"],
        "successor": ["n71"],
        "annotation": "正常订单路径 Option 1\nEDI报告每日自动推送两次\nLikelihood: 50%",
    },
    {
        "id": "n50",
        "label": "SDR对账",
        "description": "CSR将NEO的SDR报告与KA平台数据交叉比对",
        "responsible": "CSR",
        "system": "Client Platform / NEO",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n30"],
        "successor": ["n71"],
        "annotation": "正常订单路径 Option 1\nLikelihood: 100%",
    },
    {
        "id": "n60",
        "label": "查PAAS状态",
        "description": "紧急订单路径：CSR在PAAS中查询订单状态及原因",
        "responsible": "CSR",
        "system": "PAAS / NEO",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n30"],
        "successor": ["n71"],
        "annotation": "紧急订单路径 Option 2\nLikelihood: 50%",
    },
    {
        "id": "n70",
        "label": "SDR对账（紧急）",
        "description": "紧急订单路径：CSR将NEO SDR与KA平台交叉比对",
        "responsible": "CSR",
        "system": "Client Platform / NEO",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n30"],
        "successor": ["n71"],
        "annotation": "紧急订单路径 Option 2\nLikelihood: 100%",
    },
    {
        "id": "n71",
        "label": "SO集成成功？",
        "description": "决策节点：订单是否已成功集成至NEO？",
        "responsible": "-",
        "system": "-",
        "automation": "decision",
        "has_pain": False,
        "predecessor": ["n40", "n50", "n60", "n70"],
        "successor": ["n80", "n90"],
        "annotation": "分叉：是→CCJ校验  否→人工跟进",
    },
    {
        "id": "n80",
        "label": "CCJ校验",
        "description": "订单集成成功后，系统自动通过CCJ进行订单校验",
        "responsible": "系统",
        "system": "NEO",
        "automation": "auto",
        "has_pain": False,
        "predecessor": ["n71"],
        "successor": ["end_edi"],
        "annotation": "全自动校验\nCCJ = 信用/价格/交付 三重验证\nLikelihood: 97%",
    },
    {
        "id": "n90",
        "label": "集成失败跟进",
        "description": "集成失败时CSR人工跟进，通过Email/Teams/F2F/SNOW处理",
        "responsible": "CSR",
        "system": "Email / TEAMS / SNOW",
        "automation": "pain",
        "has_pain": True,
        "predecessor": ["n71"],
        "successor": ["n100", "n120"],
        "annotation": "⚠️ 完全人工处理\nLikelihood: 3%（量虽小，耗时高）\n失败原因：Vendor Code不匹配 / HIP Issue",
    },
    {
        "id": "n100",
        "label": "联系KASC解决",
        "description": "场景1 (Vendor/Sold-to不匹配)：CSR联系KASC协调解决",
        "responsible": "CSR",
        "system": "Email / TEAMS / F2F",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n90"],
        "successor": ["n110"],
        "annotation": "失败场景1：Vendor Code / Sold-to不匹配\n或CMIR未维护",
    },
    {
        "id": "n110",
        "label": "PAAS重新处理",
        "description": "KASC解决后CSR在PAAS中逐条重新处理，并持续监控集成状态",
        "responsible": "CSR",
        "system": "PAAS",
        "automation": "pain",
        "has_pain": True,
        "predecessor": ["n100"],
        "successor": ["n71"],
        "annotation": "⚠️ 逐条手动点击重送（无批量操作）\n需持续监控直至成功",
    },
    {
        "id": "n120",
        "label": "提交SNOW工单",
        "description": "场景2 (HIP Issue)：CSR通过ServiceNow提交工单",
        "responsible": "CSR",
        "system": "SNOW",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n90"],
        "successor": ["n130"],
        "annotation": "失败场景2：HIP（Hierarchy Integration Platform）问题",
    },
    {
        "id": "n130",
        "label": "KAM联系客户重推",
        "description": "HIP修复后，KAM联系客户重新推送订单至KA平台",
        "responsible": "KAM",
        "system": "Client Platform",
        "automation": "manual",
        "has_pain": False,
        "predecessor": ["n120"],
        "successor": ["n71"],
        "annotation": "KAM介入，外部协调\n客户重推后继续监控集成状态",
    },
    {
        "id": "end_edi",
        "label": "流程结束",
        "description": "EDI订单流程结束",
        "responsible": "-",
        "system": "-",
        "automation": "start_end",
        "has_pain": False,
        "predecessor": ["n80"],
        "successor": [],
    },
]


# ── Layout engine ─────────────────────────────────────────────────────────────

def _compute_layout(nodes: list[dict]) -> dict[str, tuple[float, float]]:
    """Assign x,y positions using topological-order columns + swimlane rows."""
    id_map = {n["id"]: n for n in nodes}

    # BFS to assign column (depth)
    from collections import deque
    in_degree = {n["id"]: 0 for n in nodes}
    for n in nodes:
        for s in n["successor"]:
            if s in in_degree:
                in_degree[s] += 1

    queue = deque([n["id"] for n in nodes if in_degree[n["id"]] == 0])
    col = {n["id"]: 0 for n in nodes}
    while queue:
        nid = queue.popleft()
        node = id_map.get(nid)
        if not node:
            continue
        for s in node["successor"]:
            if s in col:
                col[s] = max(col[s], col[nid] + 1)
                in_degree[s] -= 1
                if in_degree[s] == 0:
                    queue.append(s)

    # Assign rows by responsible role
    roles = []
    for n in nodes:
        r = n["responsible"]
        if r not in roles:
            roles.append(r)
    role_row = {r: i for i, r in enumerate(roles)}

    positions = {}
    for n in nodes:
        x = col[n["id"]] * 2.2
        y = -(role_row[n["responsible"]] * 2.0)
        positions[n["id"]] = (x, y)

    return positions


# ── Plotly renderer ───────────────────────────────────────────────────────────

def _build_figure(nodes: list[dict], title: str) -> go.Figure:
    positions = _compute_layout(nodes)
    id_map = {n["id"]: n for n in nodes}

    # Group edges
    edge_traces = []
    for node in nodes:
        for succ_id in node["successor"]:
            if succ_id not in positions:
                continue
            x0, y0 = positions[node["id"]]
            x1, y1 = positions[succ_id]
            succ = id_map.get(succ_id, {})
            color = _EDGE_ACTIVE if succ.get("has_pain") else _EDGE_COLOR

            # Draw curved arrow via midpoint
            mx = (x0 + x1) / 2
            my = (y0 + y1) / 2 + (0.3 if y0 != y1 else 0)

            edge_traces.append(go.Scatter(
                x=[x0, mx, x1, None],
                y=[y0, my, y1, None],
                mode="lines",
                line=dict(color=color, width=1.5, shape="spline"),
                hoverinfo="skip",
                showlegend=False,
            ))

    # Swimlane background bands
    role_ys = {}
    for n in nodes:
        r = n["responsible"]
        x, y = positions[n["id"]]
        role_ys.setdefault(r, []).append(y)

    max_x = max(x for x, y in positions.values()) + 1.5
    min_x = min(x for x, y in positions.values()) - 1.0

    shapes = []
    for role, ys in role_ys.items():
        cy = sum(ys) / len(ys)
        color = _SWIMLANE_COLORS.get(role, _SWIMLANE_COLORS["-"])
        shapes.append(dict(
            type="rect",
            x0=min_x, x1=max_x,
            y0=cy - 0.85, y1=cy + 0.85,
            fillcolor=color,
            line=dict(color=_BORDER, width=0.5),
            layer="below",
        ))

    # Node scatter
    node_x, node_y = [], []
    node_colors, node_borders, node_sizes = [], [], []
    hover_texts, node_labels = [], []

    for n in nodes:
        x, y = positions[n["id"]]
        node_x.append(x)
        node_y.append(y)

        atype = n["automation"]
        style = _NODE_COLORS.get(atype, _NODE_COLORS["manual"])
        if n.get("has_pain"):
            style = _NODE_COLORS["pain"]

        node_colors.append(style["fill"])
        node_borders.append(style["stroke"])
        node_sizes.append(36 if atype == "decision" else 28)
        node_labels.append(n["label"])

        annotation = n.get("annotation", n["description"])
        hover_texts.append(
            f"<b>{n['label']}</b><br>"
            f"<span style='color:#9CA3AF'>角色：</span>{n['responsible']}<br>"
            f"<span style='color:#9CA3AF'>系统：</span>{n['system']}<br>"
            f"<span style='color:#9CA3AF'>类型：</span>{'自动化' if atype == 'auto' else '人工' if atype == 'manual' else '决策' if atype == 'decision' else '痛点'}<br>"
            f"<br>{annotation.replace(chr(10), '<br>')}"
        )

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        marker=dict(
            size=node_sizes,
            color=node_colors,
            line=dict(color=node_borders, width=2),
            symbol=["diamond" if n["automation"] == "decision" else "square" for n in nodes],
        ),
        text=node_labels,
        textposition="middle center",
        textfont=dict(size=9, color="#FFFFFF", family="Inter, sans-serif"),
        hovertext=hover_texts,
        hovertemplate="%{hovertext}<extra></extra>",
        hoverlabel=dict(
            bgcolor="#1E1E2E",
            bordercolor="#7C3AED",
            font=dict(color="#E5E7EB", size=12, family="Inter, sans-serif"),
        ),
        showlegend=False,
    )

    # Role labels on left axis
    annotations = []
    seen_roles = set()
    for n in nodes:
        role = n["responsible"]
        if role in seen_roles:
            continue
        seen_roles.add(role)
        _, y = positions[n["id"]]
        annotations.append(dict(
            x=min_x - 0.2,
            y=y,
            text=f"<b>{role}</b>",
            showarrow=False,
            font=dict(color="#6B7280", size=10, family="Inter, sans-serif"),
            xanchor="right",
        ))

    # Legend annotations (bottom-right)
    legend_items = [
        ("#7C3AED", "自动化"),
        ("#1D3461", "人工"),
        ("#0F3A2A", "决策"),
        ("#4A1A0A", "⚠️ 痛点"),
    ]
    for i, (color, label) in enumerate(legend_items):
        annotations.append(dict(
            x=max_x + 0.3,
            y=-i * 0.45,
            text=f"<span style='color:{color}'>■</span> {label}",
            showarrow=False,
            font=dict(color="#9CA3AF", size=10, family="Inter, sans-serif"),
            xanchor="left",
        ))

    fig = go.Figure(
        data=[*edge_traces, node_trace],
        layout=go.Layout(
            title=dict(
                text=title,
                font=dict(color="#E5E7EB", size=14, family="Inter, sans-serif"),
                x=0.02,
                y=0.97,
            ),
            plot_bgcolor=_BG,
            paper_bgcolor=_PANEL_BG,
            margin=dict(l=100, r=160, t=50, b=30),
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            shapes=shapes,
            annotations=annotations,
            hovermode="closest",
            dragmode="pan",
        ),
    )

    return fig


# ── Public render function ────────────────────────────────────────────────────

def render_vsm_flowchart(
    nodes: Optional[list[dict]] = None,
    title: str = "KA EDI订单创建流程  ·  VSM L4-L5 Process",
    height: int = 520,
):
    """Render a VSM process flowchart in Streamlit.

    Args:
        nodes: list of VSM node dicts. Defaults to the KA EDI process.
        title: chart title.
        height: chart height in pixels.
    """
    if nodes is None:
        nodes = VSM_KA_EDI_NODES

    fig = _build_figure(nodes, title)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": True,
            "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"],
            "displaylogo": False,
            "toImageButtonOptions": {
                "format": "png",
                "filename": "vsm_process_flow",
                "scale": 2,
            },
        },
    )

    # Legend pill row
    st.markdown(
        """
        <div style="display:flex; gap:12px; margin-top:4px; flex-wrap:wrap;">
          <span style="background:#7C3AED22; border:1px solid #7C3AED; color:#A855F7;
                border-radius:20px; padding:2px 10px; font-size:11px;">■ 自动化</span>
          <span style="background:#1D346122; border:1px solid #3B82F6; color:#60A5FA;
                border-radius:20px; padding:2px 10px; font-size:11px;">■ 人工操作</span>
          <span style="background:#0F3A2A22; border:1px solid #10B981; color:#34D399;
                border-radius:20px; padding:2px 10px; font-size:11px;">◆ 决策节点</span>
          <span style="background:#4A1A0A22; border:1px solid #F97316; color:#FB923C;
                border-radius:20px; padding:2px 10px; font-size:11px;">■ 痛点</span>
          <span style="color:#6B7280; font-size:11px; margin-left:8px;">
            💡 悬停节点查看详情 · 滚轮缩放 · 拖拽平移
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
