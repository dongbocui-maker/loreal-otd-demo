"""Act 4 — VSM Business Map.

13 VSM sub-processes across 3 O2D phases, card-grid layout with
O2D lifecycle pipeline and Demo scenario mapping table.
Anthropic dark theme — warm neutrals, monospace accents, no pure black.
"""

import streamlit as st

# ── Data ────────────────────────────────────────────────────────────────────

PHASE_CREATION = [
    {
        "id": "F1",
        "title": "KA EDI Order Creation",
        "sub": "Normal order creation — KA via EDI PaaS & Manual",
        "color": "#d4a853",
        "icon": "🏬",
        "who": "KA / CSR / KAM",
        "sys": "NEO · KA Platforms · EDI PaaS",
        "freq": "Daily · High volume",
        "body": (
            "Orders from Key Account customers (e.g. Watson's, Sephora) are pushed into NEO "
            "via EDI PaaS. CSR monitors integration status and manually rescues failed orders. "
            "~3% integration failure rate requires CSR to log into each KA platform individually — "
            "CAPTCHA gates block automation."
        ),
        "pain": "Multi-platform manual monitoring, no batch re-processing, tight KA SLA",
        "demo": ["A"],
    },
    {
        "id": "F2",
        "title": "Distributor DIS Order Creation",
        "sub": "Normal order creation — Distributor via DIS & Manual",
        "color": "#7aa2f7",
        "icon": "🚚",
        "who": "Distributor / CSR",
        "sys": "NEO · DIS App",
        "freq": "Daily · Medium volume",
        "body": (
            "Regional distributors self-serve via the DIS App; most orders flow automatically "
            "into NEO. Exception cases require CSR manual entry. Master data inconsistencies "
            "between DIS and NEO are the leading cause of order blocks."
        ),
        "pain": "Master data mismatches, manual correction overhead",
        "demo": [],
    },
    {
        "id": "F3",
        "title": "Department Store & Boutique Replenishment",
        "sub": "Department store, Boutique stock replenishment — Manual (to be replaced by ART)",
        "color": "#A855F7",
        "icon": "🏪",
        "who": "CSR / Store Operations",
        "sys": "NEO · Manual · (future: ART)",
        "freq": "Periodic · Medium volume",
        "body": (
            "Counter and boutique stores request replenishment manually when stock runs low. "
            "Currently 100% manual entry. ART (Auto-Replenishment Tool) will replace this "
            "with inventory-triggered automatic order creation, eliminating CSR touchpoints."
        ),
        "pain": "Fully manual, no stock-level trigger, store pressure on CSR",
        "demo": [],
    },
    {
        "id": "F4",
        "title": "B2B Partner Mall Order Creation",
        "sub": "B2b via app Partner Mall & Manual & Weda",
        "color": "#73daca",
        "icon": "🤝",
        "who": "CSR / Partner",
        "sys": "NEO · Partner Mall · Weda",
        "freq": "Daily · Medium volume",
        "body": (
            "Wholesale B2B platform orders enter NEO through three parallel channels: "
            "platform auto-capture, manual CSR entry, and Weda approval flow. "
            "Multi-source ingestion creates duplicate order risk and data reconciliation burden."
        ),
        "pain": "Multi-channel merge, duplicate order risk, Weda approval bottleneck",
        "demo": [],
    },
    {
        "id": "F5",
        "title": "Retail Sales — SAP Upload",
        "sub": "Retail sales order creation to SAP",
        "color": "#73daca",
        "icon": "🛒",
        "who": "System (automated)",
        "sys": "SAP · NEO",
        "freq": "End-of-day batch",
        "body": (
            "Retail POS sales data is uploaded to SAP in nightly batches for financial "
            "confirmation and inventory deduction. This is not a forward order flow — "
            "it is a sell-through data uplink for settlement closure."
        ),
        "pain": "Batch latency, reconciliation discrepancies",
        "demo": [],
    },
    {
        "id": "F6",
        "title": "Family Sales & No-Waste Orders",
        "sub": "Family Sales & No-waste order creation",
        "color": "#d4a853",
        "icon": "👨‍👩‍👧",
        "who": "Brand Controllers / CSR",
        "sys": "NEO · Email",
        "freq": "Infrequent · High chaos",
        "body": (
            "Employee purchase (Family Sales) and near-expiry stock clearance orders. "
            "~35 brand controllers manage pricing independently within a 4-hour window "
            "across ~3,000 SKUs — pricing errors, BOM header/component mix-ups, and "
            "cross-brand invoicing are frequent. Highest pain-point density of all 13 processes."
        ),
        "pain": "Multi-brand pricing chaos, BOM errors, cross-brand invoicing",
        "demo": ["D"],
    },
    {
        "id": "F7",
        "title": "Free Order Creation — PLV / Internal",
        "sub": "Free order creation — PLV / Internal Order via Weda",
        "color": "#d4a853",
        "icon": "🎁",
        "who": "CSR / Warehouse",
        "sys": "Weda · NEO",
        "freq": "Daily · Low volume",
        "body": (
            "Gift promotional items (PLV) and internal sample orders — zero-cost, "
            "used for marketing or internal consumption. Approved in Weda, CSR clicks "
            "Approve to release to NEO for SO creation. 1% of orders trigger a CIQ/CSAR "
            "exception requiring virtual delivery coordination with Warehouse."
        ),
        "pain": "Order-by-order Approve (no batch), CIQ/CSAR email coordination with no audit trail",
        "demo": ["C"],
    },
    {
        "id": "F8",
        "title": "Month-End Closing Order Processing",
        "sub": "Month-end closing order processing",
        "color": "#c96442",
        "icon": "📅",
        "who": "CSR / Finance",
        "sys": "NEO · SAP",
        "freq": "Month-end · Extreme pressure",
        "body": (
            "Hard cut-off deadlines at month/quarter end require CSR to push all orders "
            "before the SAP posting period closes. Orders missing the cut-off roll into "
            "the next period, impacting revenue recognition. Peak backlog and human error "
            "risk are highest here."
        ),
        "pain": "Tight cut-off SLA, manual queue clearing, mis-posting risk",
        "demo": ["A"],
    },
    {
        "id": "F9",
        "title": "Service & Financial Orders + Logistics Disputes",
        "sub": "Service & Financial order creation + Logistics disputes management",
        "color": "#5a5248",
        "icon": "🧾",
        "who": "CSR / Finance / Carrier",
        "sys": "NEO · SAP · Email",
        "freq": "Ad-hoc · Scattered",
        "body": (
            "Non-product orders: service fees, freight charges, logistics damage compensation, "
            "and financial adjustment orders. Includes customer Refusal scenarios, carrier "
            "damage claims, and debit/credit memo processing. CNY 20 service order threshold "
            "determines whether a formal compensation flow is initiated."
        ),
        "pain": "Cross-department coordination, complex rule matrix, high cost-to-process on small amounts",
        "demo": ["B"],
    },
]

