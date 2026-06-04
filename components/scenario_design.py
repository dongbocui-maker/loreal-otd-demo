"""Scenario design description — explains WHY this scenario was chosen.

Three angles, rendered as three Control-Tower sub-cards:
  1. Business pain (real high-frequency problem)
  2. Ontology platform capability mapping (what the ontology actually does)
  3. Differentiator vs Vector RAG / GraphRAG (the question client IT will ask)

All HTML is emitted as single-line strings — Streamlit's markdown parser
treats any line with 4+ leading spaces as a code block even when
`unsafe_allow_html=True` is set, which would escape our HTML.
"""

import streamlit as st


# ── Sub-card renderers ─────────────────────────────────────────────────────

def _pain_block(block):
    items_html = "".join(
        (
            '<div style="background:rgba(255,107,53,0.06); border-left:3px solid var(--accent-orange); '
            'padding:10px 12px; border-radius:3px;">'
            f'<div style="font-size:22px; font-weight:800; color:var(--accent-orange); '
            f"font-family:'SF Mono', monospace; line-height:1.1;\">{item['metric']}</div>"
            f'<div style="font-size:12px; font-weight:700; color:var(--text-main); margin-top:4px;">{item["label"]}</div>'
            f'<div style="font-size:11px; color:var(--text-muted); margin-top:4px; line-height:1.55;">{item["detail"]}</div>'
            '</div>'
        )
        for item in block["items"]
    )
    col_count = max(len(block["items"]), 1)
    summary_html = (
        f'<div style="font-size:12.5px; color:var(--text-main); line-height:1.7; '
        f'margin-bottom:14px; padding:10px 12px; background:rgba(255,107,53,0.04); '
        f'border-left:2px solid rgba(255,107,53,0.4); border-radius:3px;">'
        f'{block["summary"]}</div>'
    ) if block.get("summary") else ""
    return (
        '<div class="ct-card" style="border-left:4px solid var(--accent-orange);">'
        '<div style="font-size:11px; letter-spacing:1.3px; text-transform:uppercase; '
        f'color:var(--text-muted); font-weight:600; margin-bottom:4px;">{block["subtitle"]}</div>'
        f'<div style="font-size:15px; font-weight:700; color:var(--text-main); margin-bottom:10px;">{block["title"]}</div>'
        f'{summary_html}'
        f'<div style="display:grid; grid-template-columns:repeat({col_count}, 1fr); gap:10px;">'
        f'{items_html}'
        '</div>'
        '</div>'
    )


def _capability_block(block):
    items_html = "".join(
        (
            '<div style="padding:6px 0; border-bottom:1px solid rgba(91,141,239,0.15);">'
            '<div style="font-size:11px; font-weight:700; color:var(--accent-blue); '
            f'letter-spacing:0.4px; margin-bottom:2px;">{item["tag"]}</div>'
            f'<div style="font-size:11.5px; color:var(--text-main); line-height:1.5;">{item["detail"]}</div>'
            '</div>'
        )
        for item in block["items"]
    )
    return (
        '<div class="ct-card" style="border-left:4px solid var(--accent-blue); min-height:100%;">'
        '<div style="font-size:10.5px; letter-spacing:1.2px; text-transform:uppercase; '
        f'color:var(--text-muted); font-weight:600; margin-bottom:4px;">{block["subtitle"]}</div>'
        f'<div style="font-size:14px; font-weight:700; color:var(--text-main); margin-bottom:10px;">{block["title"]}</div>'
        f'<div>{items_html}</div>'
        '</div>'
    )


def _vs_block(block):
    def _row_color(method):
        if "Dynamic Knowledge Base" in method:
            return "var(--accent-green)", "rgba(76,175,80,0.10)"
        if "GraphRAG" in method or "Vector" in method:
            return "var(--accent-yellow)", "rgba(255,179,0,0.06)"
        return "var(--accent-red)", "rgba(224,64,32,0.06)"

    rows = []
    for item in block["items"]:
        accent, bg = _row_color(item["method"])
        rows.append(
            '<tr>'
            f'<td style="background:{bg}; border-left:3px solid {accent}; padding:6px 10px; '
            f'font-size:11px; font-weight:700; color:var(--text-main); width:34%;">{item["method"]}</td>'
            f'<td style="padding:6px 10px; font-size:11px; color:var(--text-muted); line-height:1.5;">{item["weakness"]}</td>'
            f'<td style="padding:6px 10px; font-size:11px; font-weight:600; color:{accent}; '
            f'white-space:nowrap;">{item["verdict"]}</td>'
            '</tr>'
        )
    rows_html = "".join(rows)
    return (
        '<div class="ct-card" style="border-left:4px solid var(--accent-yellow); min-height:100%;">'
        '<div style="font-size:10.5px; letter-spacing:1.2px; text-transform:uppercase; '
        f'color:var(--text-muted); font-weight:600; margin-bottom:4px;">{block["subtitle"]}</div>'
        f'<div style="font-size:14px; font-weight:700; color:var(--text-main); margin-bottom:10px;">{block["title"]}</div>'
        '<table style="width:100%; border-collapse:separate; border-spacing:0 4px;">'
        f'<tbody>{rows_html}</tbody>'
        '</table>'
        '</div>'
    )


# ── Public API ──────────────────────────────────────────────────────────────

def render_scenario_design(design: dict, *, header: str = "SCENARIO DESIGN"):
    """Render the three-angle scenario design explanation."""
    st.markdown(
        (
            '<div style="margin:8px 0 12px 0;">'
            '<div style="font-size:11px; letter-spacing:1.8px; text-transform:uppercase; '
            'color:var(--accent-orange); font-weight:700;">'
            f'─── {header} ───'
            '</div>'
            '<div style="font-size:18px; font-weight:700; color:var(--text-main); margin-top:6px;">'
            'Scenario Design — Why This Demo Demonstrates the Value of a Dynamic Knowledge Base'
            '</div>'
            '</div>'
        ),
        unsafe_allow_html=True,
    )

    st.markdown(_pain_block(design["pain_points"]), unsafe_allow_html=True)
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    col_cap, col_vs = st.columns(2, gap="medium")
    with col_cap:
        st.markdown(_capability_block(design["ontology_capability"]),
                    unsafe_allow_html=True)
    with col_vs:
        st.markdown(_vs_block(design["vs_other"]), unsafe_allow_html=True)
