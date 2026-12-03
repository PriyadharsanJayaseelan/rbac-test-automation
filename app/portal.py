"""
Report Portal - the "system under test" for this framework.

A small Flask app with three roles (admin, analyst, viewer), a web UI and a
JSON API. Restricted reports must only ever be visible to admins.

Run it on its own:   python -m app.portal            (http://127.0.0.1:5000)
Run the buggy build: APP_INJECT_BUGS=1 python -m app.portal

When `inject_bugs=True`, three realistic defects are switched on so you can
prove the test suite actually catches bugs (see README, "Seeded bugs").
"""

import os
import secrets
from copy import deepcopy
from functools import wraps

from flask import (
    Flask, abort, flash, g, jsonify, redirect, render_template, request,
    session, url_for,
)

SEED_USERS = {
    "admin": {"password": "admin123", "role": "admin", "name": "Ada Admin"},
    "analyst": {"password": "analyst123", "role": "analyst", "name": "Ana Analyst"},
    "viewer": {"password": "viewer123", "role": "viewer", "name": "Vic Viewer"},
}

SEED_REPORTS = [
    {"id": 1, "title": "Q3 Revenue Summary", "owner": "admin", "status": "published", "restricted": False},
    {"id": 2, "title": "Payroll Audit 2026", "owner": "admin", "status": "draft", "restricted": True},
    {"id": 3, "title": "Weekly Ops Metrics", "owner": "analyst", "status": "draft", "restricted": False},
]

VALID_STATUSES = {"draft", "published"}
MAX_TITLE_LENGTH = 100


