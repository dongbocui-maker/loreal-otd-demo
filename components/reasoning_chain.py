"""Compact reasoning chain + collapsible rule definitions — dark theme.

All HTML is emitted as single-line strings; multi-line indented HTML
inside `"".join(...)` triggers Streamlit's markdown code-block parsing
even with `unsafe_allow_html=True`.
"""

import streamlit as st

from data.scenarios import ACT1_REASONING_CHAIN, RULE_DEFINITIONS


def _step_row(idx: int, node: dict, is_last: bool) -> str:
    connector = "└" if is_last else "├"
    border_color = "transparent" if is_last else "rgba(91,141,239,0.14)"
    return (
        f'<div style="display:grid; grid-template-columns:32px 130px 1fr; gap:12px; '
        f'align-items:center; padding:8px 0; border-bottom:1px solid {border_color};">'
        f'<div style="font-family:\'SF Mono\', monospace; font-size:12px; '
        f'color:var(--accent-orange); font-weight:700;">{connector} {idx:02d}</div>'
        f'<div style="font-size:11px; font-weight:700; color:var(--accent-blue); '
        f'letter-spacing:0.6px; text-transform:uppercase;">{node["step"]}</div>'
        f'<div>'
        f'<div style="font-family:\'SF Mono\', monospace; font-size:11px; '
        f'color:var(--accent-yellow); background:rgba(255,179,0,0.06); '
        f'border:1px solid rgba(255,179,0,0.20); padding:3px 8px; border-radius:3px; '
        f'display:inline-block; max-width:100%; word-break:break-word; margin-bottom:4px;">'
        f'{node["path"]}</div>'
        f'<div style="font-size:11.5px; color:var(--text-muted); line-height:1.55;">'
        f'{node["detail"]}</div>'
        f'</div>'
        f'</div>'
    )


def render_reasoning_chain():
    with st.expander("🔗  KNOWLEDGE BASE REASONING PATH", expanded=False):
        st.markdown(
            "<p style='color:var(--text-muted); font-size:12px; margin-bottom:6px;'>"
            "每一步可追溯到具体 <b style='color:var(--accent-yellow);'>规则编号</b> "
            "→ 三年后审计可重放。"
            "</p>",
            unsafe_allow_html=True,
        )

        rows = "".join(
            _step_row(i + 1, node, is_last=(i == len(ACT1_REASONING_CHAIN) - 1))
            for i, node in enumerate(ACT1_REASONING_CHAIN)
        )
        st.markdown(
            (
                '<div class="ct-card" style="border-left:3px solid var(--accent-blue); '
                f'padding:10px 16px; margin-bottom:14px;">{rows}</div>'
            ),
            unsafe_allow_html=True,
        )

        # Rule definitions chip row
        st.markdown(
            "<div style='font-size:11px; font-weight:700; color:var(--text-muted);"
            "letter-spacing:1.5px; text-transform:uppercase; margin: 10px 0 8px 0;'>"
            "Rule Definitions · 点击展开</div>",
            unsafe_allow_html=True,
        )
        cols = st.columns(len(RULE_DEFINITIONS))
        for col, (rule_id, rule) in zip(cols, RULE_DEFINITIONS.items()):
            with col:
                with st.expander(f"📋  {rule_id}", expanded=False):
                    st.markdown(
                        f"<b style='color:var(--text-main); font-size:13px;'>{rule['name']}</b>",
                        unsafe_allow_html=True,
                    )
                    st.code(
                        f"IF  {rule['condition']}\nTHEN {rule['action']}",
                        language="text",
                    )
                    if "deadline" in rule:
                        st.markdown(
                            f"<span style='color:var(--accent-orange); font-size:12px;'>"
                            f"⏰ <b>截止</b>: {rule['deadline']}</span>",
                            unsafe_allow_html=True,
                        )
                    st.markdown(
                        f"<span style='font-size:10.5px; color:var(--text-dim);'>"
                        f"📁 来源: {rule['source']}</span>",
                        unsafe_allow_html=True,
                    )
