"""Progress & Goals: weekly target, personal record and strength by exercise."""

from datetime import date
from html import escape

import streamlit as st

import analytics
from storage import StorageError, load_data, update_data
from views import progress_ui as ui

ui.inject_style()
ui.page_header("Progress &amp; Goals", "Set your weekly target and follow each lift")

try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

# 1. Weekly target: a whole number of sessions, 1 or more
with st.container(key="gf-card-goal"):
    ui.card_header("Weekly target")
    with st.form("weekly_goal_form", border=False):
        target = st.number_input(
            "Weekly target (sessions)", min_value=1, step=1, value=data["weekly_goal"] or 1
        )
        submitted = st.form_submit_button("Save goal", type="primary")

    if submitted:

        def set_goal(saved: dict) -> None:
            saved["weekly_goal"] = int(target)

        # update_data (storage.py) loads, applies set_goal and saves safely.
        try:
            data = update_data(set_goal)
            st.success(f"Weekly target saved: {int(target)} sessions.")
        except StorageError as error:
            st.error(f"Could not save the target: {error}")

    # Completion: the text shows the true count, the bar stops at 100%.
    today = date.today()
    workouts = data["workouts"]
    goal = data["weekly_goal"]
    count = len(analytics.week_workouts(workouts, today))
    label = analytics.week_label(today)
    if goal:
        ui.html(
            f'<div class="gf-label">{label}</div>'
            f'<div class="gf-row"><div><span class="gf-big">{count}</span>'
            f'<span class="gf-of">of {goal} sessions</span></div>'
            f"{ui.progress_bar(analytics.goal_fraction(count, goal))}</div>"
        )
    else:
        ui.html(f'<p class="gf-note">{label} · {count} so far. Set a target to track completion.</p>')

# 2. One exercise: its record and its best set per day
names = analytics.exercise_names(workouts)  # {normalized name: display name}
with st.container(key="gf-card-exercise"):
    ui.card_header("Exercise progress")
    if not names:
        ui.html('<p class="gf-note">No workouts yet. Log a session to see progress.</p>')
        st.stop()

    key = st.selectbox("Exercise", options=list(names), format_func=names.get)
    record = analytics.personal_records(workouts).get(key)
    if record is None:
        ui.html(
            f'<p class="gf-note">{escape(names[key])} has no weighted sets yet, '
            "so there is no record or chart.</p>"
        )
        st.stop()

    ui.html(
        f'<span class="gf-big gf-accent">{analytics.format_number(record["weight_kg"])}</span>'
        f'<span class="gf-of">kg personal record, set on {ui.short_date(record["date"])}</span>'
    )
    points = analytics.strength_by_day(workouts, names[key])
    st.altair_chart(ui.strength_chart(points, record["weight_kg"]), width="stretch")
