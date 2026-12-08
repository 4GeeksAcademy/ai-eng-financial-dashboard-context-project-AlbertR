"""
Mock data generation for financial movements.

Kept separate from domain models and business logic so that tests and
non-mock environments can import models/services without pulling in
random-data concerns.
"""

from __future__ import annotations

import random
from datetime import date

from app.models import (
    FinancialMovement,
    OperationType,
    Category,
    BusinessType,
    OUTCOME_CATEGORIES,
)


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------


def _year_for_month(month: int, today: date) -> int:
    """Determine the year for a given month relative to *today*."""
    if month < today.month:
        return today.year
    return today.year - 1


def _build_movement(
    month: int,
    income_probability: float,
    today: date,
) -> FinancialMovement:
    """Generate a single random FinancialMovement within *month*."""
    operation_type: OperationType = (
        "income" if random.random() < income_probability else "outcome"
    )
    movement_day = random.randint(1, 28)
    movement_date = date(_year_for_month(month, today), month, movement_day)
    business_type: BusinessType = "B2B" if random.random() < 0.55 else "B2C"

    if operation_type == "income":
        category: Category = "sales" if random.random() < 0.9 else "others"
        amount = round(random.uniform(800, 12000), 2)
    else:
        category = random.choice(OUTCOME_CATEGORIES)
        amount = round(random.uniform(500, 9000), 2)

    return FinancialMovement(
        create_date=movement_date,
        amount=amount,
        operation_type=operation_type,
        category=category,
        business_type=business_type,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate_mock_movements(seed: int | None = None) -> list[FinancialMovement]:
    """Generate 360 mock movements (30 per month × 12 months)."""
    if seed is not None:
        random.seed(seed)
    today = date.today()
    movements: list[FinancialMovement] = []
    for month in range(1, 13):
        income_probability = random.uniform(0.45, 0.7)
        for _ in range(30):
            movements.append(_build_movement(month, income_probability, today))
    movements.sort(key=lambda item: item.create_date)
    return movements
