"""Shared look for the Dashboard and Progress & Goals pages.

This file only decides how things are drawn. All calculations live in
analytics.py. Each helper below returns a small piece of HTML (one card
part), and the CSS at the top gives those pieces their style.
"""

import math
from datetime import date
from html import escape

import altair as alt
import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitAPIException

# Colors come from the team theme in .streamlit/config.toml.
ACCENT = st.get_option("theme.primaryColor") or "#D7F75B"
CARD = st.get_option("theme.secondaryBackgroundColor") or "#2B2D31"
TEXT = st.get_option("theme.textColor") or "#F4F4F5"
DARK_TEXT = "#1A1C10"  # text drawn on top of the lime accent

# Cards are st.container(key="gf-card-..."). Streamlit gives each keyed
# container the CSS class "st-key-<key>", which the first rule targets.
STYLE = f"""
<style>
[class*="st-key-gf-card"] {{ background: {CARD}; border-radius: 24px; padding: 1.25rem 1.4rem; }}
.gf-title {{ font-size: 2rem; font-weight: 700; }}
.gf-sub, .gf-label, .gf-of, .gf-note {{ color: color-mix(in srgb, {TEXT} 55%, transparent); }}
.gf-sub {{ margin: 0 0 0.9rem; }}
.gf-heading {{ font-size: 1.15rem; font-weight: 600; }}
.gf-label {{ font-size: 0.85rem; }}
.gf-note {{ margin: 0; }}
.gf-accent {{ color: {ACCENT}; }}
.gf-row {{ display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; }}
.gf-big {{ font-size: 1.6rem; font-weight: 700; }}
.gf-of {{ font-size: 0.9rem; font-weight: 400; margin-left: 0.2rem; }}

/* Thick rounded progress bar */
.gf-bar {{ flex: 1; min-width: 9rem; height: 14px; border-radius: 7px;
  background: color-mix(in srgb, {TEXT} 12%, transparent); }}
.gf-bar div {{ height: 14px; border-radius: 7px; background: {ACCENT}; }}

/* Stats next to the rings */
.gf-stat {{ margin-bottom: 0.5rem; }}
.gf-stat .gf-big {{ color: {ACCENT}; font-size: 1.4rem; }}
.gf-rings {{ width: 130px; height: 130px; }}

/* Monday to Sunday tiles */
.gf-days {{ display: grid; grid-template-columns: repeat(7, minmax(0, 58px));
  justify-content: space-between; gap: 0.3rem; margin-top: 0.75rem; }}
.gf-day {{ border-radius: 999px; padding: 1rem 0; text-align: center; line-height: 1.3;
  background: color-mix(in srgb, black 22%, transparent); }}
.gf-day small {{ display: block; font-size: 0.72rem; }}
.gf-day.gf-on {{ background: {ACCENT}; color: {DARK_TEXT}; }}
.gf-day.gf-today {{ outline: 1.5px solid color-mix(in srgb, {TEXT} 40%, transparent); }}

/* One recent workout */
.gf-item {{ display: flex; justify-content: space-between; align-items: center; gap: 1rem;
  background: color-mix(in srgb, black 22%, transparent); border-radius: 18px;
  padding: 0.75rem 1rem; margin-top: 0.5rem; }}

/* "See all" links: lime, on the right of the card title, also on phones */
[class*="st-key-gf-card"] [data-testid="stPageLink"] p {{ color: {ACCENT}; font-weight: 600; }}
[class*="st-key-gf-card"] [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap; }}
[class*="st-key-gf-card"] [data-testid="stHorizontalBlock"] > div {{ min-width: 0; }}
[class*="st-key-gf-card"] [data-testid="stColumn"]:has([data-testid="stPageLink"]) [data-testid="stVerticalBlock"] {{
  align-items: flex-end; }}

/* Save button text */
[class*="st-key-gf-card"] button[kind^="primary"] p {{ color: {DARK_TEXT}; font-weight: 600; }}

/* Phones: smaller rings and tiles */
@media (max-width: 640px) {{
  .gf-rings {{ width: 100px; height: 100px; }}
  .gf-days {{ gap: 0.2rem; }}
  .gf-day {{ padding: 0.75rem 0; }}
}}
</style>
"""


def inject_style() -> None:
    """Add the CSS above to the current page."""
    st.markdown(STYLE, unsafe_allow_html=True)


def html(markup: str) -> None:
    """Show a piece of our own HTML on the page."""
    st.markdown(markup, unsafe_allow_html=True)


