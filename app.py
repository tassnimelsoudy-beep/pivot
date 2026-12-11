import hashlib
import re
import secrets
import tempfile
from datetime import date, timedelta
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from database import (
    init_database, save_task, load_tasks, update_progress,
    delete_task, update_task,
)
from scheduler import calculate_priority, prioritize_tasks, generate_schedule

st.set_page_config(page_title="Pivot", page_icon="🌱", layout="wide")

# Branding: static CSS only; user-provided task text is never inserted here.
st.markdown("""
<style>
.block-container {max-width: 1120px; padding-top: 2.4rem; padding-bottom: 4rem;}
.pivot-brand {font-size: 3.1rem; font-weight: 800; letter-spacing: -.07em; color: #7254A3; line-height: 1.05;}
.pivot-eyebrow {font-size: .75rem; font-weight: 700; letter-spacing: .14em; color: #7254A3; margin-bottom: .55rem;}
.pivot-hero {background: #E9E2F4; border: 1px solid #DDD1EE; border-radius: 22px; padding: 26px 30px; margin: 0 0 20px; color: #30283B;}
.pivot-hero h1 {font-size: 2rem; line-height: 1.2; margin: 0 0 8px; padding: 0; color: #30283B;}
.pivot-hero p {margin: 0; color: #554767; line-height: 1.6;}
.pivot-note {background: #E1EBDF; border: 1px solid #C4D7C4; border-radius: 16px; padding: 17px 20px; color: #344D39; margin: 12px 0;}
[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E7DFEB; border-radius: 15px; padding: 14px 16px;}
[data-testid="stMetricValue"] {color: #7254A3;}
[data-testid="stSidebar"] {border-right: 1px solid #E2D9ED;}
</style>
""", unsafe_allow_html=True)

WORKSPACE_DIR = Path(__file__).parent / "workspace_data"
WORKSPACE_DIR.mkdir(exist_ok=True)


def get_workspace_path(key):
    return WORKSPACE_DIR / (hashlib.sha256(key.encode()).hexdigest() + ".db")


def leave_workspace():
    demo_directory = st.session_state.get("demo_directory")
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    if demo_directory is not None:
        demo_directory.cleanup()


def seed_demo(db_path):
    today = date.today()
    examples = [
        ("Linear Algebra", "Eigenvalues and eigenvectors", 1, 90, 5, 2, 30),
        ("Statistics", "Hypothesis testing", 3, 120, 4, 1, 0),
        ("Computer Science", "Sorting algorithms", 5, 60, 3, 4, 0),
        ("History", "Review key dates", 6, 45, 2, 4, 45),
    ]
    for subject, topic, days, duration, difficulty, confidence, completed in examples:
        save_task({
            "subject": subject, "topic": topic,
            "deadline": today + timedelta(days=days),
            "duration": duration, "difficulty": difficulty,
            "confidence": confidence, "completed_minutes": completed,
        }, db_path)


def start_demo():
    # Each demo session owns a temporary database; it cannot open real workspaces.
    directory = tempfile.TemporaryDirectory(prefix="pivot-demo-")
    db_path = Path(directory.name) / "demo.db"
    try:
        init_database(db_path)
        seed_demo(db_path)
    except Exception:
        directory.cleanup()
        raise
    st.session_state.demo_directory = directory
    st.session_state.db_path = db_path
    st.session_state.page = "Overview"
    st.session_state.available_minutes = 180
    st.session_state.energy_preference = "Normal"


def go_to(page):
    st.session_state.page = page


def task_label(task):
    return f"{task['subject']} — {task['topic']}"


def remaining_minutes(task):
    return max(0, task["duration"] - task.get("completed_minutes", 0))


