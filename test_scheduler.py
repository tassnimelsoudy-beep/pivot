from datetime import date, timedelta

from scheduler import (
    calculate_priority,
    prioritize_tasks,
    generate_schedule
)


def make_task(**changes):
    task = {
        "subject": "Math",
        "topic": "Graphs",
        "deadline": date.today() + timedelta(days=3),
        "duration": 90,
        "difficulty": 4,
        "confidence": 2,
        "completed_minutes": 0
    }

    task.update(changes)
    return task


def test_deadline_priority():
    urgent = make_task(deadline=date.today())
    later = make_task(
        deadline=date.today() + timedelta(days=7)
    )

    assert calculate_priority(urgent) > calculate_priority(later)


def test_completed_tasks_are_excluded():
    task = make_task(completed_minutes=90)

    assert prioritize_tasks([task]) == []


def test_remaining_study_time():
    task = make_task(completed_minutes=30)

    schedule, deferred, breaks = generate_schedule(
        [task], 180, "Normal"
    )

    assert schedule[0]["allocated_time"] == 60
    assert deferred == []


def test_schedule_respects_time_limit():
    tasks = [make_task(), make_task()]

    schedule, deferred, breaks = generate_schedule(
        tasks, 120, "Normal"
    )

    total = sum(t["allocated_time"] for t in schedule)

    assert total + breaks <= 120


def test_low_energy_allows_more_breaks():
    tasks = [make_task()]

    _, _, low_breaks = generate_schedule(tasks, 180, "Low")
    _, _, high_breaks = generate_schedule(tasks, 180, "High")

    assert low_breaks > high_breaks


def test_zero_available_time():
    schedule, deferred, breaks = generate_schedule(
        [make_task()], 0, "Normal"
    )

    assert schedule == []
    assert deferred[0]["remaining_duration"] == 90
    assert breaks == 0