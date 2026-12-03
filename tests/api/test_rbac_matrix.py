"""
Data-driven role-based access control tests.

One test function, many cases: pytest generates a separate test for every row
in RBAC_MATRIX (e.g. test_rbac_matrix[viewer-delete_report-403]).
"""

import pytest

from tests.data.permissions import ACTIONS, RBAC_MATRIX

pytestmark = [pytest.mark.api, pytest.mark.rbac]


@pytest.mark.parametrize(
    "role, action, expected_status",
    RBAC_MATRIX,
    ids=[f"{role}-{action}-{status}" for role, action, status in RBAC_MATRIX],
)
def test_rbac_matrix(api_as, role, action, expected_status):
    client = api_as(role)

    response = ACTIONS[action](client)

    assert response.status_code == expected_status, (
        f"{role} -> {action}: expected {expected_status}, got "
        f"{response.status_code} ({response.text[:200]})"
    )
