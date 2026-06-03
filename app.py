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
        <div class="ct-brand">
          <div class="ct-subtitle">Accenture &times; L&rsquo;Or&eacute;al China</div>
          <div class="ct-title">O2D Control Tower</div>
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
        <div class="ct-user-avatar">JC</div>
        <span style="font-size:13px;color:#6b6b68;">Jason Cui</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Page banner ─────────────────────────────────────────────────────
st.markdown(
    """
    <div class="ct-page-banner">
      <div class="ct-banner-title">Knowledge Graph &times; Agentic AI &mdash; OTD Demo</div>
      <div class="ct-banner-crumb">
        L&rsquo;OR&Eacute;AL CONTROL TOWER &nbsp;&middot;&nbsp;
        <b>Self-Evolving Ontology</b> &nbsp;&middot;&nbsp;
        Trustworthy &middot; Traceable &middot; Auditable AI Decisions
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── KPI strip ────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="kpi-grid">
      <div class="kpi-card warn">
        <div class="kpi-label">Pending Exceptions</div>
        <div class="kpi-value">128</div>
        <div class="kpi-sub">&#9650; 12 vs yesterday &middot; OTD scope</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Avg Resolution Time</div>
        <div class="kpi-value">42m</div>
        <div class="kpi-sub kpi-trend-up">&#9660; 18% with AI assist</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Ontology Rules Active</div>
        <div class="kpi-value">347</div>
        <div class="kpi-sub">v2.3.1 &middot; 2 pending review</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Decision Traceability</div>
        <div class="kpi-value">100<span style="font-size:18px;">%</span></div>
        <div class="kpi-sub kpi-trend-up">Every action &#8594; rule ID</div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Tabs ────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🤖  AI Decision Comparison",
    "🔍  KB Health Check",
    "📊  VSM Flow Diagram",
    "📚  VSM Business Map",
    "🏗️  KB Builder",
])

with tab1:
    import tabs.act1_decision as act1
    act1.render()

with tab2:
    import tabs.act2_healthcheck as act2
    act2.render()

with tab3:
    import tabs.act3_vsm_flow as act3
    act3.render()

with tab4:
    import tabs.act4_vsm_overview as act4
    act4.render()

with tab5:
    import tabs.act5_kb_builder as act5
    act5.render()
