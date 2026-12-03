from pages.base_page import BasePage


class ReportFormPage(BasePage):
    path = "/reports/new"

    def __init__(self, page):
        super().__init__(page)
        self.title_input = page.get_by_test_id("title-input")
        self.status_select = page.get_by_test_id("status-select")
        self.restricted_checkbox = page.get_by_test_id("restricted-checkbox")
        self.save_button = page.get_by_test_id("save-button")
        self.error_message = page.get_by_test_id("form-error")

    def create_report(self, title, status="draft", restricted=False):
        self.title_input.fill(title)
        self.status_select.select_option(status)
        if restricted:
            self.restricted_checkbox.check()
        self.save_button.click()
