# Backend Conventions — Financial Metrics API

## Nombre
**backend-conventions.md**

## Alcance
Reglas de arquitectura, estructura de módulos, diseño de API, validación y manejo de errores para el backend FastAPI en `/backend/`. Aplica a todo archivo Python dentro de `backend/app/` y `backend/tests/`.

## Justificación
El archivo `routes.py` actual contiene ~400+ líneas con modelos Pydantic, lógica de negocio, generación de datos mock y rutas API todo mezclado. Esto dificulta el testing unitario, la reutilización de lógica y el mantenimiento a escala, como se documenta en `findings.md` (Hallazgo I.2).

---

## Guía Específica del Proyecto

### 1. Separación Modular Obligatoria

La lógica debe dividirse en tres capas dentro de `backend/app/`:

```
backend/app/
├── __init__.py
├── main.py              # FastAPI app, middleware, router includes
├── routes.py            # Solo decoradores @router — delgados
├── models.py            # Modelos Pydantic de dominio
├── schemas.py           # Schemas de request/response (si difieren de models)
├── services.py          # Lógica de negocio y agregación
└── data/
    └── mock.py          # Generación de datos mock
```

**Ejemplo real (código actual en `routes.py` que DEBE separarse):**

```python
# ❌ INCORRECTO — Modelo Pydantic dentro de routes.py
class FinancialMovement(BaseModel):
    create_date: date
    amount: float
    operation_type: OperationType
    category: Category
    business_type: BusinessType

# ✅ CORRECTO — routes.py solo importa y usa el modelo
from app.models import FinancialMovement

@router.get("/api/metrics", response_model=list[FinancialMovement])
def get_metrics(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    category: Category | None = Query(None),
    operation_type: OperationType | None = Query(None),
):
    movements = get_filtered_movements(start_date, end_date, category, operation_type)
    return movements
```

### 2. Separar Lógica de Negocio a `services.py`

**Ejemplo real de lógica actual en `routes.py` que debe ir a `services.py`:**

```python
# backend/app/services.py
from collections import defaultdict
from app.models import FinancialMovement, MetricsSummaryItem, TopCategoryItem

def filter_movements(
    movements: list[FinancialMovement],
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    operation_type: str | None = None,
) -> list[FinancialMovement]:
    """Filtra movimientos por los parámetros dados."""
    filtered = movements
    if start_date:
        filtered = [m for m in filtered if m.create_date >= start_date]
    if end_date:
        filtered = [m for m in filtered if m.create_date <= end_date]
    if category:
        filtered = [m for m in filtered if m.category == category]
    if operation_type:
        filtered = [m for m in filtered if m.operation_type == operation_type]
    return filtered


def summarize_movements(
    movements: list[FinancialMovement],
    group_by: str = "month",
) -> list[MetricsSummaryItem]:
    """Agrupa movimientos por período y calcula income/outcome/net."""
    buckets: dict[str, dict[str, float]] = defaultdict(
        lambda: {"income": 0.0, "outcome": 0.0}
    )
    for m in movements:
        key = _period_key(m.create_date, group_by)
        buckets[key][m.operation_type] += m.amount

    return [
        MetricsSummaryItem(
            period=key,
            income=data["income"],
            outcome=data["outcome"],
            net=data["income"] - data["outcome"],
        )
        for key, data in sorted(buckets.items())
    ]
```

### 3. Aislar Generación de Mock Data

**Ejemplo real — mover a `backend/app/data/mock.py`:**

```python
# backend/app/data/mock.py
import random
from datetime import date
from app.models import FinancialMovement, OperationType, Category, BusinessType

OUTCOME_CATEGORIES = ["suppliers", "operational", "administrative", "others"]

def generate_mock_movements(seed: int | None = None) -> list[FinancialMovement]:
    """Genera 360 movimientos mock (30/mes × 12 meses) con semilla determinista."""
    if seed is not None:
        random.seed(seed)
    today = date.today()
    movements: list[FinancialMovement] = []
    for month in range(1, 13):
        income_probability = random.uniform(0.45, 0.7)
        for _ in range(30):
            movements.append(_build_movement(month, income_probability, today))
    return sorted(movements, key=lambda m: m.create_date)
```

### 4. Validación de Parámetros en Endpoints

**Ejemplo real de validación faltante (routes.py) — DEBE agregarse:**

```python
# ✅ CORRECTO — Validar start_date < end_date con error claro
@router.get("/api/metrics/comparison")
def get_metrics_comparison(
    start_date: date = Query(..., description="Start date (inclusive)"),
    end_date: date = Query(..., description="End date (inclusive)"),
):
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date must be before or equal to end_date",
        )
    # ... lógica de negocio
```

### 5. Documentación de Errores HTTP

Toda ruta debe documentar los códigos de error HTTP que puede retornar:

```python
@router.get(
    "/api/metrics/categories/top",
    responses={
        200: {"description": "Lista ordenada de categorías"},
        400: {"description": "operation_type inválido o limit fuera de rango"},
        422: {"description": "Parámetros de query mal formados"},
    },
)
def get_top_categories(
    operation_type: OperationType = Query(default="outcome"),
    limit: int = Query(default=5, ge=1, le=50),
):
    # ...
```

### 6. Uso de Tipo `date` Consistentemente

**Contrato actual (verificado en `routes.py`):**

```python
class FinancialMovement(BaseModel):
    create_date: date  # Siempre Python date object
    # ...
```

- Backend serializa `date` automáticamente a string ISO 8601 (`"2024-12-03"`)
- No usar `datetime` para fechas sin hora — FastAPI/Pydantic maneja `date` correctamente
- Documentar en OpenAPI: `json_schema_extra = {"format": "date"}`

### 7. Rutas Delgadas, Services Gordos

Cada ruta debe tener una sola responsabilidad: parsear parámetros, llamar a servicios, retornar respuesta.

```python
# ✅ CORRECTO — Ruta delgada
@router.get("/api/metrics/summary")
def get_metrics_summary(
    group_by: GroupBy = Query(default="month"),
    business_type: BusinessType | None = Query(None),
):
    movements = get_cached_movements()
    if business_type:
        movements = [m for m in movements if m.business_type == business_type]
    return summarize_movements(movements, group_by)
```

### 8. Type Hints y Anotaciones

- Usar `from __future__ import annotations` al inicio (ya presente)
- Preferir `list[...]` sobre `List[...]` (Python 3.9+, proyecto usa 3.13)
- Usar `| None` sobre `Optional[...]` (estilo moderno)

```python
# ✅ CORRECTO
def filter_movements(
    movements: list[FinancialMovement],
    start_date: date | None = None,
    limit: int | None = None,
) -> list[FinancialMovement]:
    ...
```

---
*Basado en hallazgos de `findings.md` (I.2, III.2) y código verificado en `backend/app/routes.py`, `backend/app/main.py`.*