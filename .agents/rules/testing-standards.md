# Testing Standards — Financial Metrics Dashboard

## Nombre
**testing-standards.md**

## Alcance
Reglas y estándares para testing unitario, de integración y de componentes en ambos stacks: backend (pytest) y frontend (Vitest). Aplica a todo archivo dentro de `backend/tests/` y `frontend/src/lib/*.test.ts`, así como tests futuros de componentes React.

## Justificación
El backend actual tiene solo 11 tests en `test_routes.py` que cubren caminos felices pero no escenarios de error (hallazgo III.3 en `findings.md`). El frontend tiene buenos tests unitarios en `financial-utils.test.ts` pero carece de tests de integración y de componentes React (hallazgo IV.1). No hay fixtures compartidas (hallazgo IV.2) ni CI/CD que ejecute tests automáticamente (hallazgo IV.3).

---

## Guía Específica del Proyecto

### 1. Estructura de Tests

```
backend/tests/
├── conftest.py                  # Fixtures compartidas (path config)
├── test_routes.py               # Tests de endpoints API
└── test_services.py             # Tests de lógica de negocio (services)

frontend/src/lib/
├── financial-utils.test.ts      # Tests de utilidades financieras
└── financial-types.test.ts      # (futuro) Tests de validación de tipos
```

### 2. Backend: Fixtures Compartidas en conftest.py

**Ejemplo real — el `conftest.py` actual solo configura el path:**

```python
# backend/tests/conftest.py
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
```

**DEBE ampliarse con fixtures reutilizables:**

```python
# backend/tests/conftest.py (propuesta)
import pytest
from datetime import date
from app.models import FinancialMovement

@pytest.fixture
def sample_movements():
    """Fixture con 3 movimientos para tests de agregación."""
    return [
        FinancialMovement(
            create_date=date(2024, 1, 15),
            amount=1000.0,
            operation_type="income",
            category="sales",
            business_type="B2B",
        ),
        FinancialMovement(
            create_date=date(2024, 1, 20),
            amount=300.0,
            operation_type="outcome",
            category="suppliers",
            business_type="B2B",
        ),
        FinancialMovement(
            create_date=date(2024, 2, 5),
            amount=500.0,
            operation_type="income",
            category="sales",
            business_type="B2C",
        ),
    ]

@pytest.fixture
def client():
    """Cliente de prueba de FastAPI."""
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)
```

### 3. Backend: Tests de Error (Obligatorios)

**Ejemplos de tests faltantes identificados en `findings.md`:**

```python
# backend/tests/test_routes.py

def test_comparison_rejects_invalid_date_range(client):
    """Hallazgo III.3 — Validar error cuando start_date > end_date."""
    response = client.get(
        "/api/metrics/comparison",
        params={"start_date": "2024-12-31", "end_date": "2024-01-01"},
    )
    assert response.status_code == 400
    assert "start_date" in response.json()["detail"].lower()


def test_top_categories_rejects_invalid_limit(client):
    """Hallazgo III.3 — Validar limit fuera de rango."""
    response = client.get(
        "/api/metrics/categories/top",
        params={"operation_type": "outcome", "limit": 100},
    )
    assert response.status_code == 422  # Validation error de FastAPI


def test_summary_empty_result_with_future_date(client):
    """Hallazgo III.3 — Datos vacíos deben retornar lista vacía, no error."""
    response = client.get(
        "/api/metrics/summary",
        params={"start_date": "2099-01-01", "end_date": "2099-12-31"},
    )
    assert response.status_code == 200
    assert response.json() == []


def test_filter_movements_by_date_edge_cases():
    """Prueba de filter_movements con fechas límite."""
    from app.services import filter_movements
    movements = generate_mock_movements(seed=42)
    target_date = movements[0].create_date

    filtered = filter_movements(movements, target_date, target_date)
    assert filtered
    assert all(m.create_date == target_date for m in filtered)
```

### 4. Backend: Tests Parametrizados

```python
# backend/tests/test_services.py
import pytest
from app.services import summarize_movements

@pytest.mark.parametrize("movements,expected_count", [
    ([], 0),
    ([single_movement], 1),
    ([three_movements_same_month], 1),
    ([three_movements_two_months], 2),
])
def test_summarize_movements_grouping(movements, expected_count):
    result = summarize_movements(movements, group_by="month")
    assert len(result) == expected_count
```

