"""Shared pieces every page object needs."""

from playwright.sync_api import Page


class BasePage:
    path = "/"

    def __init__(self, page: Page):
        self.page = page
        self.current_user = page.get_by_test_id("current-user")
        self.flash_message = page.get_by_test_id("flash")
        self.logout_link = page.get_by_test_id("logout-link")
        self.error_code = page.get_by_test_id("error-code")

    def open(self):
        # base_url is set on the browser context, so a relative path is enough
        self.page.goto(self.path)
        return self

    def logout(self):
        self.logout_link.click()
