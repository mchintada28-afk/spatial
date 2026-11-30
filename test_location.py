
import pytest
import requests
from datetime import datetime
from types import SimpleNamespace

import config
import location

from location import (
    find_nearest_volunteers_postgis,
    get_location_by_address,
)
from util import calculate_distance


# ---------------------------------------------------------
# Mock database helpers for nearest-volunteer regression tests
# ---------------------------------------------------------

class MockCursor:
    def __init__(self, rows=None, raise_error=None):
        self.rows = rows or []
        self.raise_error = raise_error
        self.executed_sql = None
        self.executed_params = None
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, sql, params):
        self.executed_sql = sql
        self.executed_params = params

        if self.raise_error:
            raise self.raise_error

    def fetchall(self):
        return self.rows

    def close(self):
        self.closed = True


class MockConnection:
    def __init__(self, cursor):
        self.mock_cursor = cursor
        self.closed = False

    def cursor(self, **kwargs):
        return self.mock_cursor

    def close(self):
        self.closed = True


# ---------------------------------------------------------
# Test 02: Nearest-volunteer PostGIS regression tests
# ---------------------------------------------------------

def test_02_find_nearest_volunteers_postgis(monkeypatch):
    cursor = MockCursor(
        rows=[
            {config.KEY_USER_ID: 101},
            {config.KEY_USER_ID: 102},
        ]
    )
    connection = MockConnection(cursor)

    monkeypatch.setattr(
        location,
        "get_db_connection",
        lambda: connection
    )

    result = find_nearest_volunteers_postgis(
        lat=40.7128,
        lon=-74.0060,
        radius_km=5,
        limit=10
    )

    assert result == [
        {config.KEY_USER_ID: 101},
        {config.KEY_USER_ID: 102},
    ]

    assert cursor.executed_params == (
        -74.0060,
        40.7128,
        -74.0060,
        40.7128,
        5000,
        10,
    )

    assert cursor.executed_sql is not None
    assert connection.closed is True


def test_02_find_nearest_volunteers_returns_empty_list(monkeypatch):
    cursor = MockCursor(rows=[])
    connection = MockConnection(cursor)

    monkeypatch.setattr(
        location,
        "get_db_connection",
        lambda: connection
    )

    result = find_nearest_volunteers_postgis(
        lat=40.7128,
        lon=-74.0060,
        radius_km=5,
        limit=10
    )

    assert result == []
    assert connection.closed is True


def test_02_find_nearest_volunteers_closes_connection_on_error(monkeypatch):
    cursor = MockCursor(
        raise_error=RuntimeError("Simulated database error")
    )
    connection = MockConnection(cursor)

    monkeypatch.setattr(
        location,
        "get_db_connection",
        lambda: connection
    )

    with pytest.raises(RuntimeError, match="Simulated database error"):
        find_nearest_volunteers_postgis(
            lat=40.7128,
            lon=-74.0060,
            radius_km=5,
            limit=10
        )

    assert connection.closed is True


# ---------------------------------------------------------
# Test 06: Distance calculation (preserved)
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "coordinates,expected_distance",
    [
        ((0, 0, 1, 1), 157.2),
        ((0, 0, 0, 0), 0),
        ((90, 0, -90, 0), 20015.1),
    ]
)
def test_06_calculate_distance(coordinates, expected_distance):
    distance = calculate_distance(*coordinates)

    assert abs(distance - expected_distance) < 0.1


# ---------------------------------------------------------
# Test 07: Address lookup using current implementation
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "mock_response,address,expected",
    [
        (
            [{"lat": "51.5074", "lon": "-0.1278"}],
            "London",
            (51.5074, -0.1278),
        ),
        (
            [{"lat": "40.7128", "lon": "-74.0060"}],
            "New York",
            (40.7128, -74.0060),
        ),
        (
            [],
            "NonexistentPlace",
            (None, None),
        ),
        (
            [{}],
            "Berlin",
            (None, None),
        ),
    ]
)
def test_07_get_location_by_address(
    monkeypatch,
    mock_response,
    address,
    expected
):
    def mock_get(*args, **kwargs):
        response = SimpleNamespace(
            json=lambda: mock_response,
            raise_for_status=lambda: None
        )
        return response

    monkeypatch.setattr(location.requests, "get", mock_get)

    result = get_location_by_address(address)

    assert result[:2] == expected

    if expected[0] is not None:
        assert isinstance(result[2], datetime)
    else:
        assert result == (None, None, None)


def test_07_get_location_by_address_handles_request_error(monkeypatch):
    def mock_get(*args, **kwargs):
        raise requests.exceptions.RequestException(
            "Simulated request error"
        )

    monkeypatch.setattr(location.requests, "get", mock_get)

    result = get_location_by_address("Paris")

    assert result == (None, None, None)


# ---------------------------------------------------------
# Test 09: Address lookup integration without IP fallback
# ---------------------------------------------------------

def test_09_get_location_integration_without_ip_fallback(monkeypatch):
    requested_urls = []

    def mock_get(url, **kwargs):
        requested_urls.append(url)

        return SimpleNamespace(
            json=lambda: [],
            raise_for_status=lambda: None
        )

    monkeypatch.setattr(location.requests, "get", mock_get)

    result = get_location_by_address("InvalidAddress")

    assert result == (None, None, None)

    assert len(requested_urls) == 1
    assert "nominatim.openstreetmap.org" in requested_urls[0]


if __name__ == "__main__":
    pytest.main([__file__])
