import pytest
from playwright.sync_api import expect

from pages.report_form_page import ReportFormPage
from tests.data.users import PUBLIC_REPORT, RESTRICTED_REPORT

pytestmark = pytest.mark.ui


@pytest.mark.smoke
def test_analyst_creates_report_end_to_end(login_as):
    reports = login_as("analyst")

    reports.start_new_report()
    ReportFormPage(reports.page).create_report("Holiday Staffing Plan", status="published")

    expect(reports.flash_message).to_have_text('Report "Holiday Staffing Plan" created.')
    row = reports.row("Holiday Staffing Plan")
    expect(row).to_have_count(1)
    expect(row.get_by_test_id("report-status")).to_have_text("published")


@pytest.mark.parametrize("bad_title", ["", "   "], ids=["empty", "whitespace"])
def test_blank_title_shows_validation_error(login_as, bad_title):
    reports = login_as("analyst")
    form = ReportFormPage(reports.page).open()

    form.create_report(bad_title)

    expect(form.error_message).to_have_text("Title is required.")
    expect(reports.page).to_have_url("/reports/new")


def test_admin_deletes_report(login_as):
    reports = login_as("admin")

    reports.delete(PUBLIC_REPORT["title"])

    expect(reports.flash_message).to_contain_text("deleted")
    expect(reports.row(PUBLIC_REPORT["title"])).to_have_count(0)


def test_admin_sees_restricted_badge(login_as):
    reports = login_as("admin")

    expect(reports.row(RESTRICTED_REPORT["title"]).get_by_test_id("restricted-badge")).to_be_visible()


def test_admin_can_create_restricted_report(login_as):
    reports = login_as("admin")
    ReportFormPage(reports.page).open().create_report("Board Minutes", restricted=True)

    expect(reports.row("Board Minutes").get_by_test_id("restricted-badge")).to_be_visible()
