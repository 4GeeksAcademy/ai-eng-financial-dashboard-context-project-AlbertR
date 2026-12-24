from datetime import date

from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.services import (
    filter_movements_by_date,
    validate_date_range,
    validate_year_month,
)
from app.data.mock import generate_mock_movements


@pytest.fixture
def client() -> TestClient:
    """Provide a fresh API client per test."""
    return TestClient(app)


@pytest.fixture
def mock_movements() -> list[object]:
    """Provide deterministic mock movements (seed=42)."""
    return generate_mock_movements(seed=42)


def test_generate_mock_movements_returns_full_year_sorted_data(mock_movements):
    movements = mock_movements

    assert len(movements) == 360
    assert movements == sorted(movements, key=lambda item: item.create_date)


def test_filter_movements_by_date_includes_range_edges(mock_movements):
    movements = mock_movements
    target_date = movements[0].create_date

    filtered = filter_movements_by_date(movements, target_date, target_date)

    assert filtered
    assert all(movement.create_date == target_date for movement in filtered)


def test_health_endpoint_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics_endpoint_respects_date_filters(client):
    base_response = client.get("/api/metrics")
    assert base_response.status_code == 200
    first_date = base_response.json()[0]["create_date"]

    response = client.get(
        "/api/metrics",
        params={"start_date": first_date, "end_date": first_date},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload
    assert all(item["create_date"] == first_date for item in payload)


def test_b2b_endpoint_only_returns_b2b_records(client):
    response = client.get("/api/metrics/b2b")

    assert response.status_code == 200
    payload = response.json()
    assert payload
    assert all(item["business_type"] == "B2B" for item in payload)
    assert payload == sorted(payload, key=lambda item: item["create_date"])


def test_b2c_endpoint_only_returns_b2c_records(client):
    response = client.get("/api/metrics/b2c")

    assert response.status_code == 200
    payload = response.json()
    assert payload
    assert all(item["business_type"] == "B2C" for item in payload)
    assert payload == sorted(payload, key=lambda item: item["create_date"])


def test_metrics_endpoint_filters_by_category(client):
    response = client.get("/api/metrics", params={"category": "sales"})

    assert response.status_code == 200
    payload = response.json()
    assert payload
    assert all(item["category"] == "sales" for item in payload)


def test_metrics_endpoint_filters_by_operation_type(client):
    response = client.get("/api/metrics", params={"operation_type": "income"})

    assert response.status_code == 200
    payload = response.json()
    assert payload
    assert all(item["operation_type"] == "income" for item in payload)


def test_b2b_endpoint_combines_new_filters(client):
    response = client.get(
        "/api/metrics/b2b",
        params={"operation_type": "outcome", "category": "suppliers"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload
    assert all(item["business_type"] == "B2B" for item in payload)
    assert all(item["operation_type"] == "outcome" for item in payload)
    assert all(item["category"] == "suppliers" for item in payload)


def test_metrics_facets_returns_filter_options_and_date_range(client):
    response = client.get("/api/metrics/facets")

    assert response.status_code == 200
    payload = response.json()
    assert sorted(payload["operation_types"]) == ["income", "outcome"]
    assert payload["business_types"] == ["B2B", "B2C"]
    assert payload["categories"] == [
        "administrative",
        "operational",
        "others",
        "sales",
        "suppliers",
    ]
    assert payload["min_date"] <= payload["max_date"]


def test_metrics_summary_by_month_returns_balances(client):
    response = client.get("/api/metrics/summary", params={"group_by": "month"})

    assert response.status_code == 200
    payload = response.json()
    assert payload
    first = payload[0]
    assert set(first.keys()) == {"period", "income", "outcome", "net"}
    assert all(item["income"] >= 0 for item in payload)
    assert all(item["outcome"] >= 0 for item in payload)


def test_metrics_summary_by_week_honors_business_type_filter(client):
    response = client.get(
        "/api/metrics/summary",
        params={"group_by": "week", "business_type": "B2C"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload


def test_top_categories_returns_limited_sorted_categories(client):
    response = client.get(
        "/api/metrics/categories/top",
        params={"operation_type": "outcome", "limit": 3},
    )

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 3
    assert payload[0]["total_amount"] >= payload[1]["total_amount"]
    assert all(item["operation_type"] == "outcome" for item in payload)


def test_metrics_comparison_returns_delta_fields(client):
    response = client.get(
        "/api/metrics/comparison",
        params={"start_date": "2025-03-01", "end_date": "2025-03-31"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {
        "current_period",
        "previous_period",
        "delta_abs",
        "delta_pct",
    }


def test_metrics_alerts_returns_anomaly_candidates(client):
    response = client.get(
        "/api/metrics/alerts",
        params={"threshold": 0.2, "group_by": "month"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload, list)
    if payload:
        first = payload[0]
        assert set(first.keys()) == {
            "period",
            "outcome_total",
            "baseline_average",
            "increase_ratio",
        }




# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("start_d, end_d", [
    (date(2025, 6, 1), date(2025, 3, 1)),   # start after end
    (date(2026, 1, 1), date(2024, 12, 31)),  # different year, inverted
])
def test_validate_date_range_rejects_invalid_order(start_d, end_d):
    error = validate_date_range(start_d, end_d)
    assert error is not None
    assert "start_date" in error and "end_date" in error


@pytest.mark.parametrize("start_d, end_d", [
    (None, None),
    (date(2025, 1, 1), None),
    (None, date(2025, 12, 31)),
])
def test_validate_date_range_accepts_none(start_d, end_d):
    assert validate_date_range(start_d, end_d) is None


@pytest.mark.parametrize("start_d, end_d", [
    (date(2025, 1, 1), date(2025, 12, 31)),
    (date(2025, 6, 15), date(2025, 6, 15)),  # same day
])
def test_validate_date_range_accepts_valid(start_d, end_d):
    assert validate_date_range(start_d, end_d) is None


@pytest.mark.parametrize("value", [
    "2025-01", "2024-12", "2026-03",
])
def test_validate_year_month_accepts_valid(value):
    assert validate_year_month(value) is None


@pytest.mark.parametrize("value", [
    "2025-13", "2025-00", "2025-1", "20251", "abc", "", "2025 01",
])
def test_validate_year_month_rejects_invalid(value):
    error = validate_year_month(value)
    assert error is not None, f"Expected error for '{value}'"


@pytest.mark.parametrize("endpoint", ["/api/metrics", "/api/metrics/comparison"])
def test_endpoint_returns_422_for_invalid_date_range(client, endpoint):
    response = client.get(
        endpoint,
        params={"start_date": "2025-06-01", "end_date": "2025-03-01"},
    )
    assert response.status_code == 422
