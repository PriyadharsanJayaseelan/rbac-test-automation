"""
UI-level access checks. Hiding a button is NOT security on its own, so the
last tests here also confirm the server blocks direct navigation.
"""

import pytest
from playwright.sync_api import expect

from pages.report_form_page import ReportFormPage
from tests.data.users import RESTRICTED_REPORT

pytestmark = [pytest.mark.ui, pytest.mark.rbac]


@pytest.mark.parametrize(
    "role, should_see",
    [("admin", True), ("analyst", True), ("viewer", False)],
)
def test_new_report_button_visibility(login_as, role, should_see):
    reports = login_as(role)

    if should_see:
        expect(reports.new_report_button).to_be_visible()
    else:
        expect(reports.new_report_button).to_have_count(0)


@pytest.mark.parametrize(
    "role, should_see",
    [("admin", True), ("analyst", False), ("viewer", False)],
)
def test_delete_buttons_only_shown_to_admin(login_as, role, should_see):
    reports = login_as(role)

    if should_see:
        expect(reports.delete_buttons.first).to_be_visible()
    else:
        expect(reports.delete_buttons).to_have_count(0)


@pytest.mark.parametrize("role", ["analyst", "viewer"])
def test_restricted_report_not_listed_for_non_admin(login_as, role):
    reports = login_as(role)

    expect(reports.rows.first).to_be_visible()  # page has rendered its rows
    expect(reports.row(RESTRICTED_REPORT["title"])).to_have_count(0)
    expect(reports.restricted_badges).to_have_count(0)


@pytest.mark.parametrize("role", ["analyst", "viewer"])
def test_direct_url_to_restricted_report_is_forbidden(login_as, role):
    reports = login_as(role)

    response = reports.page.goto(f"/reports/{RESTRICTED_REPORT['id']}")

    assert response.status == 403
    expect(reports.error_code).to_have_text("403")


def test_viewer_cannot_open_new_report_form_by_url(login_as):
    reports = login_as("viewer")

    response = reports.page.goto(ReportFormPage.path)

    assert response.status == 403
    expect(ReportFormPage(reports.page).title_input).to_have_count(0)
