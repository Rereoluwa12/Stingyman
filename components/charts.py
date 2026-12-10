"""
Plotly chart builders. Each function takes prepared data (from
services/finance.py) and returns a styled figure, so pages only decide
*which* chart to show, not how to draw it.

Colour use: income is burgundy and expenses muted rose throughout the app,
and single-series charts use burgundy only, so colours never need a key
beyond the legend.
"""

import plotly.graph_objects as go

from components.ui import style_chart
from config import COLORS
from services.finance import month_label

MONEY_HOVER = "₦%{y:,.2f}"


def _month_ticks(months):
    """
    Short axis labels: 'Jul', 'Aug', ... with the year added only on the first
    month and whenever the year changes ('Jan<br>2027'). This keeps labels
    horizontal and readable even when charts sit side by side.
    """
    labels, last_year = [], None
    for month in months:
        name, year = month_label(month).split()
        labels.append(f"{name[:3]}<br>{year}" if year != last_year else name[:3])
        last_year = year
    return labels


def income_vs_expenses(summary):
    """Grouped monthly bars: income against expenses."""
    months = _month_ticks(summary["month"])
    fig = go.Figure([
        go.Bar(name="Income", x=months, y=summary["income"],
               marker_color=COLORS["burgundy"], hovertemplate=f"Income: {MONEY_HOVER}<extra></extra>"),
        go.Bar(name="Expenses", x=months, y=summary["expenses"],
               marker_color=COLORS["rose"], hovertemplate=f"Expenses: {MONEY_HOVER}<extra></extra>"),
    ])
    fig.update_layout(barmode="group", barcornerradius=4, hovermode="x unified")
    return style_chart(fig)


def monthly_savings(summary):
    """Net savings per month; months where spending beat income are drawn in rose."""
    months = _month_ticks(summary["month"])
    colors = [COLORS["burgundy"] if value >= 0 else COLORS["rose"] for value in summary["savings"]]
    fig = go.Figure(go.Bar(
        x=months, y=summary["savings"], marker_color=colors,
        hovertemplate=f"Net savings: {MONEY_HOVER}<extra></extra>",
    ))
    fig.update_layout(barcornerradius=4)
    return style_chart(fig, show_legend=False)


def balance_trend(summary):
    """Running balance (cumulative savings) over time."""
    months = _month_ticks(summary["month"])
    fig = go.Figure(go.Scatter(
        x=months, y=summary["cumulative_balance"], mode="lines+markers",
        line=dict(color=COLORS["burgundy"], width=2),
        marker=dict(size=8, color=COLORS["burgundy"], line=dict(color=COLORS["paper"], width=2)),
        fill="tozeroy", fillcolor="rgba(100, 30, 53, 0.06)",
        hovertemplate=f"Balance: {MONEY_HOVER}<extra></extra>",
    ))
    fig.update_layout(hovermode="x unified")
    return style_chart(fig, show_legend=False)


def category_bars(breakdown, height=None):
    """Horizontal bars of spending per category, largest at the top."""
    data = breakdown.iloc[::-1]  # Plotly draws the first row at the bottom
    fig = go.Figure(go.Bar(
        x=data["amount"], y=data["category"], orientation="h",
        marker_color=COLORS["burgundy"],
        text=[f"{share:.0%}" for share in data["share"]], textposition="outside",
        textfont=dict(color=COLORS["muted"]), cliponaxis=False,
        customdata=data["share"],
        hovertemplate="%{y}: ₦%{x:,.2f} (%{customdata:.0%})<extra></extra>",
    ))
    fig.update_layout(barcornerradius=4, bargap=0.45)
    fig = style_chart(fig, height=height or max(180, 44 * len(data) + 40), show_legend=False)
    # Money runs along the x-axis here, so move the currency formatting across.
    fig.update_yaxes(tickprefix="", separatethousands=False, showgrid=False, nticks=0)
    fig.update_xaxes(tickprefix="₦", separatethousands=True, showgrid=True, nticks=4)
    # Extra right margin so the percentage label beside the longest bar is not cut off.
    fig.update_layout(margin=dict(r=44))
    return fig


def budget_vs_actual(history):
    """Monthly spending bars against each month's budget, drawn as a marker line."""
    months = _month_ticks(history["month"])
    fig = go.Figure([
        go.Bar(name="Spent", x=months, y=history["expenses"], marker_color=COLORS["rose"],
               hovertemplate=f"Spent: {MONEY_HOVER}<extra></extra>"),
        go.Scatter(name="Budget", x=months, y=history["budget"], mode="lines+markers",
                   line=dict(color=COLORS["burgundy"], width=2, dash="dot"),
                   marker=dict(size=8, color=COLORS["burgundy"]),
                   hovertemplate=f"Budget: {MONEY_HOVER}<extra></extra>"),
    ])
    fig.update_layout(barcornerradius=4, hovermode="x unified")
    return style_chart(fig)
