"""Knowledge graph visualization using plotly — offline, no CDN required.

Hover on any node to see its ontology class, parent class, properties —
this is what generalizes the demo case into a platform story (the audience
understands that every node is an instance of a typed class, not just text).

Style: mirrors the Ontology View in act5_kb_builder — light warm-white canvas,
sage/lilac/olive bucket palette, DM Mono labels, dark tooltip.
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

# ── Colour system — mirrors Ontology View bucket palette ──────────────────────
# fill / stroke match the leg-dot style in act5_kb_builder _render_ontology_view
_KIND_STYLE = {
    "Instance": {"fill": "#D8E2D2", "stroke": "#4E6B45",  "radius": 0.22},  # sage   — PEOPLE
    "Rule":     {"fill": "#DCD5E3", "stroke": "#8E7CA8",  "radius": 0.24},  # lilac  — ACTIONS
    "State":    {"fill": "#E6DBC4", "stroke": "#8A7B4F",  "radius": 0.22},  # olive  — THINGS
    "Property": {"fill": "#E8DFD0", "stroke": "#8a7055",  "radius": 0.18},  # sand
    "Event":    {"fill": "#D9E0D8", "stroke": "#5a7055",  "radius": 0.18},  # sage-grey
}

# Active reasoning-path edge colour (matches Ontology View PEOPLE edge #7C9B6E)
_EDGE_ACTIVE   = "#7C9B6E"
_EDGE_INACTIVE = "#d0c8bc"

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
    """Shorten the edge so arrowhead lands on node perimeter, not center."""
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
        arrowwidth=2.2 if is_active else 1.0,
        arrowcolor=color,
        text=label,
        font=dict(size=10,
                  color="#1a1611" if is_active else "#9a8e82",
                  family="'DM Mono', monospace"),
        bgcolor="rgba(250,247,243,0.95)" if is_active else "rgba(250,247,243,0.80)",
        bordercolor=color,
        borderwidth=1,
        borderpad=3,
    )


def _build_hover(nid: str) -> str:
    """Rich HTML tooltip — dark bg #1a1611, warm-white text, matches Ontology View tooltip."""
    meta = ACT1_GRAPH_ONTOLOGY[nid]
    props_html = "<br>".join(
        f"  · <span style='color:#8A7B4F;'>{k}</span> = <b>{v}</b>"
        for k, v in meta["properties"].items()
    )
    return (
        f"<b style='font-size:13px;color:#ffffff;'>{meta['label_zh']}</b>"
        f"<br><span style='color:#9a8e82;'>kind</span>: "
        f"<b style='color:#D8E2D2;'>{meta['kind']}</b>"
        f"<br><span style='color:#9a8e82;'>class</span>: "
        f"<b style='color:#E6DBC4;'>{meta['class']}</b>"
        f"<br><span style='color:#9a8e82;'>parent</span>: "
        f"<i style='color:#9a8e82;'>{meta['parent']}</i>"
        f"<br><br><span style='color:#7a7068;'>{meta['summary']}</span>"
        f"<br><br><b style='color:#ffffff;'>properties</b><br>{props_html}"
    )


def _render_kind_legend():
    """Legend bar — same leg-dot style as Ontology View (fill + border circle, monospace label)."""
    chips = []
    for kind, style in _KIND_STYLE.items():
        chips.append(
            f"<span style='display:inline-flex; align-items:center; gap:6px; "
            f"margin-right:16px; font-size:11px; font-family:\"DM Mono\",monospace; "
            f"font-weight:600; letter-spacing:0.06em; color:#5a5248;'>"
            f"<span style='width:13px; height:13px; border-radius:50%; "
            f"background:{style['fill']}; border:1.5px solid {style['stroke']}; "
            f"display:inline-block;'></span>"
            f"{kind}"
            f"</span>"
        )
    st.markdown(
        "<div style='padding:9px 0 10px 0; display:flex; align-items:center; "
        "flex-wrap:wrap; gap:4px; border-bottom:1px solid #e2d9ce; margin-bottom:12px;'>"
        + "".join(chips) +
        "<span style='margin-left:auto; font-size:11px; color:#9a8e82; "
        "font-style:italic; font-family:\"DM Mono\",monospace;'>"
        "hover → 查看 <b style='color:#7C9B6E; font-style:normal;'>推理路径</b>"
        "&nbsp;·&nbsp; 灰边 = 背景关系"
        "</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def render_knowledge_graph(highlight_path: bool = True, *, expanded: bool = True):
    container = st.expander(
        "🕸️  KNOWLEDGE GRAPH — REASONING PATH",
        expanded=expanded,
    )
    with container:
        _render_kind_legend()

        annotations = []
        for src, tgt, label, is_active in _EDGES:
            x0, y0 = _NODE_POSITIONS[src]
            x1, y1 = _NODE_POSITIONS[tgt]
            r_src = _KIND_STYLE[ACT1_GRAPH_ONTOLOGY[src]["kind"]]["radius"]
            r_tgt = _KIND_STYLE[ACT1_GRAPH_ONTOLOGY[tgt]["kind"]]["radius"]
            x0, y0, x1, y1 = _offset_endpoints(x0, y0, x1, y1, r_src, r_tgt)
            color = _EDGE_ACTIVE if (is_active and highlight_path) else _EDGE_INACTIVE
            annotations.append(
                _arrow_annotation(x0, y0, x1, y1, color, label,
                                  is_active and highlight_path)
            )

        node_x, node_y, node_text, node_fill, node_stroke, node_size, node_hover = \
            [], [], [], [], [], [], []
        for nid in ACT1_GRAPH_ONTOLOGY:
            x, y = _NODE_POSITIONS[nid]
            kind = ACT1_GRAPH_ONTOLOGY[nid]["kind"]
            style = _KIND_STYLE[kind]
            node_x.append(x)
            node_y.append(y)
            node_text.append(_DISPLAY_LABELS[nid].replace("\n", "<br>"))
            node_fill.append(style["fill"])
            node_stroke.append(style["stroke"])
            node_size.append(style["radius"] * 320)
            node_hover.append(_build_hover(nid))

        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode="markers+text",
            marker=dict(
                size=node_size,
                color=node_fill,
                line=dict(width=2, color=node_stroke),
                opacity=0.96,
            ),
            text=node_text,
            textposition="middle center",
            textfont=dict(color="#1a1611", size=11,
                          family="'DM Mono', 'JetBrains Mono', monospace"),
            hovertext=node_hover,
            hoverinfo="text",
        )

        fig = go.Figure(
            data=[node_trace],
            layout=go.Layout(
                height=460,
                margin=dict(l=20, r=20, t=20, b=20),
                paper_bgcolor="#faf7f3",
                plot_bgcolor="#ffffff",
                showlegend=False,
                annotations=annotations,
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                           range=[-0.4, 4.8]),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False,
                           range=[-0.9, 2.3]),
                hoverlabel=dict(
                    bgcolor="#1a1611",
                    bordercolor="#7C9B6E",
                    font_size=12,
                    font_color="#ffffff",
                    font_family="DM Mono, monospace",
                    align="left",
                ),
            ),
        )

        st.plotly_chart(fig, use_container_width=True,
                        config={"displayModeBar": False})