PHASE_VALIDATION = [
    {
        "id": "F10",
        "title": "Credit Block — Validation & Release",
        "sub": "Credit reason — Validate & Execute credit blocks",
        "color": "#c96442",
        "icon": "💳",
        "who": "CSR / KAM / Finance Credit Team",
        "sys": "NEO · SAP Credit Interface",
        "freq": "Daily · Medium volume",
        "body": (
            "NEO auto-blocks orders when a customer exceeds their credit limit. "
            "The Credit Team applies a 'Special Attention' tag to manually override system "
            "decisions. Semi-annual credit limit reviews mean NEO data lags behind actual "
            "credit status. Same-day multi-order aggregation can re-trigger a block after release."
        ),
        "pain": "Stale credit data in NEO, re-block on multi-order aggregation, no automated override notification",
        "demo": ["C"],
    },
    {
        "id": "F11",
        "title": "Delivery Block — Validation & Release",
        "sub": "Non-credit reason — Validate & Execute delivery blocks",
        "color": "#d4a853",
        "icon": "🚧",
        "who": "CSR / KAM / Portfolio / AMS",
        "sys": "NEO · SAP",
        "freq": "Daily · High volume",
        "body": (
            "Orders blocked for non-credit reasons: pricing errors, CCJ Pricing Block "
            "(contract price mismatch), missing customer master data, address anomalies. "
            "Each block type routes differently — KAM, Portfolio, Credit, or AMS — "
            "with no unified triage rules. Resolution SLA and approver vary by type."
        ),
        "pain": "Multiple block types, implicit routing rules, no structured triage workflow",
        "demo": ["A"],
    },
]

