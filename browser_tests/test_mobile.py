"""Worker-visible mobile behaviour through a real browser and HTTP server."""

import re

import pytest
from playwright.sync_api import expect


def test_worker_finds_and_updates_case(page, sign_in, capture):
    sign_in()
    page.get_by_role("textbox", name="Search cases").fill("Browser Alex")
    page.get_by_role("textbox", name="Search cases").press("Enter")
    page.get_by_role("link", name=re.compile("Browser Alex Example")).click()
    expect(page.get_by_role("heading", name="Browser Alex Example", exact=True)).to_be_visible()
    capture(
        "case-before-edit", page.get_by_role("button", name="Save personal details", exact=True)
    )
    page.get_by_label("Phone", exact=True).fill("07700 900123")
    with page.expect_navigation(wait_until="domcontentloaded"):
        page.get_by_role("button", name="Save personal details", exact=True).click()
    expect(page.get_by_label("Phone", exact=True)).to_have_value("07700 900123")
    page.reload()
    expect(page.get_by_label("Phone", exact=True)).to_have_value("07700 900123")
    capture("case-after-edit")


@pytest.fixture
def landing_hero(page):
    page.goto("/")
    heading = page.get_by_role("heading", name="Outreach Case Management", exact=True)
    expect(heading).to_be_visible()
    return page.locator("section").filter(has=heading)


@pytest.fixture
def landing_actions(landing_hero):
    sign_in = landing_hero.get_by_role("link", name="Sign in", exact=True)
    create_account = landing_hero.get_by_role("link", name="Create account", exact=True)
    invite = landing_hero.get_by_text(
        "To create an account you need an invite code from an admin.", exact=True
    )
    # Both landing designs are exercised while #43 is open.
    if sign_in.count() or create_account.count() or invite.count():
        expect(invite).to_be_visible()
        return {"login": "Sign in", "signup": "Create account"}
    return {"login": "Login", "signup": "Get Started"}


def test_landing_fits_phone(page, landing_hero, landing_actions, capture):
    if landing_actions["signup"] == "Create account":
        expect(
            page.get_by_text(
                "Record case notes by voice and keep each person’s support in one place, "
                "straight from your phone.",
                exact=True,
            )
        ).to_be_visible()
    capture(
        "landing",
        landing_hero.get_by_role("link", name=landing_actions["signup"], exact=True),
        landing_hero.get_by_role("link", name=landing_actions["login"], exact=True),
    )


@pytest.mark.parametrize(
    ("form", "path", "field"),
    [
        ("login", "/login", "Password"),
        ("signup", "/sign-up", "Invite Code"),
    ],
    ids=["login", "signup"],
)
def test_landing_auth_links_open_the_right_form(
    page, landing_hero, landing_actions, capture, form, path, field
):
    action = landing_actions[form]
    heading = "Sign Up" if action == "Get Started" else action
    landing_hero.get_by_role("link", name=action, exact=True).click()
    expect(page).to_have_url(re.compile(rf"{path}$"))
    expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
    expect(page.get_by_label(field, exact=True)).to_be_visible()
    capture(form, page.get_by_role("button", name=heading, exact=True))


@pytest.mark.parametrize(
    ("path", "heading"),
    [
        ("/dashboard", "Home"),
        ("/cases", "Active cases"),
        ("/cases/review", "Cases to review"),
        ("/cases/new", "Create New Case"),
    ],
    ids=["home", "active-cases", "review-cases", "create-case"],
)
def test_worker_screen_fits_phone(page, sign_in, capture, path, heading):
    sign_in()
    page.goto(path)
    expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()
    if path == "/cases":
        expect(page.get_by_role("link", name=re.compile("Browser Alex Example"))).to_be_visible()
    if path == "/cases/review":
        expect(page.get_by_role("link", name=re.compile("Browser Taylor Review"))).to_be_visible()
    capture(heading.lower().replace(" ", "-"), page.get_by_role("button", name="Open menu"))


def test_worker_creates_case_and_uses_mobile_navigation(page, sign_in, capture):
    sign_in()
    page.get_by_role("link", name="New Case", exact=True).click()
    page.get_by_label("Full name or known name", exact=True).fill("Browser Robin Example")
    capture("new-case-ready", page.get_by_role("button", name="Create Case", exact=True))
    page.get_by_role("button", name="Create Case", exact=True).click()
    expect(page.get_by_role("heading", name="Browser Robin Example", exact=True)).to_be_visible()
    capture("created-case")
    page.get_by_role("button", name="Open menu").click()
    page.get_by_role("link", name="Reports", exact=True).click()
    expect(page, "The mobile menu should open Reports").to_have_url(re.compile(r"/reports$"))
    with page.expect_download() as download:
        page.get_by_role("link", name="Export CSV", exact=True).click()
    assert download.value.suggested_filename.endswith(".csv")
    capture("reports-export", page.get_by_role("link", name="Export CSV", exact=True))


def test_reports_fit_phone_and_export_selected_dates(page, sign_in, capture):
    sign_in()
    page.goto("/reports")
    date_range = page.get_by_role("region", name="Date range")
    heading = page.get_by_role("heading", level=1)
    expect(heading).to_be_visible()
    export = page.get_by_role("link", name="Export CSV", exact=True)
    menu = page.get_by_role("button", name="Open menu", exact=True)

    # Check the existing reports screen as well as the date controls in #50.
    if heading.inner_text() == "Reports" and date_range.count() == 0:
        capture("reports", menu, export)
        return

    expect(page.get_by_role("heading", name="Reports All time", exact=True)).to_be_visible()
    expect(date_range).to_be_visible()
    capture("reports-all-time", menu, export)
    start = date_range.get_by_label("From", exact=True)
    end = date_range.get_by_label("To", exact=True)
    apply_dates = date_range.get_by_role("button", name="Apply dates", exact=True)

    start.fill("2026-11-01")
    end.fill("2026-11-30")
    apply_dates.click()
    expect(
        page.get_by_role("heading", name="Reports 1 Nov 2026 to 30 Nov 2026", exact=True)
    ).to_be_visible()
    expect(start).to_have_value("2026-11-01")
    expect(end).to_have_value("2026-11-30")
    capture("reports-custom-range", start, end, apply_dates, export)

    with page.expect_download() as download:
        export.click()
    assert download.value.suggested_filename == "sots-report-2026-11-01_to_2026-11-30.csv"
