from datetime import date


def calculate_priority(task):
    days_left = (task["deadline"] - date.today()).days

    urgency = 10 / (max(days_left, 0) + 1)
    difficulty = task["difficulty"]
    confidence_gap = 6 - task["confidence"]

    priority = (
        urgency * 0.5
        + difficulty * 0.25
        + confidence_gap * 0.25
    )

    return round(priority, 2)


def prioritize_tasks(tasks):
    unfinished_tasks = [
        task for task in tasks
        if task.get("completed_minutes", 0) < task["duration"]
    ]

    return sorted(
        unfinished_tasks,
        key=calculate_priority,
        reverse=True
    )


def generate_schedule(tasks, available_minutes, energy):
    break_ratios = {
        "Low": 0.25,
        "Normal": 0.15,
        "High": 0.10
    }

    break_time = round(
        available_minutes * break_ratios[energy]
    )

    remaining_time = available_minutes - break_time

    schedule = []
    deferred = []

    for task in prioritize_tasks(tasks):
        unfinished_time = max(
            0,
            task["duration"] - task.get("completed_minutes", 0)
        )

        if unfinished_time == 0:
            continue

        allocated_time = min(
            unfinished_time, remaining_time
        )

        if allocated_time > 0:
            schedule.append({
                **task,
                "allocated_time": allocated_time
            })

            remaining_time -= allocated_time

        if allocated_time < unfinished_time:
            deferred.append({
                **task,
                "remaining_duration":
                    unfinished_time - allocated_time
            })

    return schedule, deferred, break_time