PHASE_FOLLOWUP = [
    {
        "id": "F12",
        "title": "Shipment Follow-up — Normal Scenarios",
        "sub": "Shipment tracking, Proof of Delivery, Internal and Customer Communication — Normal",
        "color": "#73daca",
        "icon": "📦",
        "who": "CSR / Carrier",
        "sys": "NEO · Carrier Systems · Email / Teams",
        "freq": "Daily · High volume",
        "body": (
            "Post-dispatch: CSR tracks shipment status, confirms customer receipt, "
            "obtains POD (Proof of Delivery), and handles inbound queries. "
            "Normal path has partial system support, but cross-system status lookups "
            "and manual email follow-ups remain significant."
        ),
        "pain": "Cross-system status queries, manual POD chasing, slow customer response SLA",
        "demo": [],
    },
    {
        "id": "F13",
        "title": "Shipment Follow-up — Special Scenarios",
        "sub": "Shipment tracking, Proof of Delivery, Internal and Customer Communication — Special",
        "color": "#c96442",
        "icon": "⚠️",
        "who": "CSR / KAM / Carrier / Warehouse",
        "sys": "NEO · SAP · Email · ServiceNow",
        "freq": "Low frequency · High time cost",
        "body": (
            "Exception handling: customer Refusal, logistics damage, unattended delivery "
            "(sub-scenarios S1 / S2 / S3-CPD), and lost goods. Liability attribution "
            "and compensation rules differ by product sub-class: FG / FG_100PctDiscount / "
            "BOM / PLV. CNY 20 service order threshold gates formal compensation initiation."
        ),
        "pain": "Complex liability attribution, multi-dimensional compensation rules, no unified coordination record",
        "demo": ["B"],
    },
]

DEMO_SCENARIOS = [
    {
        "key": "A",
        "label": "Scenario A",
        "title": "KA Pricing x CCJ Block Routing",
        "color": "#d4a853",
        "vsm": "F1 · F8 · F11",
        "desc": (
            "EDI integration failure → master data check → CCJ Pricing Block "
            "→ gap-type triage (rounding vs. wrong unit price) "
            "→ route to KAM / Portfolio / Credit / AMS → ship-line time constraint"
        ),
    },
    {
        "key": "B",
        "label": "Scenario B",
        "title": "Fulfilment Exception x Liability Attribution",
        "color": "#c96442",
        "vsm": "F9 · F13",
        "desc": (
            "Refusal → unattended delivery sub-scenarios S1/S2/S3-CPD "
            "→ Refusal Order → damage compensation rule by product sub-class "
            "(FG / FG_100PctDiscount / BOM / PLV) → CNY 20 service order threshold"
        ),
    },
    {
        "key": "C",
        "label": "Scenario C",
        "title": "Credit Interface Lag x Multi-Order Re-block",
        "color": "#A855F7",
        "vsm": "F7 · F10",
        "desc": (
            "NEO credit limit != ground truth (semi-annual review lag) "
            "→ Credit Team Special Attention tag override "
            "→ same-day multi-order aggregation re-triggers block "
            "→ Group Sold-To allocation · 9-entity joint constraint"
        ),
    },
    {
        "key": "D",
        "label": "Scenario D",
        "title": "Family Sales — 35-Brand Controller Chaos",
        "color": "#d4a853",
        "vsm": "F6",
        "desc": (
            "4-hour window · ~3,000 SKUs · ~10 pricing errors "
            "· multiple brand controllers · BOM header/component mix-up "
            "· cross-brand invoicing"
        ),
    },
]

# ── Helpers ──────────────────────────────────────────────────────────────────

def _badge(text: str, color: str) -> str:
    return (
        f'<span style="font-family:\'JetBrains Mono\',monospace;font-size:9px;font-weight:600;'
        f"letter-spacing:.12em;padding:2px 8px;border-radius:4px;"
        f"border:1px solid {color}66;color:{color};background:{color}18;"
        f'">{text}</span>'
    )