# Access screen
if "db_path" not in st.session_state:
    st.markdown('<div class="pivot-brand">pivot.</div>', unsafe_allow_html=True)
    st.markdown("**Change the plan, not the goal.**")
    st.markdown("""
    <div class="pivot-hero">
      <div class="pivot-eyebrow">YOUR STUDY SPACE</div>
      <h1>A little progress is still progress.</h1>
      <p>Plan your studies around real life. Prioritize what matters, make room for rest, and adjust when things change.</p>
    </div>
    """, unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("New here?")
            st.write("Create your own private study workspace.")
            if st.button("Create workspace", type="primary", width="stretch"):
                key = secrets.token_hex(24)
                db_path = get_workspace_path(key)
                init_database(db_path)
                st.session_state.db_path = db_path
                st.session_state.new_workspace_key = key
                st.rerun()
    with right:
        with st.container(border=True):
            st.subheader("Welcome back!")
            with st.form("open_workspace_form"):
                access_key = st.text_input("Workspace key", type="password")
                if st.form_submit_button("Open workspace", width="stretch"):
                    access_key = access_key.strip()
                    if not re.fullmatch(r"[0-9a-f]{48}", access_key):
                        st.error("Invalid workspace key.")
                    elif not get_workspace_path(access_key).is_file():
                        st.error("Workspace not found.")
                    else:
                        st.session_state.db_path = get_workspace_path(access_key)
                        st.rerun()
    with st.container(border=True):
        st.subheader("Just looking around?")
        st.write("Explore a sample study plan with realistic tasks and progress. No workspace key needed.")
        st.button("Explore demo", on_click=start_demo, width="stretch")
        st.caption("Demo changes are temporary and separate from private workspaces.")
    st.caption("No email required. Keep your workspace key private; it cannot currently be recovered.")
    st.stop()

# These state values are deliberately separate from page-specific widget keys.
# Streamlit removes inactive widgets when navigating between pages.
db_path = st.session_state.db_path
init_database(db_path)
for key, default in {"available_minutes": 180, "energy_preference": "Normal", "page": "Overview"}.items():
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.markdown('<div class="pivot-brand">pivot.</div>', unsafe_allow_html=True)
    st.caption("Change the plan, not the goal.")
    st.divider()
    if "demo_directory" in st.session_state:
        st.info("Demo mode · sample data only")
        st.caption("Changes are temporary. Leave the demo to start your own workspace.")
    if "new_workspace_key" in st.session_state:
        st.warning("Save your workspace key somewhere private.")
        st.code(st.session_state.new_workspace_key)
        st.caption("Anyone with this key can access your workspace.")
        if st.button("I've saved my key"):
            del st.session_state.new_workspace_key
            st.rerun()
    st.caption("NAVIGATION")
    page = st.session_state.page
    navigation = {
        "Overview": "⌂  Overview",
        "My tasks": "☷  My tasks",
        "Study plan": "◷  Study plan",
        "Progress": "▥  Progress",
        "Settings": "⚙  Settings",
    }
    for destination, label in navigation.items():
        st.button(
            label,
            key=f"nav_{destination}",
            type="primary" if page == destination else "secondary",
            width="stretch",
            on_click=go_to,
            args=(destination,),
        )
    st.divider()
    st.button("Exit demo" if "demo_directory" in st.session_state else "Leave workspace", on_click=leave_workspace, width="stretch")
    st.caption("Built for Ryze Hacks 2026")

tasks = load_tasks(db_path)
ranked_tasks = prioritize_tasks(tasks)
total_minutes = sum(t["duration"] for t in tasks)
completed_minutes = sum(t.get("completed_minutes", 0) for t in tasks)
completed_count = sum(remaining_minutes(t) == 0 for t in tasks)
completion = completed_minutes / total_minutes if total_minutes else 0.0


def show_flash():
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))


def deadline_caption(task):
    days = (task["deadline"] - date.today()).days
    if days < 0:
        return f"Overdue by {-days} day(s) · {task['deadline']:%b %d, %Y}"
    if days == 0:
        return f"Due today · {task['deadline']:%b %d, %Y}"
    return f"Due in {days} day(s) · {task['deadline']:%b %d, %Y}"


def show_priority(task):
    # Display-only bands: the scheduler still uses its original numeric score.
    if remaining_minutes(task) == 0:
        st.markdown(":green[**Completed**]")
        return
    score = calculate_priority(task)
    if score >= 4:
        st.markdown(":red[**High priority**]")
    elif score >= 2.5:
        st.markdown(":orange[**Medium priority**]")
    else:
        st.markdown(":green[**Low priority**]")


