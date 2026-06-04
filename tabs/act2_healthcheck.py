"""Act 2 — Knowledge Base Health Check: Import contract → detect conflicts → confirm.
Control Tower dark theme."""

import time
import streamlit as st

from data.scenarios import (
    ACT2_UPLOAD_FILENAME,
    ACT2_PROGRESS_MESSAGES,
    ACT2_CONFLICTS,
    ACT2_PASSES,
    ACT2_VERSION_BEFORE,
    ACT2_VERSION_AFTER,
    ACT2_SCENARIO_DESIGN,
)
from components.scenario_design import render_scenario_design


def render():
    # ── Scenario design (opening narrative — read this BEFORE the demo) ───
    render_scenario_design(ACT2_SCENARIO_DESIGN, header="SCENARIO DESIGN · ACT 2 — KB HEALTH CHECK")
    st.markdown("---")

    # ── Section header ───────────────────────────────────────────────────
    st.markdown(
        """
        <div class="ct-card" style="border-left: 4px solid var(--accent-blue); margin-bottom: 16px;">
          <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
            <span style="font-size:11px; letter-spacing:1.5px; text-transform:uppercase;
                         color:var(--text-muted); font-weight:600;">
              Knowledge Base · Self-Audit
            </span>
            <span class="ct-badge ct-badge-info">v2.3.1 ACTIVE</span>
          </div>
          <div style="font-size:18px; font-weight:700; color:var(--text-main); margin-bottom:6px;">
            Import New Data Points — Knowledge Base Health Check
          </div>
          <div style="font-size:12px; color:var(--text-muted); line-height:1.6;">
            When a process change introduces new data points, the Dynamic KB detects conflicts automatically,
            routes each one to a human reviewer, and only upgrades the KB version after every decision is approved.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── File uploader ─────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        "Drag and drop or click to upload a contract PDF",
        type=["pdf"],
        help="For the demo, please upload data/mock_contract.pdf",
    )

    col_upload, col_mock = st.columns([3, 1])
    with col_mock:
        use_mock = st.button("📄  Use Mock Contract", key="act2_mock_btn", use_container_width=True)

    if use_mock:
        st.session_state["act2_use_mock"] = True
        st.session_state["act2_filename"] = ACT2_UPLOAD_FILENAME
    elif uploaded is not None and not st.session_state.get("act2_use_mock"):
        st.session_state["act2_filename"] = uploaded.name
    elif st.session_state.get("act2_use_mock"):
        st.session_state["act2_filename"] = ACT2_UPLOAD_FILENAME

    filename = st.session_state.get("act2_filename")

    if filename:
        st.markdown(
            f"""
            <div style="
                background: rgba(91,141,239,0.10);
                border: 1px solid var(--accent-blue);
                border-left: 4px solid var(--accent-blue);
                border-radius:6px;
                padding:12px 16px;
                margin:12px 0;
                display:flex;
                align-items:center;
                gap:14px;
            ">
              <span style="font-size:22px;">📄</span>
              <div style="flex:1;">
                <div style="font-weight:700; font-size:13px; color:var(--text-main);">{filename}</div>
                <div style="color:var(--text-muted); font-size:11px; letter-spacing:0.8px;
                            text-transform:uppercase; margin-top:2px;">
                  Document Staged · Awaiting Health Check
                </div>
              </div>
              <span class="ct-badge ct-badge-info">QUEUED</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    col_check, col_reset = st.columns([2, 1])
    with col_check:
        check_clicked = st.button(
            "🔍  Run Health Check",
            key="act2_check_btn",
            type="primary",
            use_container_width=True,
            disabled=(not filename) or st.session_state.get("act2_running", False),
        )
    with col_reset:
        if st.button("↺  Reset", key="act2_reset_btn", use_container_width=True):
            for key in ["act2_done", "act2_running", "act2_use_mock", "act2_filename",
                        "act2_confirmed", "act2_resolution"]:
                st.session_state.pop(key, None)
            st.rerun()

    # ── Progress animation ────────────────────────────────────────────────
    if check_clicked and not st.session_state.get("act2_done", False):
        st.session_state["act2_running"] = True
        st.markdown("---")
        progress_bar = st.progress(0)
        status_text = st.empty()

        try:
            for pct, msg in ACT2_PROGRESS_MESSAGES:
                progress_bar.progress(pct)
                status_text.markdown(
                    f"<p style='color:var(--accent-blue); font-size:13px; "
                    f"font-weight:600; letter-spacing:0.5px;'>{msg}</p>",
                    unsafe_allow_html=True,
                )
                time.sleep(0.55)
            time.sleep(0.4)
            progress_bar.empty()
            status_text.empty()
            st.session_state["act2_done"] = True
        finally:
            st.session_state["act2_running"] = False
        st.rerun()

    # ── Results ───────────────────────────────────────────────────────────
    if st.session_state.get("act2_done", False):
        st.markdown("---")
        st.markdown(
            "<div style='font-size:13px; font-weight:700; letter-spacing:1.5px; "
            "text-transform:uppercase; color:var(--text-main); margin:18px 0 12px 0;'>"
            "🔍  HEALTH CHECK RESULTS</div>",
            unsafe_allow_html=True,
        )

        resolutions = st.session_state.get("act2_resolution", {})
        all_confirmed = len(resolutions) == len(ACT2_CONFLICTS)
        pending = sum(1 for c in ACT2_CONFLICTS if c["id"] not in resolutions)

        # KPI summary row (Control Tower style)
        st.markdown(
            f"""
            <div class="kpi-grid" style="grid-template-columns: repeat(3, 1fr); margin-bottom:18px;">
              <div class="kpi-card" style="--accent: var(--accent-orange);">
                <div class="kpi-label">Pending Review</div>
                <div class="kpi-value" style="color:var(--accent-orange);">{pending}</div>
                <div class="kpi-sub">Conflict &amp; alias items</div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Passed</div>
                <div class="kpi-value" style="color:var(--accent-green);">{len(ACT2_PASSES)}</div>
                <div class="kpi-sub">No conflicts detected</div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Total Clauses</div>
                <div class="kpi-value">{pending + len(ACT2_PASSES) + len(resolutions)}</div>
                <div class="kpi-sub">Scanned from contract</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Conflict cards
        for conflict in ACT2_CONFLICTS:
            resolved = conflict["id"] in resolutions
            is_rule = conflict["type"] == "rule_conflict"

            if resolved:
                accent = "var(--accent-green)"
                badge_class = "ct-badge-ok"
                badge_text = "RESOLVED"
                icon = "✅"
            elif is_rule:
                accent = "var(--accent-orange)"
                badge_class = "ct-badge-bottleneck"
                badge_text = "RULE CONFLICT"
                icon = "⚠️"
            else:
                accent = "var(--accent-blue)"
                badge_class = "ct-badge-info"
                badge_text = "ALIAS QUESTION"
                icon = "❓"

            st.markdown(
                (
                    f'<div class="ct-card" style="border-left:4px solid {accent}; margin-bottom:12px;">'
                    f'<div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">'
                    f'<span style="font-size:18px;">{icon}</span>'
                    f'<span style="font-size:14px; font-weight:700; color:var(--text-main);">{conflict["title"]}</span>'
                    f'<span class="ct-badge {badge_class}">{badge_text}</span>'
                    f'</div>'
                    f'<div style="display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-bottom:10px;">'
                    f'<div style="background:rgba(255,107,53,0.08); border-left:2px solid var(--accent-orange); '
                    f'padding:8px 12px; border-radius:3px;">'
                    f'<div style="font-size:10px; color:var(--text-muted); letter-spacing:1px; '
                    f'text-transform:uppercase; margin-bottom:4px;">INCOMING</div>'
                    f'<div style="font-size:13px; color:var(--text-main);">{conflict["new_value"]}</div>'
                    f'</div>'
                    f'<div style="background:rgba(91,141,239,0.08); border-left:2px solid var(--accent-blue); '
                    f'padding:8px 12px; border-radius:3px;">'
                    f'<div style="font-size:10px; color:var(--text-muted); letter-spacing:1px; '
                    f'text-transform:uppercase; margin-bottom:4px;">CURRENT KB</div>'
                    f'<div style="font-size:13px; color:var(--text-main);">{conflict["existing_rule"]}</div>'
                    f'</div>'
                    f'</div>'
                    f'<div style="font-size:12px; color:var(--text-muted);">📌 &nbsp;{conflict["impact"]}</div>'
                    f'</div>'
                ),
                unsafe_allow_html=True,
            )

            if resolved:
                choice = resolutions[conflict["id"]]
                st.markdown(
                    f"<div style='background:rgba(76,175,80,0.10); "
                    f"border:1px solid var(--accent-green); border-radius:4px; "
                    f"padding:8px 14px; font-size:12px; color:var(--accent-green); "
                    f"margin-bottom:18px; font-weight:600;'>"
                    f"✅ Resolution: {choice}</div>",
                    unsafe_allow_html=True,
                )
            else:
                btn_cols = st.columns(len(conflict["actions"]))
                for i, (bcol, action) in enumerate(zip(btn_cols, conflict["actions"])):
                    with bcol:
                        btn_type = "primary" if i == 0 else "secondary"
                        if st.button(action, key=f"action_{conflict['id']}_{i}",
                                     use_container_width=True, type=btn_type):
                            if "act2_resolution" not in st.session_state:
                                st.session_state["act2_resolution"] = {}
                            st.session_state["act2_resolution"][conflict["id"]] = action
                            st.rerun()

        # Pass items
        with st.expander(f"✅  PASSED CLAUSES — {len(ACT2_PASSES)} items", expanded=False):
            for p in ACT2_PASSES:
                st.markdown(
                    f"<p style='font-size:13px; margin:6px 0; color:var(--text-main);'>{p}</p>",
                    unsafe_allow_html=True,
                )

        # All confirmed → version update
        if all_confirmed and not st.session_state.get("act2_confirmed", False):
            st.markdown("---")
            if st.button("✅  Confirm All — Upgrade Knowledge Base Version",
                         key="act2_confirm_all_btn",
                         type="primary", use_container_width=True):
                st.session_state["act2_confirmed"] = True
                st.rerun()

        if st.session_state.get("act2_confirmed", False):
            st.markdown("---")
            _render_version_update()


def _render_version_update():
    col1, col2, col3 = st.columns([2, 1, 2])
    with col1:
        st.markdown(
            f"""
            <div class="ct-card" style="text-align:center; opacity:0.6;">
              <div style="font-size:10px; letter-spacing:1.5px; text-transform:uppercase;
                          color:var(--text-muted); margin-bottom:8px;">PREVIOUS VERSION</div>
              <div style="font-size:30px; font-weight:800; color:var(--text-muted);
                          font-family:'SF Mono', monospace;">
                {ACT2_VERSION_BEFORE}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
            <div style="
                text-align:center;
                padding:32px 0;
                font-size:28px;
                color:var(--accent-orange);
            ">→</div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""
            <div class="ct-card" style="
                text-align:center;
                border: 2px solid var(--accent-green);
                background: linear-gradient(180deg, rgba(76,175,80,0.15) 0%, rgba(76,175,80,0.05) 100%);
            ">
              <div style="font-size:10px; letter-spacing:1.5px; text-transform:uppercase;
                          color:var(--accent-green); margin-bottom:8px; font-weight:700;">
                ✅ CURRENT VERSION
              </div>
              <div style="font-size:30px; font-weight:800; color:var(--accent-green);
                          font-family:'SF Mono', monospace;">
                {ACT2_VERSION_AFTER}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        f"""
        <div class="ct-card" style="
            background: linear-gradient(135deg, rgba(76,175,80,0.18) 0%, rgba(76,175,80,0.05) 100%);
            border: 1px solid var(--accent-green);
            border-left: 4px solid var(--accent-green);
            margin-top: 16px;
        ">
          <div style="font-size:13px; font-weight:700; color:var(--accent-green);
                      letter-spacing:1px; text-transform:uppercase; margin-bottom:8px;">
            🎉 Knowledge Base Updated — Human Review Complete
          </div>
          <div style="font-size:13px; color:var(--text-main); line-height:1.7;">
            All conflicts resolved by a human reviewer. Dynamic KB promoted to <b>{ACT2_VERSION_AFTER}</b>.<br>
            <b>Watson's China</b> is now registered as an alias for <b>Watsons WX001</b>,
            and the <b>Net 45 exception</b> is on record with its approval audit trail.
            Every future order that hits this scenario will be handled consistently — no manual lookup required.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="ct-card" style="margin-top:14px;">
          <div style="font-size:11px; font-weight:700; color:var(--text-muted);
                      letter-spacing:1.5px; text-transform:uppercase; margin-bottom:10px;">
            CHANGELOG
          </div>
          <div style="font-size:12px; color:var(--text-main); line-height:1.8;">
            · Entity alias registered: <code style="background:rgba(255,179,0,0.15); padding:2px 6px;
              border-radius:3px; color:var(--accent-yellow);">Watson's China</code>
              → <code style="background:rgba(76,175,80,0.15); padding:2px 6px; border-radius:3px;
              color:var(--accent-green);">Watsons WX001</code><br>
            · Contract exception filed: <b style="color:var(--accent-orange);">Net 45</b> (applies within this agreement only; does not override global rule R-CONTRACT-007)<br>
            · Orders flagged for re-evaluation: SO-2026-0892, SO-2026-0894, SO-2026-0901
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