def page_header(title: str, subtitle: str) -> None:
    """Large page title with a short line under it."""
    html(f'<div class="gf-title">{title}</div><p class="gf-sub">{subtitle}</p>')


def card_header(title: str, link_page: str | None = None) -> None:
    """Card title on the left and an optional "See all" link on the right."""
    title_col, link_col = st.columns([3, 1], vertical_alignment="center")
    title_col.markdown(f'<div class="gf-heading">{title}</div>', unsafe_allow_html=True)
    if link_page:
        try:
            link_col.page_link(link_page, label="See all")
        except StreamlitAPIException:
            pass  # the linked page is not registered in app.py


def short_date(day: date) -> str:
    """date(2026, 11, 23) -> "Nov 23"."""
    return f"{day:%b} {day.day}"


def progress_bar(fraction: float) -> str:
    """Thick bar filled to `fraction` (already capped at 1.0) with its percent."""
    percent = round(fraction * 100)
    return (
        f'<span class="gf-label">{percent}%</span>'
        f'<div class="gf-bar"><div style="width:{percent}%"></div></div>'
    )


def stat(label: str, value: str, of: str) -> str:
    """One lime number with a small label above and a grey "/ target" after it."""
    return (
        f'<div class="gf-stat"><div class="gf-label">{label}</div>'
        f'<span class="gf-big">{value}</span><span class="gf-of">{of}</span></div>'
    )


def rings(outer: float, inner: float) -> str:
    """Two rings inside each other, each filled to a fraction between 0 and 1."""
    parts = ""
    for radius, fraction in [(52, outer), (36, inner)]:
        length = 2 * math.pi * radius  # full circle length
        # Grey track, then the lime arc on top of it, starting at 12 o'clock.
        parts += (
            f'<circle cx="60" cy="60" r="{radius}" fill="none" stroke="{TEXT}" '
            'stroke-opacity="0.1" stroke-width="10"/>'
        )
        if fraction > 0:
            parts += (
                f'<circle cx="60" cy="60" r="{radius}" fill="none" stroke="{ACCENT}" '
                f'stroke-width="10" stroke-linecap="round" '
                f'stroke-dasharray="{length * fraction:.1f} {length:.1f}" '
                'transform="rotate(-90 60 60)"/>'
            )
    return f'<svg class="gf-rings" viewBox="0 0 120 120">{parts}</svg>'


def day_tile(day: date, trained: bool, is_today: bool) -> str:
    """One rounded day shape: lime when trained, outlined when it is today."""
    classes = "gf-day"
    if trained:
        classes += " gf-on"
    if is_today:
        classes += " gf-today"
    return f'<div class="{classes}"><small>{day:%a}</small><b>{day.day}</b></div>'


def workout_row(day: date, routine_name: str, volume: str) -> str:
    """One recent workout. The name is escaped so typed text is never run as HTML."""
    return (
        f'<div class="gf-item"><div><div class="gf-label">{short_date(day)}</div>'
        f"<div>{escape(routine_name)}</div></div>"
        f'<div><span class="gf-big">{volume}</span><span class="gf-of">kg·reps</span></div></div>'
    )


def strength_chart(points: list, record_kg: float) -> alt.LayerChart:
    """Line with one dot per day (best set in kg) and a dashed line at the record."""
    frame = pd.DataFrame(points, columns=["date", "weight_kg"])
    frame["date"] = pd.to_datetime(frame["date"])

    # Y axis from 20 kg below the lightest point to 10 kg above the record,
    # so a small gain looks small instead of filling the whole chart.
    low = max(0, frame["weight_kg"].min() - 20)
    high = record_kg + 10

    line = (
        alt.Chart(frame)
        .mark_line(color=ACCENT, strokeWidth=3, point=alt.OverlayMarkDef(color=ACCENT, size=110, filled=True))
        .encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(format="%b %d", values=list(frame["date"]))),
            y=alt.Y("weight_kg:Q", title=None, scale=alt.Scale(domain=[low, high])),
            tooltip=[
                alt.Tooltip("date:T", title="Date", format="%b %d, %Y"),
                alt.Tooltip("weight_kg:Q", title="Best set (kg)"),
            ],
        )
    )
    record_line = (
        alt.Chart(pd.DataFrame({"weight_kg": [record_kg]}))
        .mark_rule(color=ACCENT, strokeDash=[4, 4])
        .encode(y="weight_kg:Q")
    )
    return (line + record_line).properties(height=210, background="transparent")
