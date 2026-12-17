"""Projects: picking one, changing it, showing its name and saving it."""

import re

import pytest
from conftest import csrf_token, post_new_case, register

from app.extensions import db
from app.models.case import Case, Project


def project_dropdown(page: str) -> str:
    """Return only the project dropdown from a page's HTML."""
    return page.split('name="project"')[1].split("</select>")[0]


def project_options(page: str) -> list[str]:
    """List the projects offered in the dropdown, leaving out the blank first option."""
    return re.findall(r">([^<]+)</option>", project_dropdown(page))[1:]


def case_with_project(client, project: str) -> Case:
    """Create a case and set its project directly, as the forms won't accept the old "settled"."""
    post_new_case(client, voice_transcript="spoke about housing")
    case = Case.query.one()
    case.project = project
    db.session.commit()
    return case


def edit_case(client, case: Case, **fields):
    """Save changes to a case the way the case page does, then reload it."""
    token = csrf_token(client, f"/cases/{case.id}")
    response = client.post(f"/cases/{case.id}/edit", json=fields, headers={"X-CSRFToken": token})
    db.session.refresh(case)
    return response


SETTLED_LABELS = [
    ("settled", "Settled (old)"),
    ("settled-hotels", "Settled – Hotels"),
    ("settled-temp", "Settled – Temp accommodation"),
]

CURRENT_PROJECTS = ["Core", "Settled – Hotels", "Settled – Temp accommodation", "EU"]


# --- picking a project -----------------------------------------------------


def test_create_form_offers_only_the_current_projects(client):
    """Open the new case form and check it offers the 4 current projects and nothing else."""
    register(client, "worker@example.org")

    page = client.get("/cases/new").get_data(as_text=True)

    assert project_options(page) == CURRENT_PROJECTS


def test_case_page_offers_only_the_current_projects(client):
    """Open a Core case and check it offers the 4 current projects and nothing else."""
    register(client, "worker@example.org")
    case = case_with_project(client, "core")

    page = client.get(f"/cases/{case.id}").get_data(as_text=True)

    assert project_options(page) == CURRENT_PROJECTS


@pytest.mark.parametrize("project", ["settled-hotels", "settled-temp"])
def test_a_case_can_be_created_with_each_settled_project(client, project):
    """Fill in the new case form with each new project and check the case is saved with it."""
    register(client, "worker@example.org")

    post_new_case(client, project=project)

    assert Case.query.one().project == project


def test_a_case_cannot_be_created_as_old_settled(client):
    """Send the new case form with the old project and check no case is saved."""
    register(client, "worker@example.org")

    post_new_case(client, project="settled")

    assert Case.query.count() == 0


# --- changing a project ----------------------------------------------------


def test_old_settled_case_has_its_project_selected(client):
    """Open an old case and check "Settled (old)" is already selected in the dropdown."""
    register(client, "worker@example.org")
    case = case_with_project(client, "settled")

    page = client.get(f"/cases/{case.id}").get_data(as_text=True)

    assert '<option value="settled" selected>Settled (old)</option>' in project_dropdown(page)


def test_old_settled_case_keeps_its_project_when_the_key_worker_changes(client):
    """Clear an old case's key worker and check it saves and the project stays the same."""
    register(client, "worker@example.org")
    case = case_with_project(client, "settled")

    # The case page sends both fields, because they share a form.
    response = edit_case(client, case, project="settled", key_worker_id="")

    assert response.status_code == 200
    assert case.project == "settled"


@pytest.mark.parametrize("new_project", ["settled-hotels", "settled-temp"])
def test_old_settled_case_can_move_to_a_new_project(client, new_project):
    """Change an old case to each new settled project and check it is saved."""
    register(client, "worker@example.org")
    case = case_with_project(client, "settled")

    edit_case(client, case, project=new_project)

    assert case.project == new_project


def test_a_case_cannot_be_changed_to_old_settled(client):
    """Try to change a Core case to the old project and check it is refused."""
    register(client, "worker@example.org")
    case = case_with_project(client, "core")

    response = edit_case(client, case, project="settled")

    assert response.status_code == 400
    assert case.project == "core"


# --- showing the project name ----------------------------------------------


@pytest.mark.parametrize(("project", "label"), SETTLED_LABELS)
def test_case_page_shows_the_project_name(client, project, label):
    """Open a case and check the badge at the top shows the project's full name."""
    register(client, "worker@example.org")
    case = case_with_project(client, project)

    page = client.get(f"/cases/{case.id}").get_data(as_text=True)

    # Only look above the first form, so the project dropdown can't match.
    heading = page.split('id="identity-form"')[0]
    assert label in heading


@pytest.mark.parametrize("list_page", ["/dashboard?q=Jo", "/cases", "/cases/review"])
@pytest.mark.parametrize(("project", "label"), SETTLED_LABELS)
def test_lists_show_the_project_name(client, list_page, project, label):
    """Check search results, active cases and cases to review show the project's full name."""
    register(client, "worker@example.org")
    case_with_project(client, project)

    page = client.get(list_page).get_data(as_text=True)

    assert label in page


@pytest.mark.parametrize(("project", "label"), SETTLED_LABELS)
def test_reports_show_the_settled_project_names(client, project, label):
    """Open the reports page and check it lists the case's project by its full name."""
    register(client, "worker@example.org")
    case_with_project(client, project)

    page = client.get("/reports").get_data(as_text=True)

    assert label in page


# --- saving to the database ------------------------------------------------


@pytest.mark.parametrize("project", Project.LABELS)
def test_project_values_fit_in_the_database(project):
    """Check each saved value fits its column, because SQLite doesn't enforce the limit."""
    assert len(project) <= Case.project.type.length
