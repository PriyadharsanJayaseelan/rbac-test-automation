import pytest

from tests.data.users import ANALYST_REPORT, RESTRICTED_REPORT

pytestmark = pytest.mark.api


# ---------------------------------------------------------------- happy path

@pytest.mark.smoke
def test_create_report_returns_201_with_saved_fields(api_as):
    analyst = api_as("analyst")

    response = analyst.create_report(title="Inventory Forecast", status="published")

    assert response.status_code == 201
    report = response.json()
    assert report["title"] == "Inventory Forecast"
    assert report["status"] == "published"
    assert report["owner"] == "analyst"
    assert report["restricted"] is False


def test_created_report_appears_in_list(api_as):
    analyst = api_as("analyst")
    new_id = analyst.create_report(title="Shift Coverage").json()["id"]

    titles = {r["id"]: r["title"] for r in analyst.list_reports().json()}

    assert titles.get(new_id) == "Shift Coverage"


def test_status_defaults_to_draft_when_not_given(api_as):
    analyst = api_as("analyst")

    response = analyst.create_report(title="Shift Coverage")

    assert response.status_code == 201
    assert response.json()["status"] == "draft"


def test_title_is_trimmed_before_saving(api_as):
    response = api_as("analyst").create_report(title="  Padded Title  ")

    assert response.json()["title"] == "Padded Title"


def test_analyst_can_edit_own_report(api_as):
    response = api_as("analyst").update_report(ANALYST_REPORT["id"], status="published")

    assert response.status_code == 200
    assert response.json()["status"] == "published"


def test_deleted_report_is_gone(api_as):
    admin = api_as("admin")

    assert admin.delete_report(1).status_code == 204
    assert admin.get_report(1).status_code == 404


def test_missing_report_returns_404(api_as):
    assert api_as("admin").get_report(9999).status_code == 404


# ------------------------------------------------------- input validation

@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": ""},
        {"title": "   "},
        {"title": "x" * 101},
        {"title": "Valid", "status": "archived"},
        {"title": 12345},
    ],
    ids=["missing-title", "empty-title", "whitespace-title", "title-101-chars",
         "invalid-status", "non-string-title"],
)
def test_invalid_payload_is_rejected_with_400(api_as, payload):
    response = api_as("analyst").create_report(**payload)

    assert response.status_code == 400
    assert response.json()["error"]


def test_title_at_max_length_is_accepted(api_as):
    """Boundary value: 100 characters is the limit, so exactly 100 must pass."""
    response = api_as("analyst").create_report(title="x" * 100)

    assert response.status_code == 201


def test_title_with_one_character_is_accepted(api_as):
    """Boundary value: 1 character is the minimum, so a 1-character title must pass."""
    analyst = api_as("analyst")

    response = analyst.create_report(title="A")

    assert response.status_code == 201
    assert response.json()["title"] == "A"


# ---------------------------------------------------- restricted data / RBAC

@pytest.mark.rbac
@pytest.mark.parametrize("role", ["analyst", "viewer"])
def test_list_hides_restricted_reports_from_non_admins(api_as, role):
    ids = [r["id"] for r in api_as(role).list_reports().json()]

    assert RESTRICTED_REPORT["id"] not in ids


@pytest.mark.rbac
def test_admin_list_includes_restricted_reports(api_as):
    ids = [r["id"] for r in api_as("admin").list_reports().json()]

    assert RESTRICTED_REPORT["id"] in ids


@pytest.mark.rbac
def test_analyst_cannot_restrict_own_report(api_as):
    """Only admins may change the restricted flag, even on a report you own."""
    response = api_as("analyst").update_report(ANALYST_REPORT["id"], restricted=True)

    assert response.status_code == 403


@pytest.mark.rbac
@pytest.mark.parametrize("role", ["analyst", "viewer"])
def test_restricted_report_stays_hidden_after_metadata_only_update(api_as, role):
    """
    Privilege-escalation check: a non-admin sends a PATCH that touches ONLY the
    `restricted` flag. The request must be refused AND the report must still be
    hidden from them afterwards (verified independently as admin too).
    """
    user = api_as(role)

    patch = user.update_report(RESTRICTED_REPORT["id"], restricted=False)
    after = user.get_report(RESTRICTED_REPORT["id"])
    as_admin = api_as("admin").get_report(RESTRICTED_REPORT["id"]).json()

    assert patch.status_code == 403
    assert after.status_code == 403
    assert as_admin["restricted"] is True