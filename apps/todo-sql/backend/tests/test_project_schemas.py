# Node verification: project_schemas
import pytest
from pydantic import ValidationError

from app.project_schemas import MemberAdd, ProjectIn


def test_defaults_and_stripped_name():
    project = ProjectIn(name="  Apollo ")
    assert (project.name, project.status, project.description) == ("Apollo", "active", "")


@pytest.mark.parametrize("data", [{"name": " "}, {"name": "p", "status": "lost"}, {"name": "p", "due_date": "soon"},
                                  {"name": "p", "start_date": "2026-02-01", "due_date": "2026-01-01"}])
def test_invalid_projects(data):
    with pytest.raises(ValidationError):
        ProjectIn(**data)


def test_member_email_is_normalised_and_role_defaults():
    member = MemberAdd(email=" Bob@Example.com ")
    assert (member.email, member.role) == ("bob@example.com", "member")
    with pytest.raises(ValidationError):
        MemberAdd(email="b@b.co", role="boss")
