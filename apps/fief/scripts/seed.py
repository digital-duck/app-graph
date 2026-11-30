"""Seed fief's output folder with what the blueprint does not generate (see ../PLAN.md).

    python apps/fief/scripts/seed.py ~/projects/wgong/graph-code-apps/fief apps/fief/fief

Copied from the fief checkout, never overwriting a file that exists:
- tests/: fief's own suite, unchanged; plus tests/conftest_layers.py, the lean conftest lower parts run with
- assets inside the package: templates/, static/, locale/, alembic/ (migrations), the email-template HTML, py.typed, and
  the empty __init__.py files
Written here (fief keeps them in pyproject.toml and its CI workflow):
- requirements-test.txt: fief's pinned dependencies and test dependencies (psycopg2 as psycopg2-binary: no compiler in
  the test image), for the test image built from it
- .env: the environment fief's CI tests with, SQLite variant (public test values from fief's own workflow)
- pytest.ini: fief's [tool.pytest.ini_options] without xdist and coverage
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ASSETS = ["fief/templates", "fief/static", "fief/locale", "fief/alembic", "fief/py.typed"]

REQUIREMENTS = """\
# fief's [project] dependencies (pyproject.toml, commit a77e7fb); psycopg2 -> psycopg2-binary (same module, no compiler)
aiomysql==0.2.0
aiosqlite==0.20.0
alembic==1.14.0
apscheduler==3.10.4
argon2_cffi==23.1.0
asgi-babel==0.10.0
asyncpg==0.30.0
dramatiq[redis]==1.17.1
email_validator==2.2.0
fastapi==0.115.4
fief-client==0.20.0
furl==2.1.3
httpx-oauth==0.15.1
itsdangerous==2.2.0
Jinja2==3.1.4
jwcrypto==1.5.6
loguru==0.7.2
phonenumbers>=8.12.48,<8.14
posthog>=3.0.1,<4
postmarker==1.0
pydantic==2.9.2
python-multipart==0.0.17
pydantic-settings==2.6.1
pwdlib[argon2,bcrypt]==0.2.1
sendgrid==6.11.0
psycopg2-binary==2.9.10
pycountry>=23,<25
python-slugify==8.0.4
pytz==2024.2
rich==13.9.4
sentry_dramatiq==0.3.3
sentry-sdk==2.18.0
sqlalchemy[mypy]==2.0.36
sqlalchemy-utils==0.41.2
typer==0.12.5
uvicorn[standard]==0.32.0
WTForms==3.2.1
zxcvbn-rs-py==0.1.1
# fief's test environment ([tool.hatch.envs.default])
asgi-lifespan
beautifulsoup4
httpx<0.28
pytest==8.3.3  # pytest-asyncio 0.21 (pinned by fief) breaks on pytest 8.4+
pytest-asyncio>=0.21,<0.22
pytest-mock
pytest-xdist  # only for its worker_id fixture, which fief's conftest asks for; tests run without -n
respx
"""

ENV = """\
# fief's CI test environment (.github/actions/test/action.yml), SQLite variant: public test values, not secrets
ENVIRONMENT=development
TELEMETRY_ENABLED=0
SECRET=ThisShouldBeChangedInProduction
ENCRYPTION_KEY=uSieBJ_695D2NA7bOPUJqFGCS2_qI8G4aI6L42WhjjM=
GENERATED_JWK_SIZE=1024
DATABASE_TYPE=SQLITE
DATABASE_NAME=fief
ALLOW_ORIGIN_REGEX=http://localhost:3000
FIEF_CLIENT_ID=FIEF_CLIENT_ID
FIEF_CLIENT_SECRET=FIEF_CLIENT_SECRET
"""

PYTEST_INI = """\
[pytest]
# fief's [tool.pytest.ini_options], without -n auto (xdist) and --cov
markers =
    test_data
    access_token
    authenticated_admin
    htmx
asyncio_mode = strict
pythonpath = .
# fief's CI compiles the translations first (hatch run translations.compile)
addopts = -p tests.compile_translations
"""

CONFTEST_LAYERS = '''\
"""The conftest fief's lower parts (db, models, services, ...) run their tests with, in place of tests/conftest.py.

fief's own conftest imports all three apps and runs the alembic migrations, so as shipped no test can run until the
whole package exists. The tests of the lower parts need little or nothing from it; fixtures are added here part by part,
copied from tests/conftest.py, as the parts that need them are built. The apps' parts use tests/conftest.py unchanged.
"""
'''


def copy_new(src: Path, dst: Path) -> int:
    """Copy a file or a tree, keeping every file that exists at the destination; returns files copied."""
    if src.is_file():
        if dst.exists():
            return 0
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return 1
    return sum(copy_new(p, dst / p.relative_to(src)) for p in src.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def write_new(path: Path, text: str) -> int:
    if path.exists():
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return 1


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repo", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    n = copy_new(args.repo / "tests", args.out / "tests")
    for rel in ASSETS:
        n += copy_new(args.repo / rel, args.out / rel)
    pkg = args.repo / "fief"
    for p in pkg.rglob("*"):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(args.repo)
        if p.suffix == ".py" and not p.read_text().strip():
            n += copy_new(p, args.out / rel)                       # empty __init__.py
        elif p.suffix != ".py" and not any(rel == Path(a) or Path(a) in rel.parents for a in ASSETS):
            n += copy_new(p, args.out / rel)                       # e.g. services/email_template/*.html
    n += write_new(args.out / "requirements-test.txt", REQUIREMENTS)
    n += write_new(args.out / ".env", ENV)
    n += write_new(args.out / "pytest.ini", PYTEST_INI)
    n += write_new(args.out / "tests/conftest_layers.py", CONFTEST_LAYERS)
    # tests/compile_translations.py (compiles fief/locale/*.po before the tests) and tests/conftest_apps.py are kept in
    # the output folder itself: written once by hand, versioned there
    print(f"seeded {n} files into {args.out}")


if __name__ == "__main__":
    main()