class Store:
    """In-memory data store. reset() puts it back to the seed data."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.users = deepcopy(SEED_USERS)
        self.reports = {r["id"]: deepcopy(r) for r in SEED_REPORTS}
        self.next_id = max(self.reports) + 1
        self.tokens = {}  # API token -> username


# ---------------------------------------------------------------------------
# Permission rules (shared by the UI and the API)
# ---------------------------------------------------------------------------

def can_view(user, report):
    return user["role"] == "admin" or not report["restricted"]


def can_create(user):
    return user["role"] in ("admin", "analyst")


def can_edit(user, report):
    if user["role"] == "admin":
        return True
    return user["role"] == "analyst" and report["owner"] == user["username"] and not report["restricted"]


def can_delete(user):
    return user["role"] == "admin"


def can_set_restricted(user):
    return user["role"] == "admin"


def create_app(inject_bugs=False, test_mode=False):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("APP_SECRET_KEY", secrets.token_hex(16))
    app.config["INJECT_BUGS"] = inject_bugs
    app.config["TEST_MODE"] = test_mode
    store = Store()
    app.store = store

    def validate_report(data, partial=False):
        """Return an error message, or None if the payload is valid."""
        if not partial or "title" in data:
            title = data.get("title")
            if not isinstance(title, str):
                return "Title is required."
            # BUG-2 (seeded): the buggy build forgets to strip whitespace,
            # so a title of "   " is accepted.
            checked = title if inject_bugs else title.strip()
            if not checked:
                return "Title is required."
            if len(title) > MAX_TITLE_LENGTH:
                return f"Title must be {MAX_TITLE_LENGTH} characters or fewer."
        if "status" in data and data["status"] not in VALID_STATUSES:
            return "Status must be 'draft' or 'published'."
        if "restricted" in data and not isinstance(data["restricted"], bool):
            return "Restricted must be true or false."
        return None

    def user_record(username):
        record = store.users.get(username)
        if record is None:
            return None
        return {"username": username, **record}

    # ------------------------------------------------------------------
    # Health + test helpers
    # ------------------------------------------------------------------

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.post("/api/test/reset")
    def reset_data():
        # Only available when the app runs in test mode, never in "production".
        if not app.config["TEST_MODE"]:
            abort(404)
        store.reset()
        return "", 204

    # ------------------------------------------------------------------
    # JSON API (token auth)
    # ------------------------------------------------------------------

    def api_error(status, message):
        return jsonify(error=message), status

    def require_token(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            token = header.removeprefix("Bearer ").strip() if header.startswith("Bearer ") else ""
            username = store.tokens.get(token)
            if not username:
                return api_error(401, "Missing or invalid token.")
            g.user = user_record(username)
            return view(*args, **kwargs)
        return wrapper

    @app.post("/api/login")
    def api_login():
        data = request.get_json(silent=True) or {}
        user = user_record(data.get("username", ""))
        if not user or user["password"] != data.get("password"):
            return api_error(401, "Invalid username or password.")
        token = secrets.token_hex(16)
        store.tokens[token] = user["username"]
        return jsonify(token=token, role=user["role"])

    @app.get("/api/reports")
    @require_token
    def api_list_reports():
        visible = [r for r in store.reports.values() if can_view(g.user, r)]
        return jsonify(visible)

    @app.get("/api/reports/<int:report_id>")
    @require_token
    def api_get_report(report_id):
        report = store.reports.get(report_id)
        if report is None:
            return api_error(404, "Report not found.")
        if not can_view(g.user, report):
            return api_error(403, "You do not have access to this report.")
        return jsonify(report)

    @app.post("/api/reports")
    @require_token
    def api_create_report():
        if not can_create(g.user):
            return api_error(403, "Your role cannot create reports.")
        data = request.get_json(silent=True) or {}
        error = validate_report(data)
        if error:
            return api_error(400, error)
        if data.get("restricted") and not can_set_restricted(g.user):
            return api_error(403, "Only admins can create restricted reports.")
        report = {
            "id": store.next_id,
            "title": data["title"].strip(),
            "owner": g.user["username"],
            "status": data.get("status", "draft"),
            "restricted": bool(data.get("restricted", False)),
        }
        store.reports[report["id"]] = report
        store.next_id += 1
        return jsonify(report), 201

    @app.patch("/api/reports/<int:report_id>")
    @require_token
    def api_update_report(report_id):
        report = store.reports.get(report_id)
        if report is None:
            return api_error(404, "Report not found.")
        data = request.get_json(silent=True) or {}
        error = validate_report(data, partial=True)
        if error:
            return api_error(400, error)

        # BUG-1 (seeded): the buggy build treats a "metadata only" update
        # (just the restricted flag) as harmless and skips every permission
        # check. Any signed-in user can un-restrict a report and expose it.
        metadata_only = set(data) <= {"restricted"}
        skip_auth = inject_bugs and metadata_only

        if not skip_auth:
            if not can_view(g.user, report) or not can_edit(g.user, report):
                return api_error(403, "You cannot edit this report.")
            if "restricted" in data and not can_set_restricted(g.user):
                return api_error(403, "Only admins can change the restricted flag.")

        for field in ("title", "status", "restricted"):
            if field in data:
                report[field] = data[field].strip() if field == "title" else data[field]
        return jsonify(report)

    @app.delete("/api/reports/<int:report_id>")
    @require_token
    def api_delete_report(report_id):
        if report_id not in store.reports:
            return api_error(404, "Report not found.")
        if not can_delete(g.user):
            return api_error(403, "Only admins can delete reports.")
        del store.reports[report_id]
        return "", 204

    # ------------------------------------------------------------------
    # Web UI (session cookie auth)
    # ------------------------------------------------------------------

    def login_required(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = user_record(session.get("username", ""))
            if user is None:
                return redirect(url_for("login_page"))
            g.user = user
            return view(*args, **kwargs)
        return wrapper

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403, message="You don't have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.get("/")
    def home():
        return redirect(url_for("reports_page"))

    @app.route("/login", methods=["GET", "POST"])
    def login_page():
        error = None
        if request.method == "POST":
            user = user_record(request.form.get("username", ""))
            if user and user["password"] == request.form.get("password"):
                session.clear()
                session["username"] = user["username"]
                return redirect(url_for("reports_page"))
            error = "Invalid username or password."
        return render_template("login.html", error=error), (401 if error else 200)

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login_page"))

    @app.get("/reports")
    @login_required
    def reports_page():
        visible = [r for r in store.reports.values() if can_view(g.user, r)]
        # BUG-3 (seeded): the buggy build shows the "New report" button to
        # every role, including viewers who are not allowed to create.
        show_new_button = True if inject_bugs else can_create(g.user)
        return render_template(
            "reports.html",
            user=g.user,
            reports=visible,
            show_new_button=show_new_button,
            show_delete=can_delete(g.user),
        )

    @app.route("/reports/new", methods=["GET", "POST"])
    @login_required
    def new_report_page():
        if not can_create(g.user):
            abort(403)
        error = None
        form = {"title": "", "status": "draft", "restricted": False}
        if request.method == "POST":
            form = {
                "title": request.form.get("title", ""),
                "status": request.form.get("status", "draft"),
                "restricted": request.form.get("restricted") == "on",
            }
            error = validate_report(form)
            if not error and form["restricted"] and not can_set_restricted(g.user):
                error = "Only admins can create restricted reports."
            if not error:
                report = {
                    "id": store.next_id,
                    "title": form["title"].strip(),
                    "owner": g.user["username"],
                    "status": form["status"],
                    "restricted": form["restricted"],
                }
                store.reports[report["id"]] = report
                store.next_id += 1
                flash(f'Report "{report["title"]}" created.')
                return redirect(url_for("reports_page"))
        return render_template(
            "report_form.html",
            user=g.user,
            form=form,
            error=error,
            can_restrict=can_set_restricted(g.user),
        ), (400 if error else 200)

    @app.get("/reports/<int:report_id>")
    @login_required
    def report_detail_page(report_id):
        report = store.reports.get(report_id)
        if report is None:
            abort(404)
        if not can_view(g.user, report):
            abort(403)
        return render_template("report_detail.html", user=g.user, report=report)

    @app.post("/reports/<int:report_id>/delete")
    @login_required
    def delete_report_page(report_id):
        if not can_delete(g.user):
            abort(403)
        report = store.reports.pop(report_id, None)
        if report is None:
            abort(404)
        flash(f'Report "{report["title"]}" deleted.')
        return redirect(url_for("reports_page"))

    return app


if __name__ == "__main__":
    create_app(
        inject_bugs=os.environ.get("APP_INJECT_BUGS") == "1",
        test_mode=os.environ.get("APP_TEST_MODE", "1") == "1",
    ).run(port=int(os.environ.get("PORT", 5000)))
