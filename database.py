import sqlite3
from pathlib import Path
from datetime import date

DB_NAME = Path(__file__).with_name("pivot.db")


def init_database(db_path=DB_NAME):
    conn = sqlite3.connect(db_path)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            topic TEXT NOT NULL,
            deadline TEXT NOT NULL,
            duration INTEGER NOT NULL,
            difficulty INTEGER NOT NULL,
            confidence INTEGER NOT NULL,
            completed_minutes INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def save_task(task, db_path=DB_NAME):
    conn = sqlite3.connect(db_path)

    cursor = conn.execute("""
        INSERT INTO tasks (
            subject, topic, deadline, duration,
            difficulty, confidence, completed_minutes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        task["subject"],
        task["topic"],
        task["deadline"].isoformat(),
        task["duration"],
        task["difficulty"],
        task["confidence"],
        task.get("completed_minutes", 0)
    ))

    task_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return task_id


def load_tasks(db_path=DB_NAME):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        "SELECT * FROM tasks ORDER BY id"
    ).fetchall()

    conn.close()

    tasks = []

    for row in rows:
        task = dict(row)
        task["deadline"] = date.fromisoformat(task["deadline"])
        tasks.append(task)

    return tasks


def update_progress(task_id, completed_minutes, db_path=DB_NAME):
    conn = sqlite3.connect(db_path)

    conn.execute("""
        UPDATE tasks
        SET completed_minutes = ?
        WHERE id = ?
    """, (completed_minutes, task_id))

    conn.commit()
    conn.close()


def delete_task(task_id, db_path=DB_NAME):
    conn = sqlite3.connect(db_path)

    conn.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    conn.commit()
    conn.close()


def update_task(task_id, task, db_path=DB_NAME):
    conn = sqlite3.connect(db_path)

    conn.execute("""
        UPDATE tasks
        SET subject = ?,
            topic = ?,
            deadline = ?,
            duration = ?,
            difficulty = ?,
            confidence = ?
        WHERE id = ?
    """, (
        task["subject"],
        task["topic"],
        task["deadline"].isoformat(),
        task["duration"],
        task["difficulty"],
        task["confidence"],
        task_id
    ))

    conn.commit()
    conn.close()