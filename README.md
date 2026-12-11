
# Pivot 🌱

**Change the plan, not the goal.**

[**Live Demo**](https://pivot-study.streamlit.app/)

Click **Explore demo** to experience Pivot without creating a workspace.


Pivot is an adaptive study planner that helps overwhelmed students prioritize their academic responsibilities, manage their time, and recover from unexpected disruptions without sacrificing their wellbeing.

Built for **Ryze Hacks 2026 — Student Wellbeing and Productivity**.

## Inspiration

Traditional study planners assume that students can follow a perfect schedule. However, unexpected responsibilities, exhaustion, and missed study sessions often make those plans unrealistic.

Pivot was created to help students adapt their plans instead of abandoning their goals.

## Features

- **Personal Dashboard:** View pending tasks, completed tasks, available time, and overall study progress.
- **Smart Prioritization:** Rank study tasks based on deadlines, difficulty, and confidence.
- **Adaptive Scheduling:** Generate realistic study plans based on available time and energy levels.
- **Pivot My Plan:** Automatically recalculate study schedules when unexpected disruptions occur.
- **Progress Tracking:** Log completed study minutes and visualize academic progress.
- **Task Management:** Create, view, edit, and delete study tasks.
- **Private Workspaces:** Access separate SQLite databases using randomly generated workspace keys.
- **Interactive Demo:** Explore the application with preloaded sample tasks.


## Application Preview

### Welcome Page
![Welcome](screenshots/Welcome.png)

### Dashboard
![Dashboard](screenshots/Dashboard.png)

### Smart Study Plan
![Study Plan](screenshots/Study%20Plan.png)

### Adaptive Pivot Feature
![Pivot](screenshots/Pivot.png)

### Progress Tracking
![Progress](screenshots/Progress.png)


## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Interactive web interface |
| SQLite | Local data persistence |
| Plotly | Interactive data visualization |
| Pytest | Automated unit testing |
| Git & GitHub | Version control and collaboration |

## How the Scheduling Algorithm Works

Pivot calculates a weighted priority score using three factors:

- Deadline urgency — coefficient of 0.50
- Task difficulty — coefficient of 0.25
- Confidence gap — coefficient of 0.25

Tasks are ranked by priority score and allocated study time according to the student's remaining availability.

The algorithm reserves break time based on the selected energy level, excludes completed tasks, and defers unfinished work when available time is insufficient.

When students lose study time or log completed work, Pivot recalculates their remaining schedule.

## Project Structure

    pivot/
    ├── .streamlit/
    │   └── config.toml
    ├── app.py
    ├── scheduler.py
    ├── database.py
    ├── test_scheduler.py
    ├── test_database.py
    ├── requirements.txt
    ├── .gitignore
    └── README.md

## Installation

Clone the repository:

    git clone https://github.com/tassnimelsoudy-beep/pivot.git
    cd pivot

Create a virtual environment:

    python3 -m venv .venv

Activate the environment (macOS/Linux):

    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

Run the application:

    python -m streamlit run app.py

## Automated Testing

Pivot includes 11 passing automated unit tests covering:

- Deadline prioritization
- Completed task filtering
- Remaining study time
- Schedule time constraints
- Energy-based break allocation
- Zero available time
- Database insertion and retrieval
- Progress updates
- Task deletion
- Task editing
- Workspace database isolation

Run the tests:

    python -m pytest -v

## Current Limitations

- Workspace keys cannot currently be recovered.
- Daily time and energy preferences are session-based.
- Long-term data persistence depends on the hosting environment.
- Scheduling weights and break ratios are heuristic design choices.

## Future Improvements

- Calendar integration
- Personalized scheduling preferences
- Study reminders
- Long-term progress analytics
- Account authentication and cloud database storage

## AI Assistance

ChatGPT was used to assist with implementation, debugging, interface design, and documentation.

## Hackathon

Ryze Hacks 2026

Track: Student Wellbeing and Productivity

**Progress, not perfection.**
