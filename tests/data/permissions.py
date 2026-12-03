"""
The access-control spec, written as data.

Each row says: "when <role> tries <action>, the API should answer <status>".
tests/api/test_rbac_matrix.py turns every row into its own test case, so
adding a new rule is a one-line change here.
"""

from tests.data.users import ANALYST_REPORT, PUBLIC_REPORT, RESTRICTED_REPORT

# action name -> function that performs it with a logged-in ApiClient
ACTIONS = {
    "list_reports": lambda api: api.list_reports(),
    "view_public": lambda api: api.get_report(PUBLIC_REPORT["id"]),
    "view_restricted": lambda api: api.get_report(RESTRICTED_REPORT["id"]),
    "create_report": lambda api: api.create_report(title="Matrix test report"),
    "create_restricted": lambda api: api.create_report(title="Secret report", restricted=True),
    "edit_own_report": lambda api: api.update_report(ANALYST_REPORT["id"], title="Renamed by test"),
    "edit_others_report": lambda api: api.update_report(PUBLIC_REPORT["id"], title="Renamed by test"),
    "unrestrict_report": lambda api: api.update_report(RESTRICTED_REPORT["id"], restricted=False),
    "delete_report": lambda api: api.delete_report(PUBLIC_REPORT["id"]),
}

RBAC_MATRIX = [
    # role       action                expected status
    ("admin",   "list_reports",        200),
    ("analyst", "list_reports",        200),
    ("viewer",  "list_reports",        200),

    ("admin",   "view_public",         200),
    ("analyst", "view_public",         200),
    ("viewer",  "view_public",         200),

    ("admin",   "view_restricted",     200),
    ("analyst", "view_restricted",     403),
    ("viewer",  "view_restricted",     403),

    ("admin",   "create_report",       201),
    ("analyst", "create_report",       201),
    ("viewer",  "create_report",       403),

    ("admin",   "create_restricted",   201),
    ("analyst", "create_restricted",   403),
    ("viewer",  "create_restricted",   403),

    ("admin",   "edit_own_report",     200),   # admins can edit anything
    ("analyst", "edit_own_report",     200),
    ("viewer",  "edit_own_report",     403),

    ("admin",   "edit_others_report",  200),
    ("analyst", "edit_others_report",  403),
    ("viewer",  "edit_others_report",  403),

    ("admin",   "unrestrict_report",   200),
    ("analyst", "unrestrict_report",   403),
    ("viewer",  "unrestrict_report",   403),

    ("admin",   "delete_report",       204),
    ("analyst", "delete_report",       403),
    ("viewer",  "delete_report",       403),
]
