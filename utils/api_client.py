"""Thin wrapper around `requests` so API tests read like plain English."""

import requests


class ApiClient:
    def __init__(self, base_url, timeout=10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def login(self, username, password):
        """Log in and keep the token for later calls. Returns the raw response."""
        response = self.post("/api/login", json={"username": username, "password": password})
        if response.status_code == 200:
            self.session.headers["Authorization"] = f"Bearer {response.json()['token']}"
        return response

    def set_token(self, token):
        self.session.headers["Authorization"] = f"Bearer {token}"

    def get(self, path, **kwargs):
        return self.session.get(self.base_url + path, timeout=self.timeout, **kwargs)

    def post(self, path, **kwargs):
        return self.session.post(self.base_url + path, timeout=self.timeout, **kwargs)

    def patch(self, path, **kwargs):
        return self.session.patch(self.base_url + path, timeout=self.timeout, **kwargs)

    def delete(self, path, **kwargs):
        return self.session.delete(self.base_url + path, timeout=self.timeout, **kwargs)

    # Convenience helpers for the reports resource
    def list_reports(self):
        return self.get("/api/reports")

    def get_report(self, report_id):
        return self.get(f"/api/reports/{report_id}")

    def create_report(self, **payload):
        return self.post("/api/reports", json=payload)

    def update_report(self, report_id, **payload):
        return self.patch(f"/api/reports/{report_id}", json=payload)

    def delete_report(self, report_id):
        return self.delete(f"/api/reports/{report_id}")
