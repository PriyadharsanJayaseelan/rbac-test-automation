import pytest

from tests.data.users import ROLES, USERS

pytestmark = pytest.mark.api


@pytest.mark.smoke
@pytest.mark.parametrize("role", ROLES)
def test_login_with_valid_credentials_returns_token(api, role):
    user = USERS[role]

    response = api.login(user["username"], user["password"])

    assert response.status_code == 200
    body = response.json()
    assert body["role"] == role
    assert len(body["token"]) >= 16


@pytest.mark.parametrize(
    "username, password",
    [
        ("analyst", "wrong-password"),
        ("nobody", "analyst123"),
        ("", ""),
    ],
    ids=["wrong-password", "unknown-user", "empty-fields"],
)
def test_login_with_bad_credentials_returns_401(api, username, password):
    response = api.login(username, password)

    assert response.status_code == 401
    assert "token" not in response.json()


def test_request_without_token_is_rejected(api):
    response = api.list_reports()

    assert response.status_code == 401


def test_request_with_invalid_token_is_rejected(api):
    api.set_token("not-a-real-token")

    response = api.list_reports()

    assert response.status_code == 401


def test_write_endpoints_require_a_token(api):
    """Every write endpoint must refuse callers who have no token."""
    attempts = [
        api.create_report(title="x"),
        api.update_report(1, title="x"),
        api.delete_report(1),
    ]

    assert [r.status_code for r in attempts] == [401, 401, 401]
