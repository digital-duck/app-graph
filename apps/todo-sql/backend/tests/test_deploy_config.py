"""Deployment settings: DATABASE_PATH, CORS_ORIGINS, APP_ENV and /health (change app-graph__deploy-todo-sql-cloud)."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
GOOD_KEY = "k" * 40


def run_python(code: str, **env: str) -> subprocess.CompletedProcess:
    """Run code in a fresh interpreter in the backend folder, with only the named deployment variables set."""
    clean = {k: v for k, v in os.environ.items() if k not in ("DATABASE_PATH", "CORS_ORIGINS", "APP_ENV", "APP_SECRET_KEY")}
    clean.update(env)
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=clean, capture_output=True, text=True, timeout=60)


# ---- database location

def test_database_path_defaults_to_todos_db():
    out = run_python("from app import database; print(database.DATABASE_PATH)")
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "todos.db"


def test_database_path_comes_from_the_environment(tmp_path):
    target = tmp_path / "volume" / "data.db"
    target.parent.mkdir()
    code = ("from app import database; print(database.DATABASE_PATH); database.init_db(); "
            "c = database.connect(); print(c.execute('PRAGMA user_version').fetchone()[0] > 0)")
    out = run_python(code, DATABASE_PATH=str(target))
    assert out.returncode == 0, out.stderr
    assert out.stdout.split() == [str(target), "True"]
    assert target.exists()


def test_data_written_to_the_volume_path_survives_a_restart(tmp_path):
    target = tmp_path / "data.db"
    write = "from app import database; database.init_db(); c = database.connect(); c.execute(\"INSERT INTO users (email, password_hash) VALUES ('a@x.io', 'h')\"); c.commit()"
    read = "from app import database; database.init_db(); print(database.connect().execute('SELECT email FROM users').fetchone()[0])"
    assert run_python(write, DATABASE_PATH=str(target)).returncode == 0
    out = run_python(read, DATABASE_PATH=str(target))
    assert out.stdout.strip() == "a@x.io", out.stderr


# ---- browser origins

PREFLIGHT = """
from fastapi.testclient import TestClient
from app.main import app
r = TestClient(app).options('/projects', headers={'Origin': ORIGIN, 'Access-Control-Request-Method': 'GET',
                                                   'Access-Control-Request-Headers': 'authorization'})
print(r.headers.get('access-control-allow-origin'))
"""


def preflight(origin: str, **env: str) -> str:
    out = run_python(f"ORIGIN = {origin!r}\n" + PREFLIGHT, **env)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def test_default_origin_is_the_local_development_server():
    assert preflight("http://localhost:5173") == "http://localhost:5173"
    assert preflight("https://todo.example.com") == "None"


def test_listed_origins_are_allowed_and_others_are_not():
    env = {"CORS_ORIGINS": "https://todo.example.com, https://app.example.com"}
    assert preflight("https://todo.example.com", **env) == "https://todo.example.com"
    assert preflight("https://app.example.com", **env) == "https://app.example.com"
    assert preflight("https://evil.example.com", **env) == "None"
    assert preflight("http://localhost:5173", **env) == "None"


def test_an_empty_origin_list_falls_back_to_the_default():
    assert preflight("http://localhost:5173", CORS_ORIGINS=" ") == "http://localhost:5173"


# ---- secret in production

IMPORT_SECURITY = "from app import security; print(len(security.SECRET_KEY))"


def test_production_without_a_secret_refuses_to_start_and_names_the_variable():
    out = run_python(IMPORT_SECURITY, APP_ENV="production")
    assert out.returncode != 0
    assert "APP_SECRET_KEY" in out.stderr


def test_production_with_a_short_secret_refuses_to_start():
    out = run_python(IMPORT_SECURITY, APP_ENV="production", APP_SECRET_KEY="short")
    assert out.returncode != 0
    assert "APP_SECRET_KEY" in out.stderr


def test_production_with_a_strong_secret_starts():
    out = run_python(IMPORT_SECURITY, APP_ENV="production", APP_SECRET_KEY=GOOD_KEY)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == str(len(GOOD_KEY))


@pytest.mark.parametrize("env", [{}, {"APP_ENV": "development"}])
def test_development_without_a_secret_uses_a_random_key_and_warns(env):
    out = run_python(IMPORT_SECURITY, **env)
    assert out.returncode == 0, out.stderr
    assert "APP_SECRET_KEY" in out.stderr  # the warning


# ---- health

def test_health_needs_no_token_and_says_only_that_the_server_is_up(client, db_path, monkeypatch):
    import app.main as main

    monkeypatch.setattr(main, "connect", lambda: __import__("app.database", fromlist=["connect"]).connect(db_path))
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_health_is_5xx_when_the_database_cannot_be_opened(client, monkeypatch):
    import app.main as main

    def broken():
        raise sqlite3.OperationalError("unable to open database file")

    monkeypatch.setattr(main, "connect", broken)
    r = client.get("/health")
    assert r.status_code == 503
    assert "unable" not in r.text and "database file" not in r.text  # no internals in the answer
