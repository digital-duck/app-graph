# Node verification: migrator, db_connection
# Edge verification: migrations apply once, atomically, and are tracked in user_version
import sqlite3

import pytest

from app.database import connect
from app.migrate import load_migrations, migrate


def write(directory, name, sql):
    (directory / name).write_text(sql)


def version(path):
    conn = sqlite3.connect(path)
    try:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    finally:
        conn.close()


def test_applies_pending_migrations_only(tmp_path):
    db = tmp_path / "a.db"
    write(tmp_path, "001_a.sql", "CREATE TABLE a (x);\nINSERT INTO a VALUES ('semi;colon'); -- done; really\n")
    assert migrate(db, tmp_path) == 1
    write(tmp_path, "002_b.sql", "INSERT INTO a VALUES ('two')")
    assert migrate(db, tmp_path) == 2
    assert migrate(db, tmp_path) == 2
    assert [r[0] for r in sqlite3.connect(db).execute("SELECT x FROM a")] == ["semi;colon", "two"]


def test_failing_migration_changes_nothing(tmp_path):
    db = tmp_path / "a.db"
    write(tmp_path, "001_a.sql", "CREATE TABLE a (x);")
    migrate(db, tmp_path)
    write(tmp_path, "002_bad.sql", "CREATE TABLE b (y);\nDROP TABLE a;\nINSERT INTO nowhere VALUES (1);")
    with pytest.raises(sqlite3.OperationalError):
        migrate(db, tmp_path)
    tables = [r[0] for r in sqlite3.connect(db).execute("SELECT name FROM sqlite_master")]
    assert tables == ["a"]
    assert version(db) == 1


def test_database_newer_than_code_is_refused(tmp_path):
    db = tmp_path / "a.db"
    sqlite3.connect(db).execute("PRAGMA user_version = 5")
    with pytest.raises(RuntimeError, match="newer"):
        migrate(db, tmp_path)


def test_gap_in_numbering_is_refused(tmp_path):
    write(tmp_path, "002_a.sql", "CREATE TABLE a (x);")
    with pytest.raises(ValueError):
        load_migrations(tmp_path)


def test_connections_enforce_foreign_keys(tmp_path):
    conn = connect(tmp_path / "a.db")
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    finally:
        conn.close()
