"""Dashboard: this week at a glance, the strength chart and recent workouts."""

from datetime import date
from html import escape

import streamlit as st

import analytics
from storage import StorageError, load_data
from views import progress_ui as ui

ui.inject_style()
ui.page_header("Dashboard", "Your week, your strength and your latest sessions")

# Read the saved data. If the file is damaged, show the error and stop.
try:
    data = load_data()
except StorageError as error:
    st.error(f"Could not read the saved workouts: {error}")
    st.stop()

today = date.today()
workouts = data["workouts"]
goal = data["weekly_goal"]

# All numbers come from analytics.py.
this_week = analytics.week_workouts(workouts, today)
count = len(this_week)
week_volume = sum(analytics.session_volume(w) for w in this_week)
week = analytics.week_days(workouts, today)  # 7 pairs: (day, workouts that day)
active_days = sum(1 for day, sessions in week if sessions)

# 1. Weekly goal and total workouts
with st.container(key="gf-card-goal"):
    ui.card_header("Weekly goal", "views/records.py")
    if goal:
        ui.html(
            f'<div class="gf-row"><div><span class="gf-big">{count}</span>'
            f'<span class="gf-of">/ {goal} sessions</span></div>'
            f"{ui.progress_bar(analytics.goal_fraction(count, goal))}</div>"
        )
    else:
        ui.html('<p class="gf-note">No weekly target yet. Set one in Progress &amp; Goals.</p>')
    ui.html(
        '<div class="gf-row"><span class="gf-label">Total workouts</span>'
        f'<span class="gf-big">{len(workouts)}</span></div>'
    )

# 2. This week: stats, two rings (goal and active days) and the day tiles
with st.container(key="gf-card-week"):
    ui.card_header(f"This week · {analytics.week_label(today)}")
    stats = (
        ui.stat("Sessions", str(count), f"/ {goal}" if goal else "no target")
        + ui.stat("Volume", analytics.format_number(week_volume), "kg·reps")
        + ui.stat("Active days", str(active_days), "/ 7")
    )
    rings = ui.rings(analytics.goal_fraction(count, goal), active_days / 7)
    tiles = "".join(ui.day_tile(day, bool(sessions), day == today) for day, sessions in week)
    ui.html(
        f'<div class="gf-row"><div>{stats}</div>{rings}</div>'
        f'<div class="gf-days">{tiles}</div>'
    )

if not workouts:
    st.info("No workouts yet. Log your first session in the Workout Logger.")
    st.stop()

# 3. Strength chart for the first exercise (A to Z) that has weighted sets
records = analytics.personal_records(workouts)
with st.container(key="gf-card-chart"):
    if records:
        first = records[sorted(records)[0]]
        ui.card_header(f"{escape(first['name'])} · best set (kg)", "views/records.py")
        ui.html(
            f'<span class="gf-big gf-accent">{analytics.format_number(first["weight_kg"])}</span>'
            '<span class="gf-of">kg personal record</span>'
        )
        points = analytics.strength_by_day(workouts, first["name"])
        st.altair_chart(ui.strength_chart(points, first["weight_kg"]), width="stretch")
    else:
        ui.card_header("Strength")
        ui.html('<p class="gf-note">No weighted sets yet. The chart appears once a set is above 0 kg.</p>')

# 4. The five most recent workouts
with st.container(key="gf-card-recent"):
    ui.card_header("Recent workouts", "views/history.py")
    rows = ""
    for workout in analytics.newest_first(workouts)[:5]:
        volume = analytics.format_number(analytics.session_volume(workout))
        rows += ui.workout_row(analytics.workout_date(workout), workout["routine_name"], volume)
    ui.html(rows)
