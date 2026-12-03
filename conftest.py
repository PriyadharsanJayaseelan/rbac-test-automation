"""
Shared pytest fixtures.

- base_url   : starts the Report Portal on a free local port for the test
               session (or uses --base-url / BASE_URL to test a running server).
- reset_data : runs before EVERY test so tests never depend on each other.
- api / api_as : API clients, logged out or logged in as a role.
- login_as   : signs into the web UI as a role and returns the Reports page.
"""

import os
import threading

import pytest
import requests
from werkzeug.serving import make_server

from app.portal import create_app
from pages.login_page import LoginPage
from pages.reports_page import ReportsPage
from tests.data.users import USERS
from utils.api_client import ApiClient


def pytest_addoption(parser):
    parser.addoption(
        "--inject-bugs",
        action="store_true",
        default=False,
        help="Start the portal with its seeded bugs switched on.",
    )


@pytest.fixture(scope="session")
def base_url(pytestconfig):
    """Overrides pytest-playwright's base_url so page.goto('/login') just works."""
    external = pytestconfig.getoption("--base-url") or os.environ.get("BASE_URL")
    if external:
        yield external.rstrip("/")
        return

    app = create_app(inject_bugs=pytestconfig.getoption("--inject-bugs"), test_mode=True)
    server = make_server("127.0.0.1", 0, app, threaded=True)  # port 0 = pick a free port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    requests.get(f"{url}/health", timeout=5).raise_for_status()
    yield url
    server.shutdown()


@pytest.fixture(autouse=True)
def reset_data(base_url):
    """Put the portal back to its seed data before each test."""
    response = requests.post(f"{base_url}/api/test/reset", timeout=5)
    assert response.status_code == 204, "Server must run in test mode (APP_TEST_MODE=1)"


@pytest.fixture
def api(base_url):
    """An API client that is NOT logged in."""
    return ApiClient(base_url)


@pytest.fixture
def api_as(base_url):
    """Factory: api_as('viewer') returns a client logged in as that role."""

    def _login(role):
        client = ApiClient(base_url)
        user = USERS[role]
        response = client.login(user["username"], user["password"])
        assert response.status_code == 200, f"Could not log in as {role}: {response.text}"
        return client

    return _login


@pytest.fixture
def login_as(page):
    """Factory: login_as('analyst') signs in through the UI and returns ReportsPage."""

    def _login(role):
        user = USERS[role]
        login_page = LoginPage(page).open()
        login_page.login(user["username"], user["password"])
        reports = ReportsPage(page)
        reports.heading.wait_for()
        return reports

    return _login
