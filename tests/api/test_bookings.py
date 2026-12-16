import pytest
from jsonschema import validate

from tests.conftest import load_json

BOOKING_SCHEMA = load_json("booking_schema.json")
BOOKINGS = load_json("bookings.json")

pytestmark = [pytest.mark.api, pytest.mark.flaky(reruns=2, reruns_delay=2)]


@pytest.mark.smoke
def test_health_check(api):
    assert api.ping().status_code == 201


@pytest.mark.smoke
def test_auth_returns_token(api):
    response = api.create_token()
    assert response.status_code == 200
    assert isinstance(response.json().get("token"), str) and response.json()["token"]


def test_auth_with_bad_credentials_is_rejected(api):
    response = api.create_token(password="not-the-password")
    assert response.status_code == 200          # this API reports failure in the body
    assert response.json() == {"reason": "Bad credentials"}


@pytest.mark.regression
@pytest.mark.parametrize("payload", BOOKINGS, ids=lambda p: p["firstname"])
def test_create_booking_round_trip(auth_api, payload):
    created = auth_api.create_booking(payload)
    assert created.status_code == 200
    body = created.json()
    assert isinstance(body["bookingid"], int)
    assert body["booking"] == payload

    fetched = auth_api.get_booking(body["bookingid"])
    assert fetched.status_code == 200
    validate(instance=fetched.json(), schema=BOOKING_SCHEMA)
    assert fetched.json() == payload

    auth_api.delete_booking(body["bookingid"])


@pytest.mark.regression
def test_full_update(auth_api, new_booking):
    booking_id, payload = new_booking
    updated = {**payload, "firstname": "Updated", "totalprice": 7777}

    response = auth_api.update_booking(booking_id, updated)
    assert response.status_code == 200
    assert auth_api.get_booking(booking_id).json() == updated


@pytest.mark.regression
def test_partial_update_changes_only_given_fields(auth_api, new_booking):
    booking_id, payload = new_booking

    response = auth_api.patch_booking(booking_id, {"additionalneeds": "Airport pickup"})
    assert response.status_code == 200

    after = auth_api.get_booking(booking_id).json()
    assert after["additionalneeds"] == "Airport pickup"
    assert {k: v for k, v in after.items() if k != "additionalneeds"} == \
           {k: v for k, v in payload.items() if k != "additionalneeds"}


@pytest.mark.regression
def test_delete_then_get_returns_404(auth_api):
    booking_id = auth_api.create_booking(BOOKINGS[0]).json()["bookingid"]

    assert auth_api.delete_booking(booking_id).status_code == 201
    assert auth_api.get_booking(booking_id).status_code == 404


@pytest.mark.regression
def test_delete_without_token_is_forbidden(api, new_booking):
    booking_id, _ = new_booking
    assert api.delete_booking(booking_id, authenticated=False).status_code == 403


@pytest.mark.regression
def test_filter_by_name_returns_created_booking(api, new_booking):
    booking_id, payload = new_booking
    response = api.list_bookings(firstname=payload["firstname"], lastname=payload["lastname"])
    assert response.status_code == 200
    assert booking_id in [b["bookingid"] for b in response.json()]


@pytest.mark.regression
def test_get_unknown_booking_returns_404(api):
    assert api.get_booking(999999999).status_code == 404


@pytest.mark.regression
def test_response_time_is_acceptable(api):
    response = api.list_bookings()
    assert response.status_code == 200
    assert response.elapsed.total_seconds() < 3, f"slow response: {response.elapsed}"