def show_time_breakdown(schedule, break_time, spare, available):
    # This is a time budget, not a clock-based timeline or prescribed break order.
    if available == 0:
        return
    colors = ["#7254A3", "#56836B", "#59779B", "#9663A1", "#9A7750"]
    segments = [
        (f"Task {i + 1}", task["allocated_time"], colors[i % len(colors)])
        for i, task in enumerate(schedule)
    ]
    if break_time:
        segments.append(("Reserved breaks", break_time, "#D9BD96"))
    if spare:
        segments.append(("Unallocated time", spare, "#DDD8E1"))
    fig = go.Figure()
    for label, minutes, color in segments:
        fig.add_trace(go.Bar(
            name=label, x=[minutes], y=["Time budget"], orientation="h",
            marker=dict(color=color, line=dict(color="#FBF8F3", width=1)),
            text=[f"{minutes}m" if minutes / available >= 0.09 else ""],
            textposition="inside", insidetextanchor="middle",
            hovertemplate=f"{label}: %{{x}} min<extra></extra>",
        ))
    fig.update_layout(
        barmode="stack", height=110, showlegend=False,
        margin=dict(l=0, r=5, t=5, b=35),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(range=[0, available], title="Minutes", fixedrange=True,
                   showgrid=False, zeroline=False),
        yaxis=dict(visible=False, fixedrange=True),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    for i, task in enumerate(schedule, 1):
        st.text(f"Task {i}: {task['subject']} · {task['allocated_time']} min")
    st.caption(f"Breaks: {break_time} min · Unallocated: {spare} min. Breaks can be taken throughout the study session.")


def show_ranked_task(task, index):
    with st.container(border=True):
        st.markdown(f"**{index}. {task['subject']}**")
        st.write(task["topic"])
        st.caption(deadline_caption(task))
        show_priority(task)
        a, b, c = st.columns(3)
        a.metric("Priority", calculate_priority(task))
        b.metric("Remaining (min)", remaining_minutes(task))
        c.metric("Confidence", f"{task['confidence']}/5")


# OVERVIEW
if page == "Overview":
    st.markdown("""
    <div class="pivot-hero">
      <div class="pivot-eyebrow">TODAY'S OVERVIEW</div>
      <h1>Small steps, big progress.</h1>
      <p>Here's where you are today. You don't need a perfect plan to make meaningful progress.</p>
    </div>
    """, unsafe_allow_html=True)
    a, b, c, d = st.columns(4)
    a.metric("Pending tasks", len(ranked_tasks))
    b.metric("Study progress", f"{completion:.0%}")
    c.metric("Time left today", f"{st.session_state.available_minutes}m")
    d.metric("Completed tasks", completed_count)
    st.progress(completion)
    st.caption(f"{completed_minutes} of {total_minutes} planned study minutes logged across your current tasks.")
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Your next steps")
        if ranked_tasks:
            for i, task in enumerate(ranked_tasks[:3], 1):
                show_ranked_task(task, i)
        else:
            st.info("You're all caught up, or haven't added any tasks yet.")
        st.button("Manage my tasks", on_click=go_to, args=("My tasks",))
    with right:
        st.markdown("""
        <div class="pivot-note"><strong>Life happens.</strong><br>
        Falling behind doesn't mean giving up. Make a plan that works with the time you have left.</div>
        """, unsafe_allow_html=True)
        st.button("Adjust my study plan", type="primary", on_click=go_to, args=("Study plan",), width="stretch")
        st.button("Log study progress", on_click=go_to, args=("Progress",), width="stretch")
        st.caption("Your energy matters as much as your deadlines.")

# MY TASKS
elif page == "My tasks":
    st.title("My tasks")
    st.caption("One topic at a time. Add, organize, and update what you need to study.")
    show_flash()
    with st.expander("Add a study task", expanded=not tasks):
        with st.form("task_form", clear_on_submit=True):
            a, b = st.columns(2)
            subject = a.text_input("Subject")
            topic = b.text_input("What do you need to study?")
            a, b = st.columns(2)
            deadline = a.date_input("Deadline")
            duration = b.number_input("Estimated study time (minutes)", min_value=15, max_value=600, value=60, step=15)
            a, b = st.columns(2)
            difficulty = a.slider("Difficulty level", 1, 5, 3)
            confidence = b.slider("Confidence level", 1, 5, 3)
            if st.form_submit_button("Add task", type="primary"):
                if not subject.strip() or not topic.strip():
                    st.error("Please enter a subject and topic.")
                else:
                    save_task({"subject": subject.strip(), "topic": topic.strip(), "deadline": deadline,
                               "duration": duration, "difficulty": difficulty, "confidence": confidence,
                               "completed_minutes": 0}, db_path)
                    st.session_state.flash = "Task added successfully!"
                    st.rerun()
    st.subheader("Your study tasks")
    if not tasks:
        st.info("No tasks yet. Add your first study task!")
    for task in tasks:
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.markdown(f"**{task['subject']}**")
                st.write(task["topic"])
                st.caption(deadline_caption(task))
                show_priority(task)
            with right:
                st.metric("Remaining", f"{remaining_minutes(task)} min")
            st.progress(task.get("completed_minutes", 0) / task["duration"])
            with st.expander("Edit or delete task"):
                with st.form(f"edit_form_{task['id']}"):
                    a, b = st.columns(2)
                    subject = a.text_input("Subject", value=task["subject"])
                    topic = b.text_input("Topic", value=task["topic"])
                    a, b = st.columns(2)
                    deadline = a.date_input("Deadline", value=task["deadline"])
                    duration = b.number_input("Study time (minutes)", min_value=15, max_value=600, value=task["duration"], step=15)
                    a, b = st.columns(2)
                    difficulty = a.slider("Difficulty", 1, 5, task["difficulty"])
                    confidence = b.slider("Confidence", 1, 5, task["confidence"])
                    if st.form_submit_button("Save changes"):
                        if not subject.strip() or not topic.strip():
                            st.error("Subject and topic are required.")
                        elif duration < task.get("completed_minutes", 0):
                            st.error("Study time cannot be less than already completed minutes.")
                        else:
                            update_task(task["id"], {"subject": subject.strip(), "topic": topic.strip(),
                                        "deadline": deadline, "duration": duration, "difficulty": difficulty,
                                        "confidence": confidence}, db_path)
                            st.session_state.flash = "Task updated successfully!"
                            st.rerun()
                with st.form(f"delete_form_{task['id']}"):
                    confirm = st.checkbox("I understand this deletes the task and its progress.")
                    if st.form_submit_button("Delete task"):
                        if confirm:
                            delete_task(task["id"], db_path)
                            st.session_state.flash = "Task deleted."
                            st.rerun()
                        else:
                            st.warning("Please confirm before deleting.")

# STUDY PLAN
elif page == "Study plan":
    st.title("Study plan")
    st.caption("A realistic plan based on your deadlines, confidence, difficulty and available time.")
    show_flash()

    def sync_time():
        st.session_state.available_minutes = st.session_state._available_widget

    def sync_energy():
        st.session_state.energy_preference = st.session_state._energy_widget

    def pivot_plan():
        old = st.session_state.available_minutes
        new = max(0, old - st.session_state._lost_widget)
        st.session_state.available_minutes = new
        st.session_state._available_widget = new
        st.session_state.flash = f"Your plan has been adjusted from {old} to {new} minutes."

    st.session_state._available_widget = st.session_state.available_minutes
    st.session_state._energy_widget = st.session_state.energy_preference
    a, b = st.columns(2)
    a.number_input("How many minutes do you have left today?", min_value=0, max_value=720,
                   step=15, key="_available_widget", on_change=sync_time)
    b.radio("How is your energy today?", ["Low", "Normal", "High"], horizontal=True,
            key="_energy_widget", on_change=sync_energy)
    with st.container(border=True):
        st.markdown("""
        <div class="pivot-note"><strong>Life happens.</strong><br>Lost some study time? Adjust your plan without starting over.</div>
        """, unsafe_allow_html=True)
        st.number_input("How many minutes of study time did you lose?", min_value=0, max_value=720,
                        value=30, step=15, key="_lost_widget")
        st.button("↻ Pivot my plan", type="primary", on_click=pivot_plan, disabled=not ranked_tasks,
                  width="stretch")
    available = st.session_state.available_minutes
    if ranked_tasks:
        schedule, deferred, break_time = generate_schedule(tasks, available, st.session_state.energy_preference)
        study_time = sum(t["allocated_time"] for t in schedule)
        spare = max(0, available - study_time - break_time)
        a, b, c = st.columns(3)
        a.metric("Planned study", f"{study_time} min")
        b.metric("Reserved breaks", f"{break_time} min")
        c.metric("Unallocated time", f"{spare} min")
        st.subheader("Your time breakdown")
        show_time_breakdown(schedule, break_time, spare, available)
        st.subheader("Today's study plan")
        if not schedule:
            st.info("No study time available right now. Your unfinished tasks are still saved.")
        for index, task in enumerate(schedule, 1):
            with st.container(border=True):
                a, b = st.columns([3, 1])
                a.markdown(f"**{index}. {task['subject']}**")
                a.write(task["topic"])
                a.caption(deadline_caption(task))
                with a:
                    show_priority(task)
                b.metric("Study block", f"{task['allocated_time']} min")
        if break_time:
            st.info(f"☕ Reserve {break_time} minutes for breaks across your study time.")
        if deferred:
            st.subheader("Save for later")
            for task in deferred:
                st.write(f"{task_label(task)} — {task['remaining_duration']} minutes remaining")
        with st.expander("Why these tasks come first"):
            st.caption("Our prototype ranks tasks using deadline urgency, difficulty and confidence. Energy changes the reserved break budget, not the priority score. Display bands: high is 4 or above, medium is 2.5 to below 4, and low is below 2.5. These are prototype thresholds, not a validated measure of urgency.")
            for index, task in enumerate(ranked_tasks, 1):
                show_ranked_task(task, index)
    else:
        st.info("No unfinished tasks to schedule.")
        st.button("Add a task", on_click=go_to, args=("My tasks",))

# PROGRESS
elif page == "Progress":
    st.title("Your progress")
    st.caption("Small wins count. Record what you've studied and see how far you've come.")
    show_flash()

    def log_study(task_id, minutes):
        current = next((t for t in load_tasks(db_path) if t["id"] == task_id), None)
        if current is None:
            return
        actual = min(minutes, remaining_minutes(current))
        update_progress(task_id, current.get("completed_minutes", 0) + actual, db_path)
        st.session_state.available_minutes = max(0, st.session_state.available_minutes - actual)
        st.session_state.flash = f"Great job! You completed {actual} minutes of {current['subject']}."

    a, b, c = st.columns(3)
    a.metric("Minutes studied", completed_minutes)
    b.metric("Tasks completed", f"{completed_count}/{len(tasks)}")
    c.metric("Overall progress", f"{completion:.0%}")
    left, right = st.columns([3, 2])
    with left:
        with st.container(border=True):
            st.subheader("Log study time")
            unfinished = {t["id"]: t for t in ranked_tasks}
            if unfinished:
                selected = st.selectbox("What did you study?", list(unfinished), format_func=lambda i: task_label(unfinished[i]))
                remaining = remaining_minutes(unfinished[selected])
                minutes = st.number_input("How many minutes did you complete?", min_value=1,
                                          max_value=remaining, value=min(30, remaining),
                                          key=f"study_minutes_{selected}_{remaining}")
                st.button("Log study time", type="primary", on_click=log_study, args=(selected, minutes))
            elif tasks:
                st.success("You've completed all your study tasks!")
            else:
                st.info("Add a task to start tracking progress.")
            st.caption("Logged minutes are deducted from the time you have left today. Don't also count them as lost time.")
    with right:
        with st.container(border=True):
            st.subheader("Study breakdown")
            if total_minutes:
                fig = go.Figure(go.Pie(labels=["Completed", "Remaining"], values=[completed_minutes, max(0, total_minutes-completed_minutes)],
                                       hole=0.72, sort=False, marker=dict(colors=["#7254A3", "#DFE9DD"]), textinfo="none",
                                       hovertemplate="%{label}: %{value} min<extra></extra>"))
                fig.update_layout(height=250, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)",
                                  plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.02),
                                  annotations=[dict(text=f"{completion:.0%}", x=0.5, y=0.5, showarrow=False, font=dict(size=27, color="#7254A3"))])
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            else:
                st.info("Your chart will appear when you add tasks.")
    st.subheader("Progress by task")
    for task in tasks:
        with st.container(border=True):
            st.markdown(f"**{task['subject']}**")
            st.write(task["topic"])
            done = task.get("completed_minutes", 0)
            ratio = done / task["duration"]
            st.progress(ratio)
            st.caption(f"{done} of {task['duration']} minutes completed ({ratio:.0%})")

# SETTINGS
elif page == "Settings":
    st.title("Settings")
    with st.container(border=True):
        if "demo_directory" in st.session_state:
            st.subheader("Your demo workspace")
            st.write("This workspace contains sample data. Changes are temporary and cannot be recovered after leaving.")
            st.button("Exit demo", key="leave_settings", on_click=leave_workspace)
        else:
            st.subheader("Your private workspace")
            st.write("Your tasks and progress are stored in a separate SQLite database. Keep your access key private.")
            st.caption("If you lose your key, it cannot currently be recovered. Workspace data is stored on the server; persistence depends on the hosting setup.")
            st.button("Leave workspace", key="leave_settings", on_click=leave_workspace)
    with st.container(border=True):
        st.subheader("About Pivot")
        st.write("Pivot helps students build a realistic study plan and adjust when life gets in the way.")
        st.caption("Built for Ryze Hacks 2026 · Python, Streamlit, SQLite and Plotly.")
        st.caption("Daily time and energy preferences are session-based and reset when you leave or refresh the workspace. Priority and break rules are prototype heuristics, not clinical recommendations.")
