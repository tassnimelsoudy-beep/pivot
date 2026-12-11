from datetime import date

from database import (
    init_database,
    save_task,
    load_tasks,
    update_progress,
    delete_task,
    update_task
)


def make_task():
    return {
        "subject": "Math",
        "topic": "Graphs",
        "deadline": date.today(),
        "duration": 90,
        "difficulty": 4,
        "confidence": 2,
        "completed_minutes": 0
    }


def test_save_and_load(tmp_path):
    db = tmp_path / "test.db"
    init_database(db)

    save_task(make_task(), db)

    tasks = load_tasks(db)

    assert len(tasks) == 1
    assert tasks[0]["subject"] == "Math"


def test_update_progress(tmp_path):
    db = tmp_path / "test.db"
    init_database(db)

    task_id = save_task(make_task(), db)
    update_progress(task_id, 30, db)

    assert load_tasks(db)[0]["completed_minutes"] == 30


def test_delete_task(tmp_path):
    db = tmp_path / "test.db"
    init_database(db)

    task_id = save_task(make_task(), db)
    delete_task(task_id, db)

    assert load_tasks(db) == []


def test_edit_task(tmp_path):
    db = tmp_path / "test.db"
    init_database(db)

    task = make_task()
    task_id = save_task(task, db)

    update_progress(task_id, 30, db)

    task["subject"] = "Statistics"
    update_task(task_id, task, db)

    saved = load_tasks(db)[0]

    assert saved["subject"] == "Statistics"
    assert saved["completed_minutes"] == 30


def test_workspace_isolation(tmp_path):
    db1 = tmp_path / "student1.db"
    db2 = tmp_path / "student2.db"

    init_database(db1)
    init_database(db2)

    save_task(make_task(), db1)

    assert len(load_tasks(db1)) == 1
    assert load_tasks(db2) == []