def _demo_badge(key: str) -> str:
    colors = {"A": "#d4a853", "B": "#c96442", "C": "#A855F7", "D": "#d4a853"}
    return _badge(f"Demo {key}", colors.get(key, "#5a5248"))


# ── Render ────────────────────────────────────────────────────────────────────

def render():
    # Header
    st.markdown(
        """
        <div style="margin-bottom:20px;">
          <div style="font-size:11px;color:#9a8e82;letter-spacing:2px;
                      text-transform:uppercase;margin-bottom:6px;
                      font-family:'JetBrains Mono',monospace;">
            PROCESS INTELLIGENCE &middot; VSM BUSINESS MAP
          </div>
          <div style="font-size:22px;font-weight:700;color:#1a1611;
                      margin-bottom:6px;letter-spacing:-0.3px;">
            O2D Process Landscape
          </div>
          <div style="color:#5a5248;font-size:13px;max-width:720px;line-height:1.6;">
            13 VSM documents covering the full Order-to-Deliver lifecycle.
            Grouped into three phases — Order Creation, Order Validation, and Shipment Follow-up.
            Each card corresponds to one VSM sub-process and its automation upgrade scenario.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # O2D Lifecycle pipeline
    st.markdown(
        """
        <div style="background:#ffffff;border:1px solid #e2d9ce;border-radius:12px;
                    padding:18px 24px;margin-bottom:24px;">
          <div style="font-size:10px;color:#9a8e82;letter-spacing:2px;
                      text-transform:uppercase;margin-bottom:14px;
                      font-family:'JetBrains Mono',monospace;">
            O2D LIFECYCLE
          </div>
          <div style="display:flex;align-items:center;gap:0;flex-wrap:wrap;">
            <div style="background:#f8f5f0;border:1px solid #d4a85344;border-radius:8px;
                        padding:10px 18px;text-align:center;min-width:150px;">
              <div style="font-size:10px;color:#d4a853;letter-spacing:.15em;margin-bottom:4px;
                          font-family:'JetBrains Mono',monospace;">PHASE 1</div>
              <div style="font-size:13px;font-weight:600;color:#1a1611;">Order Creation</div>
              <div style="font-size:10px;color:#5a5248;margin-top:3px;">9 sub-processes</div>
            </div>
            <div style="flex:1;height:2px;background:linear-gradient(90deg,#d4a853,#c96442);
                        min-width:30px;margin:0 6px;"></div>
            <div style="background:#f8f5f0;border:1px solid #c9644244;border-radius:8px;
                        padding:10px 18px;text-align:center;min-width:150px;">
              <div style="font-size:10px;color:#c96442;letter-spacing:.15em;margin-bottom:4px;
                          font-family:'JetBrains Mono',monospace;">PHASE 2</div>
              <div style="font-size:13px;font-weight:600;color:#1a1611;">Order Validation</div>
              <div style="font-size:10px;color:#5a5248;margin-top:3px;">2 block types</div>
            </div>
            <div style="flex:1;height:2px;background:linear-gradient(90deg,#c96442,#73daca);
                        min-width:30px;margin:0 6px;"></div>
            <div style="background:#f8f5f0;border:1px solid #73daca44;border-radius:8px;
                        padding:10px 18px;text-align:center;min-width:150px;">
              <div style="font-size:10px;color:#73daca;letter-spacing:.15em;margin-bottom:4px;
                          font-family:'JetBrains Mono',monospace;">PHASE 3</div>
              <div style="font-size:13px;font-weight:600;color:#1a1611;">Shipment Follow-up</div>
              <div style="font-size:10px;color:#5a5248;margin-top:3px;">Normal + Special scenarios</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Phase 1
    _phase_header("Phase 1 — Order Creation", "#d4a853",
                  "9 sub-processes covering all order channels and customer types")
    _card_grid(PHASE_CREATION)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # Phase 2
    _phase_header("Phase 2 — Order Validation", "#c96442",
                  "2 block types — Credit Block and Delivery Block handling")
    _card_grid(PHASE_VALIDATION)

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # Phase 3
    _phase_header("Phase 3 — Shipment Follow-up", "#73daca",
                  "2 scenario tracks — standard POD confirmation and exception handling")
    _card_grid(PHASE_FOLLOWUP)

    # Demo mapping
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="font-size:10px;color:#9a8e82;letter-spacing:2px;
                    text-transform:uppercase;margin-bottom:10px;
                    font-family:'JetBrains Mono',monospace;">
          DEMO SCENARIO MAPPING
        </div>
        """,
        unsafe_allow_html=True,
    )

    cols = st.columns(4)
    for col, s in zip(cols, DEMO_SCENARIOS):
        with col:
            st.markdown(
                f"""
                <div style="background:#ffffff;border:1px solid {s['color']}33;
                            border-radius:10px;padding:14px 16px;height:100%;
                            border-top:2px solid {s['color']};">
                  <div style="font-size:9px;font-family:'JetBrains Mono',monospace;
                              letter-spacing:.15em;color:{s['color']};
                              text-transform:uppercase;margin-bottom:5px;">{s['label']}</div>
                  <div style="font-size:13px;font-weight:600;color:#1a1611;
                              margin-bottom:8px;letter-spacing:-0.1px;">{s['title']}</div>
                  <div style="font-size:9px;font-family:'JetBrains Mono',monospace;
                              color:#9a8e82;margin-bottom:8px;">VSM: {s['vsm']}</div>
                  <div style="font-size:11px;color:#5a5248;line-height:1.65;">
                    {s['desc']}
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)


