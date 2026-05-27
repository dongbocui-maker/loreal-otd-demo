"""Act 1 — AI Decision Comparison: Without KB vs With KB.

Layout order (top → bottom):
  1. Scene card (live exception)
  2. Demo controls (start / reset)
  3. Two-column parallel comparison (4 steps each, animated in lockstep)
  4. Knowledge Graph with rich node hover (ontology class + properties)
  5. Scenario Design rationale (pain · capability · vs GraphRAG)
  6. Compact reasoning chain + rule definition chips
"""

import os
import streamlit as st

from data.scenarios import SCENARIOS, ACT1_SCENARIO_DESIGN
from components.comparison_panel import (
    render_parallel_animated,
    render_without_kb_panel_static,
    render_with_kb_panel_static,
    render_without_kb_placeholder,
    render_with_kb_placeholder,
)
from components.knowledge_graph import render_knowledge_graph
from components.scenario_design import render_scenario_design
from components.reasoning_chain import render_reasoning_chain


def render():
    # If an animation was interrupted by an external rerun (page refresh, tab
    # switch), the running flag would stay True and freeze the start button.
    # Clear it on every fresh render — the in-flight loop already exited.
    if st.session_state.get("act1_running") and not st.session_state.get("act1_done"):
        st.session_state["act1_running"] = False

    # ── Scenario design (opening narrative — read this BEFORE the demo) ───
    render_scenario_design(ACT1_SCENARIO_DESIGN, header="SCENARIO DESIGN · ACT 1")
    st.markdown("---")

    # ── Scenario badge (single scenario for now) ──────────────────────────
    scenario_keys = list(SCENARIOS.keys())
    if len(scenario_keys) > 1:
        scenario_key = st.selectbox(
            "选择演示场景",
            options=scenario_keys,
            format_func=lambda k: SCENARIOS[k]["label"],
            key="act1_scenario_select",
            label_visibility="collapsed",
        )
    else:
        scenario_key = scenario_keys[0]
    scenario = SCENARIOS[scenario_key]

    # ── Scene card ────────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="ct-card" style="border-left: 4px solid var(--accent-orange); margin-bottom: 16px;">
          <div style="display:flex; justify-content:space-between; align-items:flex-start;">
            <div style="flex:1;">
              <div style="display:flex; align-items:center; gap:10px; margin-bottom:10px;">
                <span style="font-size:11px; letter-spacing:1.5px; text-transform:uppercase; color:var(--text-muted); font-weight:600;">
                  Live Exception · OTD
                </span>
                <span class="ct-badge ct-badge-risk">URGENT</span>
                <span class="ct-badge ct-badge-bottleneck">SAP BLOCKED</span>
              </div>
              <div style="font-size:20px; font-weight:700; color:var(--text-main); margin-bottom:8px;">
                {scenario['label']}
              </div>
              <div style="font-size:13px; color:var(--text-muted); display:flex; gap:24px; flex-wrap:wrap;">
                <div>SO <b style="color:var(--text-main);">{scenario['order_id']}</b></div>
                <div>Customer <b style="color:var(--text-main);">{scenario['customer']}</b></div>
                <div>Amount <b style="color:var(--text-main);">{scenario['amount']}</b></div>
                <div>Ship Time <b style="color:var(--accent-orange);">{scenario['ship_time']}</b></div>
              </div>
              <div style="margin-top:10px; font-size:12px; color:var(--text-dim);">
                09:24 — 客户微信发来银行转账截图，距发车 <b style="color:var(--accent-orange);">6h 20m</b>
              </div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Screenshot preview button
    col_desc, col_btn = st.columns([3, 1])
    with col_btn:
        if st.button("📷 查看转账截图", key="act1_screenshot_btn", use_container_width=True):
            st.session_state["show_screenshot"] = not st.session_state.get("show_screenshot", False)

    if st.session_state.get("show_screenshot", False):
        screenshot_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "data", "mock_screenshot.png"
        )
        if os.path.exists(screenshot_path):
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                st.image(screenshot_path, caption="客户微信截图 — 招商银行转账回单 09:24", width=300)
        else:
            st.warning("截图文件未找到，请先运行 data/generate_assets.py")

    st.markdown("---")

    # ── Demo control ──────────────────────────────────────────────────────
    col_start, col_reset = st.columns([2, 1])
    with col_start:
        start_clicked = st.button(
            "▶  开始演示",
            key="act1_start_btn",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.get("act1_running", False),
        )
    with col_reset:
        if st.button("↺  重置", key="act1_reset_btn", use_container_width=True):
            for key in ["act1_done", "act1_running", "show_screenshot"]:
                st.session_state.pop(key, None)
            st.rerun()

    st.markdown("---")

    # ── Parallel comparison panels (both sides walk 4 steps in lockstep) ──
    col_left, col_right = st.columns(2, gap="large")

    with col_left:
        left_placeholder = st.empty()
    with col_right:
        right_placeholder = st.empty()

    if st.session_state.get("act1_done", False):
        with left_placeholder.container():
            render_without_kb_panel_static()
        with right_placeholder.container():
            render_with_kb_panel_static()

    elif start_clicked and not st.session_state.get("act1_running", False):
        st.session_state["act1_running"] = True
        try:
            render_parallel_animated(left_placeholder, right_placeholder)
            st.session_state["act1_done"] = True
        finally:
            # Always clear running flag so the start button doesn't lock up
            # if the user navigates away or the script reruns mid-animation.
            st.session_state["act1_running"] = False
        st.rerun()

    else:
        with left_placeholder.container():
            render_without_kb_placeholder()
        with right_placeholder.container():
            render_with_kb_placeholder()

    # ── Knowledge graph + reasoning chain (always visible below demo) ────
    # Orange path highlighting only kicks in after the demo to avoid spoiling.
    st.markdown("---")
    render_knowledge_graph(
        highlight_path=st.session_state.get("act1_done", False),
        expanded=True,
    )

    st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
    render_reasoning_chain()
