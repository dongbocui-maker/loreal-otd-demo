"""Two-column comparison panel: Without KB (left) vs With KB (right).

Both sides walk through the SAME 4 reasoning steps in parallel, so the
audience sees side-by-side at every step what changes when ontology is on.
Control Tower dark theme.

All HTML is emitted as single-line strings — Streamlit's markdown parser
treats any line with 4+ leading spaces as a code block even with
`unsafe_allow_html=True`, which would escape our HTML to text.
"""

import re
import time
import streamlit as st

from data.scenarios import ACT1_WITHOUT_KB_STEPS, ACT1_WITH_KB_STEPS

assert len(ACT1_WITHOUT_KB_STEPS) == len(ACT1_WITH_KB_STEPS), (
    "Parallel animation requires equal-length step lists"
)


# ── shared helpers ──────────────────────────────────────────────────────────

def _md_to_html(md_text: str) -> str:
    html = md_text
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html)
    html = re.sub(
        r"`(.+?)`",
        r"<code style='background:rgba(255,179,0,0.10); color:var(--accent-yellow); "
        r"padding:1px 5px; border-radius:3px; font-size:11px;'>\1</code>",
        html,
    )
    # Word-boundary italics so `R_CREDIT_019` doesn't get partially italicized.
    html = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"<i style='color:var(--text-dim);'>\1</i>", html)
    html = html.replace("\n", "<br>")
    return html


def _panel_open(title_html: str, accent_color: str, subtitle: str) -> str:
    return (
        f'<div class="ct-card" style="border-left:4px solid {accent_color}; min-height:580px;">'
        f'<div style="display:flex; align-items:center; gap:10px; margin-bottom:4px;">{title_html}</div>'
        f'<div style="font-size:11px; letter-spacing:1.2px; text-transform:uppercase; '
        f'color:var(--text-muted); margin-bottom:14px;">{subtitle}</div>'
    )


# ── WITHOUT-KB step rendering (red theme) ──────────────────────────────────

def _without_step_html(step: dict, is_latest: bool) -> str:
    bg = "rgba(224,64,32,0.16)" if is_latest else "rgba(224,64,32,0.06)"
    border = "var(--accent-red)" if is_latest else "rgba(224,64,32,0.35)"
    content_lines = "".join(
        f'<div style="margin:3px 0; font-size:12.5px; color:var(--text-main); '
        f'line-height:1.6;">{_md_to_html(line)}</div>'
        for line in step["content"] if line
    )
    return (
        f'<div style="background:{bg}; border-left:3px solid {border}; '
        f'border-radius:4px; padding:9px 13px; margin-bottom:9px;">'
        f'<div style="font-size:11.5px; font-weight:700; color:var(--accent-red); '
        f'letter-spacing:0.8px; margin-bottom:5px;">'
        f'{step["icon"]} &nbsp; {step["title"]}</div>'
        f'{content_lines}'
        f'<div style="font-family:\'SF Mono\',\'Monaco\',monospace; font-size:10px; '
        f'color:#FF9F87; background:rgba(224,64,32,0.10); '
        f'border:1px dashed rgba(224,64,32,0.45); padding:4px 8px; border-radius:3px; '
        f'margin-top:6px; text-transform:uppercase; letter-spacing:0.6px;">'
        f'⚠ GAP — {step["gap"]}</div>'
        f'</div>'
    )


# ── WITH-KB step rendering (green theme) ───────────────────────────────────

def _with_step_html(step: dict, is_latest: bool) -> str:
    bg = "rgba(76,175,80,0.18)" if is_latest else "rgba(76,175,80,0.08)"
    border = "var(--accent-green)" if is_latest else "rgba(76,175,80,0.4)"
    content_lines = "".join(
        f'<div style="margin:3px 0; font-size:12.5px; color:var(--text-main); '
        f'line-height:1.6;">{_md_to_html(line)}</div>'
        for line in step["content"] if line
    )
    return (
        f'<div style="background:{bg}; border-left:3px solid {border}; '
        f'border-radius:4px; padding:9px 13px; margin-bottom:9px;">'
        f'<div style="font-size:11.5px; font-weight:700; color:var(--accent-green); '
        f'letter-spacing:0.8px; margin-bottom:5px;">'
        f'{step["icon"]} &nbsp; {step["title"]}</div>'
        f'{content_lines}'
        f'<div style="font-family:\'SF Mono\',\'Monaco\',monospace; font-size:10px; '
        f'color:var(--accent-yellow); background:rgba(255,179,0,0.08); '
        f'border:1px solid rgba(255,179,0,0.25); padding:4px 8px; border-radius:3px; '
        f'margin-top:6px;">🔗 {step["kb_path"]}</div>'
        f'</div>'
    )


