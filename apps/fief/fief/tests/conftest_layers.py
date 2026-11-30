"""The conftest fief's lower parts (db, models, services, ...) run their tests with, in place of tests/conftest.py.

fief's own conftest imports all three apps and runs the alembic migrations, so as shipped no test can run until the
whole package exists. The tests of the lower parts need little or nothing from it; fixtures are added here part by part,
copied from tests/conftest.py, as the parts that need them are built. The apps' parts use tests/conftest.py unchanged.
"""

from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest


# --- copied from tests/conftest.py ---------------------------------------------------------------------------------------

@pytest.fixture
def smtplib_mock() -> Generator[MagicMock, None, None]:
    with patch("smtplib.SMTP", autospec=True) as mock:
        yield mock
