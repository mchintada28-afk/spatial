"""Contract tests for Spatial HTTP endpoints and Lambda entry point (SP-W2-006)."""

from unittest.mock import patch

import pytest

import app as spatial_app
import lambda_function


@pytest.fixture
def client():
    spatial_app.app.config["TESTING"] = True
    with spatial_app.app.test_client() as test_client:
        yield test_client


def test_update_volunteer_location_contract_success(client):
    with patch("app.process_location_data", return_value={"user_id": "u1", "latitude": 37.3, "longitude": -121.9}):
        resp = client.post(
            "/updateVolunteerLocation",
            json={"user_id": "u1", "latitude": 37.3, "longitude": -121.9},
        )
    assert resp.status_code == 200
    body = resp.get_json()
    assert "message" in body
    assert "data" in body
    assert body["data"]["user_id"] == "u1"


def test_update_volunteer_location_contract_validation_error(client):
    resp = client.post("/updateVolunteerLocation", json={"latitude": 37.3, "longitude": -121.9})
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_update_volunteer_location_contract_server_error(client):
    with patch("app.process_location_data", side_effect=RuntimeError("db down")):
        resp = client.post(
            "/updateVolunteerLocation",
            json={"user_id": "u1", "latitude": 37.3, "longitude": -121.9},
        )
    assert resp.status_code == 500
    assert "error" in resp.get_json()


def test_find_nearby_volunteers_contract_success(client):
    with patch("app.find_nearest_volunteers_postgis", return_value=[{"user_id": "v1", "distance_km": 1.2}]):
        resp = client.post(
            "/findNearbyVolunteers",
            json={"latitude": 37.3, "longitude": -121.9, "radius": 10, "unit": "km", "limit": 5},
        )
    assert resp.status_code == 200
    body = resp.get_json()
    assert "volunteers" in body
    assert isinstance(body["volunteers"], list)


def test_find_nearby_volunteers_contract_calamity(client):
    with patch("app.find_nearest_volunteers_postgis", return_value=[]):
        resp = client.post(
            "/findNearbyVolunteers",
            json={"latitude": 37.3, "longitude": -121.9, "is_calamity": True},
        )
    assert resp.status_code == 200
    assert "volunteers" in resp.get_json()


def test_find_nearby_volunteers_contract_invalid_unit(client):
    resp = client.post(
        "/findNearbyVolunteers",
        json={"latitude": 37.3, "longitude": -121.9, "unit": "meters"},
    )
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_get_volunteer_location_contract_success(client):
    with patch("app.get_latest_location_from_db", return_value={"user_id": "u1", "latitude": 37.3, "longitude": -121.9}):
        resp = client.get("/getVolunteerLocation?user_id=u1")
    assert resp.status_code == 200
    assert resp.get_json()["user_id"] == "u1"


def test_get_volunteer_location_contract_missing_user_id(client):
    resp = client.get("/getVolunteerLocation")
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_get_volunteer_location_contract_not_found(client):
    with patch("app.get_latest_location_from_db", return_value=None):
        resp = client.get("/getVolunteerLocation?user_id=missing")
    assert resp.status_code == 404
    assert "error" in resp.get_json()


@pytest.mark.parametrize(
    "raw_path,expected_path",
    [
        ("/v1/spatial/getVolunteerLocation", "/getVolunteerLocation"),
        ("/dev/spatial/v0.0.1/findNearbyVolunteers", "/findNearbyVolunteers"),
    ],
)
def test_lambda_handler_strips_base_path(raw_path, expected_path):
    event = {"path": raw_path, "httpMethod": "GET"}
    with patch("lambda_function.serverless_wsgi.handle_request", return_value={"statusCode": 200, "headers": {}}) as mock_wsgi:
        resp = lambda_function.lambda_handler(event, None)
    assert event["path"] == expected_path
    assert mock_wsgi.called
    assert resp["headers"]["Access-Control-Allow-Origin"] == "*"
