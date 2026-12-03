# RBAC Test Automation Framework

![tests](https://github.com/priyadharsanjayaseelan/rbac-test-automation/actions/workflows/tests.yml/badge.svg)

An end-to-end test automation framework in **Python + Playwright + pytest** for a role-based web portal. It covers the UI, the REST API, and access control, runs in **GitHub Actions** on Chromium and Firefox, and includes a CI check showing that the suite **catches seeded bugs**. Passing tests alone don't prove that.

## What's inside

| Layer | Tools | What it covers |
|---|---|---|
| UI tests (23) | Playwright, Page Object Model | Login/logout, create/delete flows, form validation, role-based UI rendering, direct-URL access |
| API tests (55) | requests, pytest | Token auth, CRUD, input validation and boundary values, restricted-data visibility |
| RBAC matrix (27 of the API tests) | `pytest.mark.parametrize` | Every role × action pair checked against an expected HTTP status, defined as data |
| CI | GitHub Actions | Cross-browser matrix, HTML report, traces + screenshots on failure, seeded-bug detection job |

**78 tests total, about 10 seconds locally.**

## The app under test

`app/portal.py` is a small Flask "Report Portal" bundled with the repo so the suite is self-contained and never flaky because of a third-party demo site going down.

- **Roles:** `admin` (everything), `analyst` (create, edit own), `viewer` (read only)
- **Rule that matters most:** restricted reports must only ever be visible to admins
- **UI:** server-rendered pages with `data-testid` attributes for stable selectors
- **API:** `/api/login`, `/api/reports` (GET/POST), `/api/reports/<id>` (GET/PATCH/DELETE)
- **Test hook:** `POST /api/test/reset` restores seed data before every test (only enabled in test mode)

| User | Password | Role |
|---|---|---|
| admin | admin123 | admin |
| analyst | analyst123 | analyst |
| viewer | viewer123 | viewer |

## Seeded bugs: proving the tests work

Starting the app with `--inject-bugs` switches on three realistic defects. The `bug-detection` CI job runs the suite against that build and then `scripts/check_bug_detection.py` fails the pipeline if any bug goes uncaught.

| ID | Defect | Type | Caught by |
|---|---|---|---|
| BUG-1 | A PATCH that only changes the `restricted` flag skips permission checks, so any user can expose a restricted report | Security / privilege escalation | 5 API tests (RBAC matrix + dedicated escalation tests) |
| BUG-2 | Whitespace-only titles are accepted | Input validation | 1 API test, 1 UI test |
| BUG-3 | "New report" button is shown to viewers | UI access control | 1 UI test |

Current result: **3/3 seeded bugs caught, 0 unrelated failures.**

## Project structure

```
app/                     # system under test (Flask)
pages/                   # Page Object Model: one class per page
  base_page.py
  login_page.py
  reports_page.py
  report_form_page.py
utils/api_client.py      # requests wrapper used by API tests
tests/
  data/users.py          # test accounts + seeded report IDs
  data/permissions.py    # RBAC matrix (the access-control spec as data)
  api/                   # auth, reports CRUD/validation, RBAC matrix
  ui/                    # login, report flows, role-based UI checks
conftest.py              # fixtures: local server, data reset, logged-in clients/pages
scripts/check_bug_detection.py
.github/workflows/tests.yml
```

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium

pytest                                   # everything (starts the app for you)
pytest -m smoke                          # 8 critical-path tests
pytest -m api                            # API only, no browser
pytest tests/ui --headed --slowmo 500    # watch the browser
pytest --html=reports/report.html --self-contained-html

# Prove the suite catches bugs
pytest --inject-bugs --junitxml=reports/junit-buggy.xml
python scripts/check_bug_detection.py reports/junit-buggy.xml
```

Want to click around the app yourself? `python -m app.portal`, then open http://127.0.0.1:5000

## Design choices

- **Test isolation:** every test starts from the same seed data (autouse `reset_data` fixture), so tests can run in any order.
- **No sleeps:** Playwright's auto-waiting and `expect()` assertions handle timing.
- **Stable selectors:** `data-testid` attributes instead of CSS classes or XPath.
- **Spec as data:** access rules live in `tests/data/permissions.py`, so a new rule is a one-line change.
- **Hidden ≠ secure:** UI tests check that buttons are hidden *and* that the server returns 403 on direct navigation.
- **Debuggable failures:** CI keeps a Playwright trace (`trace.zip`, open with `playwright show-trace`) and a screenshot for every failed UI test.
