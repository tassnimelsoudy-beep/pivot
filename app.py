import streamlit as st
from scheduler import calculate_priority, prioritize_tasks
from scheduler import generate_schedule
from database import init_database, save_task, load_tasks, update_progress

st.set_page_config(
    page_title="Pivot",
    page_icon="🌱",
    layout="wide"
)
init_database()
st.title("pivot.")
st.subheader("Change the plan, not the goal.")

st.write(
    "An adaptive study planner that helps you "
    "stay on track, even when life gets in the way."
)

st.divider()

if "database_loaded" not in st.session_state:
    st.session_state.tasks = load_tasks()
    st.session_state.database_loaded = True

st.header("Add a study task")

with st.form("task_form", clear_on_submit=True):
    subject = st.text_input("Subject")
    topic = st.text_input("What do you need to study?")
    deadline = st.date_input("Deadline")

    duration = st.number_input(
        "Estimated study time (minutes)",
        min_value=15,
        max_value=600,
        step=15
    )

    difficulty = st.slider("Difficulty level", 1, 5, 3)
    confidence = st.slider("Confidence level", 1, 5, 3)

    submitted = st.form_submit_button("Add task")

    if submitted:
        if subject.strip() and topic.strip():
            task = {
                "subject": subject,
                "topic": topic,
                "deadline": deadline,
                "duration": duration,
                "difficulty": difficulty,
                "confidence": confidence
            }

            task["id"] = save_task(task)
            st.session_state.tasks.append(task)
            st.success("Task added successfully!")
        else:
            st.error("Please enter a subject and topic.")

st.divider()
st.header("Your study tasks")

if st.session_state.tasks:
    st.dataframe(st.session_state.tasks)
else:
    st.info("No tasks yet. Add your first study task!")

st.divider()
st.header("Your recommended study order")

if st.session_state.tasks:
    ranked_tasks = prioritize_tasks(st.session_state.tasks)

    for index, task in enumerate(ranked_tasks, start=1):
        priority = calculate_priority(task)

        with st.container(border=True):
            st.subheader(f"{index}. {task['subject']}")
            st.write(task["topic"])

            col1, col2, col3 = st.columns(3)

            col1.metric("Priority score", priority)
            col2.metric("Study time", f"{task['duration']} min")
            col3.metric("Confidence", f"{task['confidence']}/5")

            st.caption(f"Deadline: {task['deadline']}")

else:
    st.info("Add study tasks to receive your recommendations.")

st.divider()
st.header("Create your study plan")

available_minutes = st.number_input(
    "How many minutes do you have left today?",
    min_value=0,
    max_value=720,
    value=180,
    step=15,
    key="available_minutes"
)

energy = st.radio(
    "How is your energy today?",
    ["Low", "Normal", "High"],
    horizontal=True
)

if st.session_state.tasks:
    schedule, deferred, break_time = generate_schedule(
        st.session_state.tasks,
        available_minutes,
        energy
    )

    st.subheader("Today's study plan")

    for task in schedule:
        with st.container(border=True):
            st.markdown(f"**{task['subject']}**")
            st.write(task["topic"])
            st.write(f"{task['allocated_time']} minutes")

    st.info(f"☕ Reserved break time: {break_time} minutes")

    if deferred:
        st.subheader("Save for later")

        for task in deferred:
            st.write(
                f"{task['subject']} — "
                f"{task['remaining_duration']} minutes remaining"
            )
else:
    st.info("Add tasks to generate your study plan.")

st.divider()
st.header("Life happens.")

st.write(
    "Fell behind? Something unexpected happened? "
    "Let's adjust your plan."
)

lost_minutes = st.number_input(
    "How many minutes of study time did you lose?",
    min_value=0,
    max_value=720,
    value=30,
    step=15,
    key="lost_minutes"
)


def pivot_plan():
    previous_time = st.session_state.available_minutes

    new_time = max(
        0,
        previous_time - st.session_state.lost_minutes
    )

    st.session_state.available_minutes = new_time

    st.session_state.pivot_message = (
        f"Your plan has been adjusted from "
        f"{previous_time} to {new_time} minutes."
    )


st.button(
    "Pivot my plan",
    on_click=pivot_plan,
    type="primary",
    disabled=not st.session_state.tasks
)

if "pivot_message" in st.session_state:
    st.success(st.session_state.pivot_message)

st.divider()
st.header("Track your progress")

def log_study(task_index, minutes):
    task = st.session_state.tasks[task_index]

    task["completed_minutes"] = min(
        task["duration"],
        task.get("completed_minutes", 0) + minutes
    )

    update_progress(
        task["id"],
        task["completed_minutes"]
    )

    st.session_state.available_minutes = max(
        0,
        st.session_state.available_minutes - minutes
    )

    st.session_state.progress_message = (
        f"Great job! You completed {minutes} minutes "
        f"of {task['subject']}."
    )


unfinished_tasks = [
    i for i, task in enumerate(st.session_state.tasks)
    if task.get("completed_minutes", 0) < task["duration"]
]

if unfinished_tasks:
    selected_task = st.selectbox(
        "What did you study?",
        unfinished_tasks,
        format_func=lambda i: (
            st.session_state.tasks[i]["subject"]
            + " — "
            + st.session_state.tasks[i]["topic"]
        )
    )

    task = st.session_state.tasks[selected_task]

    remaining = (
        task["duration"]
        - task.get("completed_minutes", 0)
    )

    studied_minutes = st.number_input(
        "How many minutes did you complete?",
        min_value=1,
        max_value=remaining,
        value=min(30, remaining)
    )

    st.button(
        "Log study time",
        on_click=log_study,
        args=(selected_task, studied_minutes)
    )

elif st.session_state.tasks:
    st.success("You've completed all your study tasks!")

else:
    st.info("Add a task to start tracking progress.")

if "progress_message" in st.session_state:
    st.success(st.session_state.progress_message)

st.subheader("Your overall progress")

for task in st.session_state.tasks:
    completed = task.get("completed_minutes", 0)
    total = task["duration"]
    progress = completed / total

    with st.container(border=True):
        st.markdown(f"**{task['subject']}**")
        st.write(task["topic"])
        st.progress(progress)

        st.caption(
            f"{completed} of {total} minutes completed "
            f"({progress * 100:.0f}%)"
        )