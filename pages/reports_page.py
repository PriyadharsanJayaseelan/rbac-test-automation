from pages.base_page import BasePage


class ReportsPage(BasePage):
    path = "/reports"

    def __init__(self, page):
        super().__init__(page)
        self.heading = page.get_by_role("heading", name="Reports")
        self.new_report_button = page.get_by_test_id("new-report-btn")
        self.rows = page.get_by_test_id("report-row")
        self.delete_buttons = page.get_by_test_id("delete-btn")
        self.restricted_badges = page.get_by_test_id("restricted-badge")

    def row(self, title):
        """The table row whose title matches exactly."""
        return self.rows.filter(has=self.page.get_by_test_id("report-title").get_by_text(title, exact=True))

    def delete(self, title):
        self.row(title).get_by_test_id("delete-btn").click()

    def start_new_report(self):
        self.new_report_button.click()