### 5. Frontend: Tests Existentes como Modelo

Los tests actuales en `financial-utils.test.ts` son el modelo a seguir:

```typescript
// frontend/src/lib/financial-utils.test.ts
// ✅ CORRECTO — Tests existentes como referencia
import { describe, expect, it } from "vitest";

const sampleMovements: FinancialMovement[] = [
  {
    create_date: "2024-01-10",
    amount: 1000,
    operation_type: "income",
    category: "sales",
    business_type: "B2B",
  },
  // ...
];

describe("computeKPIs", () => {
  it("calculates totals and profit values", () => {
    const metrics = computeKPIs(sampleMovements);
    expect(metrics).toEqual({
      totalIncome: 1500,
      totalOutcome: 250,
      profit: 1250,
      profitPercent: (1250 / 1500) * 100,
    });
  });

  it("returns 0 profitPercent when there is no income", () => {
    // Caso borde: solo egresos
    const onlyOutcomes: FinancialMovement[] = [ /* ... */ ];
    const metrics = computeKPIs(onlyOutcomes);
    expect(metrics.profitPercent).toBe(0);
  });
});
```

### 6. Frontend: Tests de Componentes (Futuro)

```typescript
// frontend/src/components/dashboard/__tests__/kpi-card.test.tsx (propuesta)
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { KPICard } from "../kpi-card";

describe("KPICard", () => {
  it("displays loading skeleton when loading is true", () => {
    render(<KPICard loading={true} {...props} />);
    expect(screen.getByTestId("skeleton")).toBeInTheDocument();
  });

  it("displays formatted value when not loading", () => {
    render(<KPICard value="$10,000" label="Total Income" {...props} />);
    expect(screen.getByText("$10,000")).toBeInTheDocument();
  });

  it("shows fallback dash when metrics is null", () => {
    // Verificar que KPIRow muestra "—" cuando metrics es null
  });
});
```

### 7. Cobertura Mínima por Tipo de Test

| Tipo de Test | Cobertura Mínima | Herramienta |
|-------------|------------------|-------------|
| Unitarios (backend services) | ≥ 80% de ramas | `pytest --cov` |
| Unitarios (frontend lib) | ≥ 80% de ramas | `vitest --coverage` |
| Integración (endpoints) | 100% de rutas | pytest TestClient |
| Componentes (React) | ≥ 70% de componentes críticos | Vitest + React Testing Library |

**Comandos para verificar cobertura:**

```bash
# Backend
docker compose run --rm backend python -m pytest --cov=app --cov-report=term-missing

# Frontend
docker compose run --rm frontend npm run test:coverage
```

### 8. Categorías de Tests Requeridas

Para cada endpoint/ruta, debe haber al menos:

1. **Happy path** — Respuesta exitosa (ej: `test_health_endpoint_returns_ok`)
2. **Error path** — Validación de parámetros (ej: `test_comparison_rejects_invalid_date_range`)
3. **Edge case** — Límites y valores vacíos (ej: `test_summary_empty_result`)
4. **Filtros combinados** — Múltiples filtros (ej: `test_b2b_endpoint_combines_new_filters`)

### 9. Ejecución de Tests

```bash
# Ejecutar todos los tests
docker compose run --rm backend python -m pytest
docker compose run --rm frontend npm run test

# Tests en modo watch (desarrollo)
docker compose run --rm frontend npm run test:watch

# Tests con cobertura
docker compose run --rm backend python -m pytest --cov=app
docker compose run --rm frontend npm run test:coverage
```

### 10. Reglas para Agregar Nuevos Tests

- **Un test por concepto**: cada `it()` o `def test_()` verifica una sola aserción lógica
- **Nombres descriptivos**: `test_comparison_rejects_invalid_date_range` explica qué prueba
- **No depender de otros tests**: cada test debe poder correr de forma aislada
- **Usar datos deterministas**: semilla configurable vía `MOCK_SEED` env var (`_get_mock_seed()`, default 42)
- **No hardcodear valores mágicos**: usar constantes o fixtures

---
*Basado en hallazgos de `findings.md` (III.3, IV.1, IV.2, IV.3) y código verificado en `backend/tests/test_routes.py`, `backend/tests/conftest.py`, `frontend/src/lib/financial-utils.test.ts`.*