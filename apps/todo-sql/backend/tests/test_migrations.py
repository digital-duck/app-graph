# Node verification: migration_001, migration_002, migration_003, migration_004, migration_005, migration_006, migration_007, migration_008, migration_009, migration_010, migration_011, migration_012, migration_013, migration_014
# Edge verification: databases from before migrations upgrade without losing rows
import sqlite3

import pytest

from app.database import connect, init_db

# what the SQLAlchemy version of this app created: no constraints, no user_version
ORM_TABLE = """
CREATE TABLE todos (id INTEGER NOT NULL, title VARCHAR NOT NULL, completed BOOLEAN NOT NULL, PRIMARY KEY (id))
"""


def old_database(path, rows):
    conn = sqlite3.connect(path)
    with conn:
        conn.execute(ORM_TABLE)
        conn.executemany("INSERT INTO todos VALUES (?, ?, ?)", rows)
    conn.close()


def test_new_database_has_the_current_tables_and_no_data(db):
    names = [r["name"] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'task_search_%' AND name NOT LIKE 'note_search_%' AND name NOT LIKE 'contact_search_%' ORDER BY name")]
    assert names == ["activity", "comments", "contact_details", "contact_notes", "contact_search", "contact_tags", "contact_tasks",
                     "contacts", "milestones", "note_search", "note_tags", "notes", "project_members", "projects", "sqlite_sequence", "tags",
                     "task_dependencies", "task_search", "task_tags", "tasks", "users"]
    assert db.execute("PRAGMA user_version").fetchone()[0] == 14
    assert db.execute("SELECT count(*) FROM projects").fetchone()[0] == 0


def test_old_database_keeps_its_rows_and_ids(tmp_path):
    path = tmp_path / "old.db"
    rows = [(1, "a", 1), (3, "b", 0)]
    old_database(path, rows)
    init_db(path)
    conn = connect(path)
    upgraded = conn.execute("SELECT id, title, status FROM tasks ORDER BY id")
    assert [tuple(r) for r in upgraded] == [(1, "a", "done"), (3, "b", "backlog")]
    assert [r["name"] for r in conn.execute("SELECT name FROM projects")] == ["Inbox"]
    assert {r[0] for r in conn.execute("SELECT project_id FROM tasks")} == {1}
    with conn:
        assert conn.execute("INSERT INTO tasks (project_id, title) VALUES (1, 'c')").lastrowid == 4
    conn.close()


def add_user(conn, email, admin):
    with conn:
        conn.execute("INSERT INTO users (email, password_hash, is_admin) VALUES (?, 'x', ?)", (email, admin))


def members(conn):
    return [tuple(r) for r in conn.execute("SELECT project_id, user_id, role FROM project_members")]


def test_first_admin_registered_later_owns_the_inbox(tmp_path):
    path = tmp_path / "old.db"
    old_database(path, [(1, "a", 0)])
    init_db(path)
    conn = connect(path)
    assert members(conn) == []
    add_user(conn, "admin@b.co", 1)
    add_user(conn, "other@b.co", 0)
    assert members(conn) == [(1, 1, "owner")]
    conn.close()


def test_an_existing_admin_owns_the_inbox(tmp_path):
    import shutil

    from app.migrate import MIGRATIONS_DIR, migrate

    before = tmp_path / "migrations"
    before.mkdir()
    for file in sorted(MIGRATIONS_DIR.glob("00[123]_*.sql")):
        shutil.copy(file, before)
    path = tmp_path / "phase1.db"
    migrate(path, before)
    conn = connect(path)
    add_user(conn, "admin@b.co", 1)
    add_user(conn, "other@b.co", 0)
    with conn:
        conn.execute("INSERT INTO tasks (title) VALUES ('a')")
    conn.close()
    init_db(path)
    conn = connect(path)
    assert members(conn) == [(1, 1, "owner")]
    conn.close()


def test_deleting_a_project_removes_its_tasks_and_members(db):
    add_user(db, "admin@b.co", 1)
    with db:
        db.execute("INSERT INTO projects (name) VALUES ('p')")
        db.execute("INSERT INTO project_members (project_id, user_id) VALUES (1, 1)")
        db.execute("INSERT INTO tasks (project_id, title) VALUES (1, 'a')")
        db.execute("DELETE FROM projects")
    assert members(db) == []
    assert db.execute("SELECT count(*) FROM tasks").fetchone()[0] == 0


def test_row_breaking_a_new_constraint_stops_the_upgrade_without_loss(tmp_path):
    path = tmp_path / "old.db"
    old_database(path, [(1, "  ", 0)])
    with pytest.raises(sqlite3.IntegrityError):
        init_db(path)
    conn = sqlite3.connect(path)
    assert conn.execute("SELECT count(*) FROM todos").fetchone()[0] == 1
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    conn.close()


@pytest.mark.parametrize("title, priority", [("   ", 2), (None, 2), ("a", 4)])
def test_constraints_reject_bad_rows(db, title, priority):
    with db:
        db.execute("INSERT INTO projects (name) VALUES ('p')")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK|NOT NULL"):
        db.execute("INSERT INTO tasks (project_id, title, priority) VALUES (1, ?, ?)", (title, priority))


@pytest.mark.parametrize("sql", ["INSERT INTO tasks (project_id, title) VALUES (99, 'a')",
                                 "INSERT INTO tasks (project_id, title, assignee_id) VALUES (99, 'a', 1)",
                                 "INSERT INTO projects (name) VALUES (' ')",
                                 "INSERT INTO projects (name, status) VALUES ('p', 'lost')",
                                 "INSERT INTO projects (name, start_date, due_date) VALUES ('p', '2026-02-01', '2026-01-01')"])
def test_project_constraints(db, sql):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(sql)


def test_planning_rules_hold_in_the_database(db):
    db.execute("INSERT INTO projects (name) VALUES ('a'), ('b')")
    db.execute("INSERT INTO milestones (project_id, name) VALUES (1, 'm')")
    db.execute("INSERT INTO tasks (project_id, title, milestone_id) VALUES (1, 'x', 1), (1, 'y', NULL), (2, 'z', NULL)")
    for sql in ["INSERT INTO tasks (project_id, title, milestone_id) VALUES (2, 'w', 1)",
                "UPDATE tasks SET milestone_id = 1 WHERE id = 3",
                "INSERT INTO task_dependencies VALUES (1, 1)",
                "INSERT INTO task_dependencies VALUES (1, 3)",
                "INSERT INTO milestones (project_id, name) VALUES (1, ' ')"]:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(sql)
    db.execute("INSERT INTO task_dependencies VALUES (1, 2)")
    db.execute("DELETE FROM milestones WHERE id = 1")
    assert db.execute("SELECT milestone_id FROM tasks WHERE id = 1").fetchone()[0] is None
    db.execute("DELETE FROM tasks WHERE id = 2")
    assert db.execute("SELECT count(*) FROM task_dependencies").fetchone()[0] == 0