def _phase_header(title: str, color: str, subtitle: str):
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px;">
          <div style="width:3px;height:36px;background:{color};border-radius:2px;
                      flex-shrink:0;"></div>
          <div>
            <div style="font-size:14px;font-weight:600;color:#1a1611;
                        letter-spacing:-0.1px;">{title}</div>
            <div style="font-size:11px;color:#9a8e82;">{subtitle}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _card_grid(items: list):
    cols_per_row = 3
    for row_start in range(0, len(items), cols_per_row):
        row_items = items[row_start: row_start + cols_per_row]
        cols = st.columns(cols_per_row)
        for col, item in zip(cols, row_items):
            with col:
                demo_html = (
                    '<div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:4px;">'
                    + " ".join(_demo_badge(d) for d in item["demo"])
                    + "</div>"
                    if item["demo"] else ""
                )
                pain_html = (
                    f'<div style="margin-top:8px;font-size:10px;color:#c96442;'
                    f'background:rgba(201,100,66,0.08);border-radius:6px;'
                    f'padding:5px 8px;line-height:1.55;border:1px solid rgba(201,100,66,0.2);">'
                    f'<span style="opacity:.7;font-family:\'JetBrains Mono\',monospace;">&#9888; PAIN</span>'
                    f'&nbsp;&nbsp;{item["pain"]}</div>'
                    if item["pain"] else ""
                )
                st.markdown(
                    f"""
                    <div style="background:#ffffff;border:1px solid {item['color']}22;
                                border-radius:10px;padding:14px 16px;margin-bottom:12px;
                                border-top:2px solid {item['color']};min-height:220px;">
                      <div style="display:flex;align-items:flex-start;gap:8px;margin-bottom:8px;">
                        <span style="font-size:18px;line-height:1.2;">{item['icon']}</span>
                        <div>
                          <div style="font-size:9px;font-family:'JetBrains Mono',monospace;
                                      color:{item['color']};letter-spacing:.12em;
                                      text-transform:uppercase;">{item['id']}</div>
                          <div style="font-size:13px;font-weight:600;color:#1a1611;
                                      line-height:1.3;letter-spacing:-0.1px;">{item['title']}</div>
                        </div>
                      </div>
                      <div style="font-size:9px;color:#9a8e82;font-family:'JetBrains Mono',monospace;
                                  margin-bottom:8px;line-height:1.6;">
                        &#128100; {item['who']}<br>
                        &#128187; {item['sys']}<br>
                        &#128202; {item['freq']}
                      </div>
                      <div style="font-size:11px;color:#5a5248;line-height:1.65;
                                  border-top:1px solid #e2d9ce;padding-top:8px;">
                        {item['body']}
                      </div>
                      {pain_html}
                      {demo_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
