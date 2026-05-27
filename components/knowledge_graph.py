"""Knowledge graph visualization using plotly — offline, no CDN required.

Hover on any node to see its ontology class, parent class, properties —
this is what generalizes the demo case into a platform story (the audience
understands that every node is an instance of a typed class, not just text).
"""

import math
import streamlit as st
import plotly.graph_objects as go

from data.scenarios import ACT1_GRAPH_ONTOLOGY


# Fixed layout (x, y) for each node — arranged to show reasoning flow L→R
_NODE_POSITIONS = {
    "SO0891":       (0.0,  1.0),
    "WX001":        (1.0,  1.0),
    "CreditLimit":  (1.8,  1.7),
    "PendingCash":  (1.8,  0.3),
    "R_CREDIT_019": (3.0,  0.3),
    "CreditMgr":    (4.2,  0.9),
    "Shipment":     (4.2, -0.3),
}

# Color + size per node-kind (drives both fill color and legend grouping)
_KIND_STYLE = {
    "Instance": {"color": "#5B8DEF", "radius": 0.22},
    "Property": {"color": "#3B4F7A", "radius": 0.18},
    "State":    {"color": "#FF6B35", "radius": 0.22},
    "Rule":     {"color": "#4CAF50", "radius": 0.24},
    "Event":    {"color": "#FFB300", "radius": 0.18},
}

# Display labels override (shorter than data summary)
_DISPLAY_LABELS = {
    "SO0891":       "SO-2026-0891\n¥128万",
    "WX001":        "屈臣氏\nWX001",
    "CreditLimit":  "信用额度\n¥200万",
    "PendingCash":  "PendingCash\nApplication",
    "R_CREDIT_019": "R-CREDIT-019\nEarlyRelease",
    "CreditMgr":    "信用经理\n王经理",
    "Shipment":     "发车 16:00",
}

# (source, target, edge_label, is_on_reasoning_path)
_EDGES = [
    ("SO0891",      "WX001",        "soldTo",          True),
    ("WX001",       "CreditLimit",  "creditLimit",     False),
    ("WX001",       "PendingCash",  "creditState",     True),
    ("PendingCash", "R_CREDIT_019", "命中规则",         True),
    ("R_CREDIT_019","CreditMgr",    "approver",        True),
    ("R_CREDIT_019","Shipment",     "deadline −30min", True),
]


def _offset_endpoints(x0, y0, x1, y1, r_src, r_tgt):
    """Shorten the edge so both endpoints sit on the node perimeter, not center.
    Otherwise the arrowhead is buried inside a large node marker."""
    dx, dy = x1 - x0, y1 - y0
    length = math.sqrt(dx * dx + dy * dy)
    if length < 1e-6:
        return x0, y0, x1, y1
    ux, uy = dx / length, dy / length
    return (
        x0 + ux * r_src,
        y0 + uy * r_src,
        x1 - ux * r_tgt,
        y1 - uy * r_tgt,
    )


def _arrow_annotation(x0, y0, x1, y1, color, label, is_active):
    return dict(
        x=x1, y=y1,
        ax=x0, ay=y0,
        xref="x", yref="y", axref="x", ayref="y",
        showarrow=True,
        arrowhead=3,
        arrowsize=1.4,
        arrowwidth=2.8 if is_active else 1.2,
        arrowcolor=color,
        text=label,
        font=dict(size=10, color="#FFFFFF" if is_active else "#A0AEC8"),
        bgcolor="rgba(10,22,51,0.92)" if is_active else "rgba(22,40,71,0.85)",
        bordercolor=color,
        borderwidth=1,
        borderpad=3,
    )


def _build_hover(nid: str) -> str:
    """Compose a rich HTML tooltip that explains the ontology meaning of the node."""
    meta = ACT1_GRAPH_ONTOLOGY[nid]
    props_html = "<br>".join(
        f"  · <span style='color:#FFB300;'>{k}</span> = <b>{v}</b>"
        for k, v in meta["properties"].items()
    )
    return (
        f"<b style='font-size:13px;'>{meta['label_zh']}</b>"
        f"<br><span style='color:#5B8DEF;'>kind</span>: "
        f"<b style='color:#FFB300;'>{meta['kind']}</b>"
        f"<br><span style='color:#5B8DEF;'>class</span>: "
        f"<b>{meta['class']}</b>"
        f"<br><span style='color:#5B8DEF;'>parent</span>: "
        f"<i>{meta['parent']}</i>"
        f"<br><br><span style='color:#A0AEC8;'>{meta['summary']}</span>"
        f"<br><br><b style='color:#FFFFFF;'>properties</b><br>{props_html}"
    )


