"""
Reusable interface pieces shared by every page: headers, summary cards,
progress bars, insight lists, the chart theme and one-off messages.

Custom elements are plain HTML styled by assets/style.css. Any text that
comes from the user (such as descriptions) is escaped before rendering.
"""

from html import escape
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from config import COLORS, INCOME
from services.finance import format_money

CSS_PATH = Path(__file__).resolve().parent.parent / "assets" / "style.css"
CHART_CONFIG = {"displayModeBar": False, "responsive": True}


def _render(html):
    """
    Render an HTML snippet. Lines are stripped first because Markdown treats
    indented lines as code blocks, which would show the raw HTML.
    """
    compact = "".join(line.strip() for line in html.splitlines())
    st.markdown(compact, unsafe_allow_html=True)


def load_css():
    if CSS_PATH.exists():
        st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>",
                    unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Headings
# ---------------------------------------------------------------------------

def page_header(title, subtitle=None, eyebrow=None):
    eyebrow_html = f'<div class="sm-eyebrow">{escape(eyebrow)}</div>' if eyebrow else ""
    subtitle_html = f'<p class="sm-subtitle">{escape(subtitle)}</p>' if subtitle else ""
    _render(f"""
        <header class="sm-page-header">
            {eyebrow_html}
            <h1 class="sm-title">{escape(title)}</h1>
            {subtitle_html}
        </header>
    """)


def section_title(title, caption=None):
    caption_html = f'<p class="sm-section-caption">{escape(caption)}</p>' if caption else ""
    _render(f'<div class="sm-section"><h3 class="sm-section-title">{escape(title)}</h3>'
            f'{caption_html}</div>')


# ---------------------------------------------------------------------------
# Summary cards
# ---------------------------------------------------------------------------

def change_note(change, comparison_label, higher_is_good=True):
    """
    A small "+12.0% vs November" note for a stat card, coloured by whether
    the change is good news. Returns (text, tone).
    """
    if change is None:
        return f"No data for {comparison_label}", "neutral"
    arrow = "▲" if change > 0 else ("▼" if change < 0 else "")
    good = (change > 0) == higher_is_good
    tone = "neutral" if change == 0 else ("positive" if good else "negative")
    return f"{arrow} {abs(change):.1%} vs {comparison_label}", tone


def stat_card(label, value, note=None, note_tone="neutral", highlight=False):
    """HTML for one summary card."""
    classes = "sm-card sm-card--highlight" if highlight else "sm-card"
    note_html = (f'<div class="sm-card-note sm-tone-{note_tone}">{escape(note)}</div>'
                 if note else "")
    return (f'<div class="{classes}"><div class="sm-card-label">{escape(label)}</div>'
            f'<div class="sm-card-value">{escape(value)}</div>{note_html}</div>')


def stat_row(cards, per_row=None):
    """Lay out stat_card() snippets in equal-width columns (optionally wrapping)."""
    per_row = per_row or len(cards)
    for start in range(0, len(cards), per_row):
        row = cards[start:start + per_row]
        for column, card in zip(st.columns(per_row, gap="small"), row):
            with column:
                _render(card)


# ---------------------------------------------------------------------------
# Budget progress, insights, recent activity
# ---------------------------------------------------------------------------

def progress_bar(utilisation, level, warning_at=0.8):
    """A horizontal budget bar with a tick marking the warning threshold."""
    width = min(max(utilisation or 0, 0), 1) * 100
    _render(f"""
        <div class="sm-progress" role="progressbar" aria-valuenow="{width:.0f}"
             aria-valuemin="0" aria-valuemax="100">
            <div class="sm-progress-fill sm-level-{level}" style="width:{width:.2f}%"></div>
            <div class="sm-progress-marker" style="left:{warning_at * 100:.0f}%"></div>
        </div>
        <div class="sm-progress-scale"><span>0%</span>
            <span style="left:{warning_at * 100:.0f}%">{warning_at:.0%}</span><span>100%</span></div>
    """)


def insight_list(insights):
    items = "".join(
        f'<li class="sm-insight sm-tone-border-{insight.tone}">'
        f'<div class="sm-insight-title">{escape(insight.title)}</div>'
        f'<div class="sm-insight-text">{escape(insight.message)}</div></li>'
        for insight in insights
    )
    _render(f'<ul class="sm-insights">{items}</ul>')


def transaction_list(df):
    """Compact list of transactions (used for 'Recent activity')."""
    rows = []
    for row in df.itertuples():
        is_income = row.transaction_type == INCOME
        amount = format_money(row.amount if is_income else -row.amount, signed=True)
        description = escape(row.description) if row.description else escape(row.category)
        day = row.transaction_date.strftime("%d %b %Y") if not _is_missing(row.transaction_date) else "–"
        rows.append(
            f'<li class="sm-activity-row">'
            f'<div><div class="sm-activity-desc">{description}</div>'
            f'<div class="sm-activity-meta">{escape(row.category)} · {day}</div></div>'
            f'<div class="sm-activity-amount {"sm-amount-in" if is_income else "sm-amount-out"}">'
            f'{amount}</div></li>'
        )
    _render(f'<ul class="sm-activity">{"".join(rows)}</ul>')


def _is_missing(value):
    try:
        return value != value  # NaT/NaN are not equal to themselves
    except TypeError:
        return False


def empty_state(title, message):
    _render(f'<div class="sm-empty"><div class="sm-empty-title">{escape(title)}</div>'
            f'<p>{escape(message)}</p></div>')


def status_banner(message, tone="neutral"):
    """An inline message styled to match the app (tone: neutral/positive/warning/negative)."""
    _render(f'<div class="sm-banner sm-banner-{tone}">{escape(message)}</div>')


# ---------------------------------------------------------------------------
# Navigation and one-off messages that survive st.rerun()
# ---------------------------------------------------------------------------

def go_to(page):
    """
    Button callback that switches the sidebar page. It must be used as an
    on_click callback: Streamlit only allows a widget's value (here the
    navigation radio, key "nav") to be changed before the widget is drawn.
    """
    st.session_state["nav"] = page


def flash(message):
    """Queue a confirmation message to show after the next rerun."""
    st.session_state["_flash"] = message


def show_flash():
    message = st.session_state.pop("_flash", None)
    if message:
        st.toast(message)


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def style_chart(fig: go.Figure, height=320, show_legend=True):
    """Apply the shared Burgundy & Ivory chart theme to a Plotly figure."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=COLORS["charcoal"]),
        margin=dict(t=8, b=8, l=8, r=8),
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    title_text="", font=dict(color=COLORS["muted"])),
        hoverlabel=dict(bgcolor=COLORS["paper"], bordercolor=COLORS["border"],
                        font=dict(color=COLORS["charcoal"], family="Inter, sans-serif")),
        bargap=0.35,
        bargroupgap=0.08,
    )
    axis_style = dict(gridcolor=COLORS["grid"], zerolinecolor=COLORS["border"],
                      linecolor=COLORS["border"], tickfont=dict(color=COLORS["muted"]),
                      title_text="")
    fig.update_xaxes(**axis_style, showgrid=False, tickangle=0)
    fig.update_yaxes(**axis_style, tickprefix="₦", separatethousands=True, nticks=5)
    return fig


def show_chart(fig):
    st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)
