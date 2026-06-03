"""Act 3 — VSM Process Flowchart.

Interactive horizontal swimlane diagram parsed directly from VSM L4-L5 data.
Anthropic-style dark theme with hover annotations per node.
"""

import streamlit as st
from components.vsm_free_order_chart import render_free_order_flowchart


def render():
    # ── Header ───────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div style="margin-bottom:20px;">
          <div style="font-size:11px; color:#9a8e82; letter-spacing:2px; text-transform:uppercase;
                      margin-bottom:6px; font-family:'JetBrains Mono',monospace;">
            PROCESS INTELLIGENCE &middot; VSM &#8594; FLOWCHART
          </div>
          <div style="font-size:22px; font-weight:700; color:#1a1611; margin-bottom:6px;
                      letter-spacing:-0.3px;">
            VSM L4-L5 Process Visualisation
          </div>
          <div style="color:#5a5248; font-size:13px; max-width:700px; line-height:1.6;">
            Parsed directly from the VSM Template
            <code style="background:#f8f5f0; padding:1px 6px; border-radius:4px;
            color:#A855F7;">Predecessor &#8594; ID &#8594; Successor</code>
            columns into an interactive swimlane diagram.
            Node colours distinguish Automated / Manual&nbsp;(Judgment) / Decision / Pain&nbsp;Point.
            Hover any node for full business annotations.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Process selector ─────────────────────────────────────────────────────
    PROCESS_OPTIONS = {
        "Free Order Creation — PLV / Internal via Weda (File 3)": "free_order",
    }
    col_sel, col_info = st.columns([2, 3])
    with col_sel:
        process_label = st.selectbox(
            "Select process",
            options=list(PROCESS_OPTIONS.keys()),
            help="Parsed directly from VSM Template files",
        )
    process = PROCESS_OPTIONS[process_label]

    meta = {
        "free_order": (
            "VSM Template - Free Order Creation PLV / Internal via Weda",
            "6 process nodes &middot; 1 exception path &middot; 2 pain points &middot; System / CSR swimlanes",
            "#C9A84C",
        ),
    }[process]

    with col_info:
        st.markdown(
            f"""
            <div style="background:#ffffff; border:1px solid {meta[2]}33; border-radius:8px;
                        padding:10px 14px; margin-top:4px;">
              <div style="font-size:10px; color:{meta[2]}; margin-bottom:4px;
                          font-family:'JetBrains Mono',monospace; letter-spacing:.12em;">
                SOURCE &middot; {meta[0]}
              </div>
              <div style="font-size:12px; color:#5a5248;">{meta[1]}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ── Main chart ───────────────────────────────────────────────────────────
    render_free_order_flowchart()

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    # ── Pain points summary ───────────────────────────────────────────────────
    st.markdown(
        """
        <div style="font-size:11px; color:#9a8e82; letter-spacing:2px;
                    text-transform:uppercase; margin-bottom:10px;">
          PAIN POINTS IDENTIFIED FROM VSM
        </div>
        """,
        unsafe_allow_html=True,
    )

    pain_cols = st.columns(3)
    pains = [
        {
            "node": "ID 20 · CSR Approve",
            "title": "No Batch Approval",
            "body": "CSR must click Approve order-by-order in Weda. No bulk action available — high manual effort during peak periods with risk of missed orders.",
            "impact": "High frequency · Daily repetition",
        },
        {
            "node": "ID 40 · Virtual Delivery (CIQ/CSAR)",
            "title": "Unstructured Coordination",
            "body": "CIQ/CSAR exception requires CSR to coordinate virtual delivery with Warehouse via email only. No audit trail, no structured handoff, no status tracking.",
            "impact": "Low frequency · High time cost",
        },
        {
            "node": "ID 50 · Qty Cross-check",
            "title": "Manual Reconciliation",
            "body": "CSR manually cross-checks order quantity vs. stock quantity across NEO and WMS. Discrepancies require further rounds of manual verification.",
            "impact": "Medium frequency · Error-prone",
        },
    ]

    for col, pain in zip(pain_cols, pains):
        with col:
            st.markdown(
                f"""
                <div style="background:#fff8f5; border:1px solid #e8c0a8;
                            border-radius:10px; padding:14px 16px; height:100%;
                            border-top:2px solid #c96442;">
                  <div style="font-size:10px; color:#c96442; letter-spacing:1px;
                              font-family:'DM Mono',monospace;
                              margin-bottom:6px;">&#9888; {pain['node']}</div>
                  <div style="font-size:13px; font-weight:600; color:#1a1611;
                              margin-bottom:8px;">{pain['title']}</div>
                  <div style="font-size:12px; color:#5a5248; line-height:1.6;
                              margin-bottom:10px;">{pain['body']}</div>
                  <div style="font-size:10px; background:#f5ede8; color:#c96442;
                              border:1px solid #e8c0a8; font-family:'DM Mono',monospace;
                              border-radius:4px; padding:2px 8px; display:inline-block;">
                    {pain['impact']}
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    # ── Ontology bridge note ─────────────────────────────────────────────────
    st.markdown(
        """
        <div style="background:#eef4fb; border:1px solid #a8c8e840; border-radius:10px;
                    padding:14px 18px; font-size:12px; color:#5a5248; line-height:1.7;">
          <span style="color:#7aa2f7; font-weight:600;">&#128161; Ontology Agent value:</span>
          &nbsp;Every node above maps to an ontology class
          (<code style="color:#A855F7">ProcessStep</code>), every edge maps to a relation
          (<code style="color:#A855F7">hasPredecessor</code> /
          <code style="color:#A855F7">hasSuccessor</code>), and every pain point maps to a
          constraint rule (<code style="color:#A855F7">SHACL Shape</code>).
          This enables an AI Agent to trace accountability chains and trigger audits via
          SPARQL queries &mdash; not semantic guesswork.
        </div>
        """,
        unsafe_allow_html=True,
    )
