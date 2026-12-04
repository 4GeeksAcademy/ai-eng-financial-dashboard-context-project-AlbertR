from __future__ import annotations

import os as _os
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app._utils import (
    FinancialMovement,
    MetricsFacets,
    MetricsSummaryItem,
    TopCategoryItem,
    MetricsComparison,
    MetricsAlert,
    generate_mock_movements,
    filter_movements,
    filter_movements_by_date,
    ensure_chronological_order,
    build_metrics_facets,
    summarize_movements,
    build_top_categories,
    calculate_net_value,
    detect_outcome_alerts,
    validate_date_range,
    validate_year_month,
)

OperationType = Literal["income", "outcome"]
Category = Literal["suppliers", "sales",
                   "operational", "administrative", "others"]
BusinessType = Literal["B2B", "B2C"]
GroupBy = Literal["day", "week", "month"]

router = APIRouter()


def _get_mock_seed() -> int:
    """Return seed from env var or default to 42."""
    return int(_os.getenv("MOCK_SEED", "42"))


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _validate_dates_or_raise(start_date: date | None, end_date: date | None) -> None:
    """Raise HTTP 422 if the date range is invalid."""
    error = validate_date_range(start_date, end_date)
    if error:
        raise HTTPException(status_code=422, detail=error)


@router.get("/api/metrics", response_model=list[FinancialMovement])
def get_metrics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category: Category | None = Query(default=None),
    operation_type: OperationType | None = Query(default=None),
) -> list[FinancialMovement]:
    _validate_dates_or_raise(start_date, end_date)
    movements = generate_mock_movements(seed=_get_mock_seed())
    filtered = filter_movements(
        movements, start_date, end_date, category, operation_type
    )
    return ensure_chronological_order(filtered)


@router.get("/api/metrics/facets", response_model=MetricsFacets)
def get_metrics_facets() -> MetricsFacets:
    movements = generate_mock_movements(seed=_get_mock_seed())
    return build_metrics_facets(movements)


@router.get("/api/metrics/summary", response_model=list[MetricsSummaryItem])
def get_metrics_summary(
    group_by: GroupBy = Query(default="month"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category: Category | None = Query(default=None),
    operation_type: OperationType | None = Query(default=None),
    business_type: BusinessType | None = Query(default=None),
) -> list[MetricsSummaryItem]:
    _validate_dates_or_raise(start_date, end_date)
    movements = generate_mock_movements(seed=_get_mock_seed())
    if business_type is not None:
        movements = [
            item for item in movements if item.business_type == business_type]
    filtered = filter_movements(
        movements, start_date, end_date, category, operation_type
    )
    return summarize_movements(filtered, group_by)


@router.get("/api/metrics/categories/top", response_model=list[TopCategoryItem])
def get_top_categories(
    operation_type: OperationType = Query(default="outcome"),
    limit: int = Query(default=5, ge=1, le=20),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    business_type: BusinessType | None = Query(default=None),
) -> list[TopCategoryItem]:
    _validate_dates_or_raise(start_date, end_date)
    movements = generate_mock_movements(seed=_get_mock_seed())
    if business_type is not None:
        movements = [
            item for item in movements if item.business_type == business_type]
    filtered = filter_movements(
        movements, start_date, end_date, category=None, operation_type=operation_type
    )
    return build_top_categories(filtered, operation_type, limit)


@router.get("/api/metrics/comparison", response_model=MetricsComparison)
def get_metrics_comparison(
    start_date: date = Query(...),
    end_date: date = Query(...),
    business_type: BusinessType | None = Query(default=None),
) -> MetricsComparison:
    _validate_dates_or_raise(start_date, end_date)
    movements = generate_mock_movements(seed=_get_mock_seed())
    if business_type is not None:
        movements = [
            item for item in movements if item.business_type == business_type]

    current_movements = filter_movements(
        movements, start_date, end_date, category=None, operation_type=None
    )
    current_net = calculate_net_value(current_movements)

    duration = end_date - start_date
    previous_end = start_date - timedelta(days=1)
    previous_start = previous_end - duration
    previous_movements = filter_movements(
        movements, previous_start, previous_end, category=None, operation_type=None
    )
    previous_net = calculate_net_value(previous_movements)

    delta_abs = round(current_net - previous_net, 2)
    delta_pct = None
    if previous_net != 0:
        delta_pct = round((delta_abs / abs(previous_net)) * 100, 2)

    return MetricsComparison(
        current_period=current_net,
        previous_period=previous_net,
        delta_abs=delta_abs,
        delta_pct=delta_pct,
    )


@router.get("/api/metrics/alerts", response_model=list[MetricsAlert])
def get_metrics_alerts(
    threshold: float = Query(default=0.3, ge=0),
    group_by: GroupBy = Query(default="month"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    business_type: BusinessType | None = Query(default=None),
) -> list[MetricsAlert]:
    _validate_dates_or_raise(start_date, end_date)
    movements = generate_mock_movements(seed=_get_mock_seed())
    if business_type is not None:
        movements = [
            item for item in movements if item.business_type == business_type]

    filtered = filter_movements(
        movements, start_date, end_date, category=None, operation_type=None
    )
    summary = summarize_movements(filtered, group_by)
    return detect_outcome_alerts(summary, threshold)


@router.get("/api/metrics/b2b", response_model=list[FinancialMovement])
def get_b2b_metrics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category: Category | None = Query(default=None),
    operation_type: OperationType | None = Query(default=None),
) -> list[FinancialMovement]:
    _validate_dates_or_raise(start_date, end_date)
    movements = [
        movement
        for movement in generate_mock_movements(seed=_get_mock_seed())
        if movement.business_type == "B2B"
    ]
    filtered = filter_movements(
        movements, start_date, end_date, category, operation_type
    )
    return ensure_chronological_order(filtered)


@router.get("/api/metrics/b2c", response_model=list[FinancialMovement])
def get_b2c_metrics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category: Category | None = Query(default=None),
    operation_type: OperationType | None = Query(default=None),
) -> list[FinancialMovement]:
    _validate_dates_or_raise(start_date, end_date)
    movements = [
        movement
        for movement in generate_mock_movements(seed=_get_mock_seed())
        if movement.business_type == "B2C"
    ]
    filtered = filter_movements(
        movements, start_date, end_date, category, operation_type
    )
    return ensure_chronological_order(filtered)