def _render_kind_legend():
    """Tiny chips that explain what each color means — required for the
    'every node is a typed ontology instance' narrative."""
    chips = []
    for kind, style in _KIND_STYLE.items():
        chips.append(
            f"<span style='display:inline-flex; align-items:center; gap:6px; "
            f"margin-right:14px; font-size:11px; color:var(--text-muted);'>"
            f"<span style='width:10px; height:10px; border-radius:50%; "
            f"background:{style['color']}; display:inline-block;'></span>"
            f"<b style='color:var(--text-main);'>{kind}</b>"
            f"</span>"
        )
    st.markdown(
        "<div style='margin: 4px 0 10px 0;'>" + "".join(chips) + "</div>",
        unsafe_allow_html=True,
    )


def render_knowledge_graph(highlight_path: bool = True, *, expanded: bool = True):
    container = st.expander(
        "🕸️  KNOWLEDGE GRAPH — REASONING PATH",
        expanded=expanded,
    )
    with container:
        st.markdown(
            "<p style='color:var(--text-muted); font-size:12px; margin: 0 0 8px 0;'>"
            "鼠标 hover 任意节点 → 查看 <b style='color:var(--accent-blue);'>类</b> · "
            "<b style='color:var(--accent-blue);'>父类</b> · "
            "<b style='color:var(--accent-blue);'>属性</b>。"
            "<span style='color:var(--accent-orange);'>━━</span> 橙色边 = 本次推理路径"
            "&nbsp;&nbsp;|&nbsp;&nbsp; "
            "<span style='color:#6B7B99;'>━━</span> 灰色边 = 知识库其他关系"
            "</p>",
            unsafe_allow_html=True,
        )
        _render_kind_legend()

        annotations = []
        for src, tgt, label, is_active in _EDGES:
            x0, y0 = _NODE_POSITIONS[src]
            x1, y1 = _NODE_POSITIONS[tgt]
            r_src = _KIND_STYLE[ACT1_GRAPH_ONTOLOGY[src]["kind"]]["radius"]
            r_tgt = _KIND_STYLE[ACT1_GRAPH_ONTOLOGY[tgt]["kind"]]["radius"]
            x0, y0, x1, y1 = _offset_endpoints(x0, y0, x1, y1, r_src, r_tgt)
            color = "#FF6B35" if (is_active and highlight_path) else "#6B7B99"
            annotations.append(
                _arrow_annotation(x0, y0, x1, y1, color, label,
                                  is_active and highlight_path)
            )

        node_x, node_y, node_text, node_color, node_size, node_hover = [], [], [], [], [], []
        for nid in ACT1_GRAPH_ONTOLOGY:
            x, y = _NODE_POSITIONS[nid]
            kind = ACT1_GRAPH_ONTOLOGY[nid]["kind"]
            style = _KIND_STYLE[kind]
            node_x.append(x)
            node_y.append(y)
            node_text.append(_DISPLAY_LABELS[nid].replace("\n", "<br>"))
            node_color.append(style["color"])
            node_size.append(style["radius"] * 320)
            node_hover.append(_build_hover(nid))

        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode="markers+text",
            marker=dict(
                size=node_size,
                color=node_color,
                line=dict(width=2, color="#0A1633"),
                opacity=0.98,
            ),
            text=node_text,
            textposition="middle center",
            textfont=dict(color="#FFFFFF", size=11, family="Inter, Arial"),
            hovertext=node_hover,
            hoverinfo="text",
        )

        fig = go.Figure(
            data=[node_trace],
            layout=go.Layout(
                height=460,
                margin=dict(l=20, r=20, t=20, b=20),
                paper_bgcolor="#0A1633",
                plot_bgcolor="#0A1633",
                showlegend=False,
                annotations=annotations,
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                           range=[-0.4, 4.8]),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                           range=[-0.9, 2.3]),
                hoverlabel=dict(bgcolor="#162847", bordercolor="#FF6B35",
                                font_size=12, font_color="#FFFFFF",
                                align="left"),
            ),
        )

        st.plotly_chart(fig, use_container_width=True,
                        config={"displayModeBar": False})