# ── panel headers (reused for animated + static) ───────────────────────────

_WITHOUT_TITLE = (
    '<span style="font-size:15px; font-weight:700; color:var(--accent-red);">'
    '❌  AI WITHOUT KNOWLEDGE BASE</span>'
)
_WITH_TITLE = (
    '<span style="font-size:15px; font-weight:700; color:var(--accent-green);">'
    '✅  AI WITH KNOWLEDGE BASE</span>'
)


def _without_panel(steps_html: str, badge_text: str) -> str:
    return (
        _panel_open(
            _WITHOUT_TITLE + f'<span class="ct-badge ct-badge-risk">{badge_text}</span>',
            "var(--accent-red)",
            "Pure LLM · No Business Rules · No Entity Graph",
        )
        + steps_html
        + "</div>"
    )


def _with_panel(steps_html: str, badge_text: str) -> str:
    return (
        _panel_open(
            _WITH_TITLE + f'<span class="ct-badge ct-badge-ok">{badge_text}</span>',
            "var(--accent-green)",
            "Ontology Agent · Rule-Path Inference · Auditable",
        )
        + steps_html
        + "</div>"
    )


# ── animated parallel rendering (both sides advance together) ──────────────

def render_parallel_animated(left_placeholder, right_placeholder):
    """Walk both sides through 4 steps in lockstep, so audience sees the
    contrast at each reasoning step.

    Timing uses the WITH-KB step delays as the master cadence — without-KB
    'thinking' duration is the same for fairness."""
    rendered_left, rendered_right = [], []
    pairs = list(zip(ACT1_WITHOUT_KB_STEPS, ACT1_WITH_KB_STEPS))

    for left_step, right_step in pairs:
        time.sleep(right_step["delay"])
        rendered_left.append(left_step)
        rendered_right.append(right_step)

        left_html = "".join(
            _without_step_html(s, is_latest=(s is left_step)) for s in rendered_left
        )
        right_html = "".join(
            _with_step_html(s, is_latest=(s is right_step)) for s in rendered_right
        )
        with left_placeholder.container():
            st.markdown(_without_panel(left_html, "UNRELIABLE"), unsafe_allow_html=True)
        with right_placeholder.container():
            st.markdown(_with_panel(right_html, "REASONING"), unsafe_allow_html=True)


# ── static rendering (after demo completes / on rerun) ─────────────────────

def render_without_kb_panel_static():
    steps_html = "".join(_without_step_html(s, is_latest=False) for s in ACT1_WITHOUT_KB_STEPS)
    st.markdown(_without_panel(steps_html, "UNRELIABLE"), unsafe_allow_html=True)


def render_with_kb_panel_static():
    steps_html = "".join(_with_step_html(s, is_latest=False) for s in ACT1_WITH_KB_STEPS)
    st.markdown(_with_panel(steps_html, "COMPLETED"), unsafe_allow_html=True)


# ── pre-demo placeholders (before user clicks 开始演示) ────────────────────

_WITHOUT_PLACEHOLDER_BODY = (
    '<div style="border:1.5px dashed rgba(224,64,32,0.45); border-radius:6px; '
    'padding:40px 16px; text-align:center; color:var(--text-muted); font-size:12px;">'
    '点击「开始演示」后，左右两侧将'
    '<b style="color:var(--accent-red);">同步走完</b>'
    ' 4 步推理 — 同一问题、同一节奏，差异一目了然。'
    '</div>'
)

_WITH_PLACEHOLDER_BODY = (
    '<div style="border:1.5px dashed rgba(76,175,80,0.45); border-radius:6px; '
    'padding:40px 16px; text-align:center; color:var(--text-muted); font-size:12px;">'
    '<div style="font-size:32px; margin-bottom:10px;">🤖</div>'
    '<div style="font-size:12px; font-weight:700; color:var(--accent-green); '
    'letter-spacing:1.2px; text-transform:uppercase;">'
    'Ontology Agent · STANDBY'
    '</div>'
    '</div>'
)


def render_without_kb_placeholder():
    st.markdown(
        _panel_open(
            _WITHOUT_TITLE + '<span class="ct-badge ct-badge-risk">STANDBY</span>',
            "var(--accent-red)",
            "Pure LLM · No Business Rules · No Entity Graph",
        ) + _WITHOUT_PLACEHOLDER_BODY + "</div>",
        unsafe_allow_html=True,
    )


def render_with_kb_placeholder():
    st.markdown(
        _panel_open(
            _WITH_TITLE + '<span class="ct-badge ct-badge-ok">STANDBY</span>',
            "var(--accent-green)",
            "Ontology Agent · Rule-Path Inference · Auditable",
        ) + _WITH_PLACEHOLDER_BODY + "</div>",
        unsafe_allow_html=True,
    )
