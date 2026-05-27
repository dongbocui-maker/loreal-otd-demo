"""L'Oréal OTD Demo — Streamlit main entry point. Control Tower theme."""

import streamlit as st
import os

st.set_page_config(
    page_title="L'Oréal Control Tower — OTD",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Load CSS ────────────────────────────────────────────────────────
css_path = os.path.join(os.path.dirname(__file__), "assets", "style.css")
if os.path.exists(css_path):
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Top header bar ──────────────────────────────────────────────────
st.markdown(
    """
    <div class="ct-header">
      <div class="ct-header-left">
        <div>
          <div class="ct-subtitle">Accenture × L'Oréal China</div>
          <div class="ct-title">Control Tower</div>
        </div>
        <div class="ct-nav">
          <div class="ct-nav-item active">OTD</div>
          <div class="ct-nav-item">ITC</div>
          <div class="ct-nav-item">Agents</div>
          <div class="ct-nav-item">Dashboard</div>
          <div class="ct-nav-item">Data Management</div>
          <div class="ct-nav-item">Agentic Insight</div>
        </div>
      </div>
      <div class="ct-user">
        <span style="font-size:16px;">🔔</span>
        <div class="ct-user-avatar">JC</div>
        <span>Jason Cui</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Page banner ─────────────────────────────────────────────────────
st.markdown(
    """
    <div class="ct-page-banner">
      <div class="ct-banner-title">动态知识库 × Agentic AI — OTD Demo</div>
      <div class="ct-banner-crumb">
        L'OREAL CONTROL TOWER &nbsp;·&nbsp;
        <b>Self-Evolving Knowledge Base</b> for trustworthy, traceable, auditable AI decisions
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── KPI strip (Control Tower vibe) ──────────────────────────────────
st.markdown(
    """
    <div class="kpi-grid">
      <div class="kpi-card warn">
        <div class="kpi-label">Pending Exceptions</div>
        <div class="kpi-value">128</div>
        <div class="kpi-sub">▲ 12 vs yesterday · OTD scope</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg Resolution Time</div>
        <div class="kpi-value">42m</div>
        <div class="kpi-sub kpi-trend-up">▼ 18% with AI assist</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">KB Rules Active</div>
        <div class="kpi-value">347</div>
        <div class="kpi-sub">v2.3.1 · 2 pending review</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Decision Traceability</div>
        <div class="kpi-value">100<span style="font-size:18px;">%</span></div>
        <div class="kpi-sub kpi-trend-up">Every action → rule ID</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Tabs ────────────────────────────────────────────────────────────
tab1, tab2 = st.tabs(["🤖  AI 决策对比", "🔍  知识库自检"])

with tab1:
    import tabs.act1_decision as act1
    act1.render()

with tab2:
    import tabs.act2_healthcheck as act2
    act2.render()
