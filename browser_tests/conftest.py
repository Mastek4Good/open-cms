"""Isolated local app and browser evidence; never use a deployed instance."""

import json
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

import pytest
import requests
from playwright.sync_api import expect
from werkzeug.serving import make_server

from app import create_app
from app.extensions import db
from app.services.auth_service import AuthService
from app.services.case_service import CaseService
from config import TestingConfig, config_by_name

VIEWPORT = {"width": 375, "height": 812}
WORKER_EMAIL = "browser.worker@example.test"
WORKER_PASSWORD = "fictional-browser-password"


def pytest_addoption(parser):
    parser.addoption(
        "--prove-layout-failure",
        action="store_true",
        help="Intentionally overflow the test page to verify failure evidence; exits non-zero.",
    )


@pytest.fixture
def server_url(tmp_path, monkeypatch):
    class BrowserConfig(TestingConfig):
        SECRET_KEY = "fictional-browser-session-key"
        SESSION_COOKIE_SECURE = False
        MFA_REQUIRED_ROLES = ["admin"]
        DB_DIR = str(tmp_path)
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'browser.sqlite'}"
        UPLOAD_FOLDER = str(tmp_path / "uploads")
        DEMO_ACCOUNT_ENABLED = False
        DEMO_CASES_ENABLED = False
        DEMO_RESET_TIME = ""
        W3W_API_KEY = "fictional-location-key"
        TRANSCRIPTION_URL = "http://transcriber.invalid"

    unexpected = []

    def external_response(_session, method, url, **kwargs):
        # Stub only outbound HTTP boundaries. All application layers stay real.
        if url == "https://api.what3words.com/v3/autosuggest":
            payload = {"suggestions": [{"words": "fictional.local.example", "country": "GB"}]}
        elif url == "http://transcriber.invalid/inference":
            payload = {"text": "Fictional browser-test transcript."}
        else:
            unexpected.append(url)
            raise AssertionError(f"Unexpected outbound application request: {method} {url}")
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps(payload).encode()
        response.headers["Content-Type"] = "application/json"
        return response

    monkeypatch.setattr(requests.Session, "request", external_response)
    monkeypatch.setitem(config_by_name, "browser", BrowserConfig)
    app = create_app("browser")
    with app.app_context():
        worker, error = AuthService().register_user(
            WORKER_EMAIL, "Browser Worker", WORKER_PASSWORD, "test-invite", "test-invite"
        )
        assert error is None
        case, error = CaseService().create_case(
            worker.id, full_name="Browser Alex Example", phone_number="07700 900001", project="core"
        )
        assert case is not None and error is None
        case, error = CaseService().create_case(
            worker.id,
            full_name="Browser Taylor Review",
            voice_transcript="Fictional outreach transcript.",
        )
        assert case is not None and error is None

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        thread.start()
        deadline = time.monotonic() + 10
        while True:
            try:
                with urlopen(url, timeout=1) as response:  # noqa: S310 -- fixed loopback server
                    assert response.status == 200
                break
            except URLError:
                if time.monotonic() >= deadline:
                    pytest.fail("Temporary browser-test server did not become ready")
                time.sleep(0.05)
        yield url
        assert not unexpected, f"Unexpected external requests: {unexpected}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
        with app.app_context():
            db.session.remove()
            db.engine.dispose()
        assert not thread.is_alive(), "Browser-test server did not stop"


@pytest.fixture
def browser_context_args(browser_context_args, server_url):
    return {
        **browser_context_args,
        "base_url": server_url,
        "viewport": VIEWPORT,
        "locale": "en-GB",
        "timezone_id": "Europe/London",
        "service_workers": "block",
    }


@pytest.fixture
def page(context, server_url, pytestconfig):
    unexpected = []
    origin = urlsplit(server_url).netloc

    def local_only(route):
        url = urlsplit(route.request.url)
        if url.scheme in {"http", "https"} and url.netloc == origin:
            route.continue_()
        else:
            unexpected.append(route.request.url)
            route.abort()

    context.route("**/*", local_only)
    if pytestconfig.getoption("--prove-layout-failure"):
        context.add_init_script(
            "document.addEventListener('DOMContentLoaded', () => {"
            "const probe = document.createElement('div');"
            "probe.style.width = '900px'; probe.textContent = 'Intentional layout regression';"
            "document.body.append(probe); });"
        )
    page = context.new_page()
    yield page
    assert not unexpected, f"Unexpected external browser requests: {unexpected}"


@pytest.fixture
def sign_in(page):
    def login():
        page.goto("/login")
        submit = page.get_by_role("button", name=re.compile(r"^(Login|Sign in)$"))
        expect(submit, "The sign-in form should show its submit button").to_be_visible()
        page.get_by_label("Email Address", exact=True).fill(WORKER_EMAIL)
        page.get_by_label("Password", exact=True).fill(WORKER_PASSWORD)
        submit.click()
        expect(page.get_by_role("heading", name="Home", exact=True)).to_be_visible()

    return login


@pytest.fixture
def capture(page, output_path, request):
    def screenshot(name, *controls):
        page.evaluate("() => document.fonts.ready")
        page.evaluate(
            "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
        )
        folder = Path(output_path)
        folder.mkdir(parents=True, exist_ok=True)
        revision = subprocess.check_output(  # noqa: S603, S607 -- fixed Git command in checkout
            [shutil.which("git"), "rev-parse", "HEAD"], text=True
        ).strip()
        dirty = bool(
            subprocess.check_output(  # noqa: S603, S607 -- fixed Git command in checkout
                [shutil.which("git"), "status", "--porcelain"], text=True
            ).strip()
        )
        stem = f"{revision[:12]}-375px-{name}"
        page.screenshot(path=str(folder / f"{stem}.png"), full_page=True, animations="disabled")
        (folder / f"{stem}.json").write_text(
            json.dumps(
                {
                    "revision": revision,
                    "dirty": dirty,
                    "viewport": VIEWPORT,
                    "scenario": request.node.nodeid,
                },
                indent=2,
            )
            + "\n"
        )
        width = page.evaluate("document.documentElement.scrollWidth")
        assert width <= VIEWPORT["width"], f"Horizontal overflow: {width}px at 375px on {page.url}"
        for control in controls:
            expect(control).to_be_visible()
            control.scroll_into_view_if_needed()
            box = control.bounding_box()
            assert box is not None and box["x"] >= 0 and box["x"] + box["width"] <= 376, (
                "Primary control extends beyond the phone viewport"
            )

    return screenshot
