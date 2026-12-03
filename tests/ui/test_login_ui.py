import pytest
from playwright.sync_api import expect

from pages.login_page import LoginPage
from pages.reports_page import ReportsPage
from tests.data.users import ROLES, USERS

pytestmark = pytest.mark.ui


@pytest.mark.smoke
@pytest.mark.parametrize("role", ROLES)
def test_valid_login_lands_on_reports_page(page, role):
    user = USERS[role]
    login_page = LoginPage(page).open()

    login_page.login(user["username"], user["password"])

    reports = ReportsPage(page)
    expect(page).to_have_url("/reports")
    expect(reports.current_user).to_have_text(f"{user['name']} ({role})")


def test_wrong_password_shows_error_and_stays_on_login(page):
    login_page = LoginPage(page).open()

    login_page.login("analyst", "wrong-password")

    expect(login_page.error_message).to_have_text("Invalid username or password.")
    expect(page).to_have_url("/login")


def test_logout_returns_to_login_page(login_as):
    reports = login_as("analyst")

    reports.logout()

    expect(reports.page).to_have_url("/login")


def test_signed_out_user_is_redirected_to_login(page):
    ReportsPage(page).open()

    expect(page).to_have_url("/login")
