"""Test accounts. Kept separate from the app code on purpose: tests describe
what the app SHOULD do, so they never import the app's own data."""

USERS = {
    "admin": {"username": "admin", "password": "admin123", "name": "Ada Admin"},
    "analyst": {"username": "analyst", "password": "analyst123", "name": "Ana Analyst"},
    "viewer": {"username": "viewer", "password": "viewer123", "name": "Vic Viewer"},
}

ROLES = list(USERS)

# Seeded reports the tests rely on
PUBLIC_REPORT = {"id": 1, "title": "Q3 Revenue Summary", "owner": "admin"}
RESTRICTED_REPORT = {"id": 2, "title": "Payroll Audit 2026", "owner": "admin"}
ANALYST_REPORT = {"id": 3, "title": "Weekly Ops Metrics", "owner": "analyst"}
