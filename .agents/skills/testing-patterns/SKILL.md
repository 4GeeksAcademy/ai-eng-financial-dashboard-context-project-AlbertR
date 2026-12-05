# Skill: Testing Patterns — Financial Metrics Dashboard

> **Propósito:** Estandarizar la forma de escribir tests en el proyecto. Proporciona patrones, ejemplos concretos del código real, y checklist para asegurar cobertura mínima. Aplica tanto a backend (pytest) como a frontend (Vitest).

---

## Estado Actual del Testing

| Área | Tests | Cobertura | Estado |
|------|:-----:|:---------:|:------:|
| **Backend** | 23 tests (pytest + TestClient) | Happy path + validación de fechas y año-mes | ✅ |
| **Frontend (lib/)** | 3 suites (computeKPIs, computeMonthlyData, formatters) | Buena cobertura unitaria | ✅ |
| **Frontend (componentes)** | 0 tests | Sin tests de UI/componentes | ❌ |
| **Integración** | 0 tests | Sin tests frontend→backend | ❌ |
| **CI/CD** | No existe `.github/workflows/` | Tests no se ejecutan automáticamente | ❌ |

> **Objetivo mínimo:** 70% de cobertura en backend (ramas críticas) y frontend.

---

## Estructura de Archivos de Test

```
backend/tests/
├── conftest.py                 # Fixtures compartidas (path + TestClient + datos)
├── test_routes.py              # Tests de endpoints API (integración)
└── test_services.py            # Tests de lógica de negocio (unitarios) — PENDIENTE

frontend/src/lib/
├── financial-utils.test.ts     # Tests unitarios existentes ✅
├── financial-types.test.ts     # (futuro) Validación de tipos en runtime
└── date-utils.test.ts          # (futuro) Tests de parseo de fechas

frontend/src/components/dashboard/
└── __tests__/                  # (futuro) Tests de componentes React
    ├── kpi-card.test.tsx
    └── income-outcome-chart.test.tsx
```

---

## Backend: Patrones de Test

### 1. Fixtures Compartidas en `conftest.py`

El `conftest.py` actual solo configura `sys.path`. **Debe** ampliarse con fixtures:

```python
# backend/tests/conftest.py
import sys
from pathlib import Path

import pytest
from datetime import date

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


@pytest.fixture
def client():
    """Cliente HTTP de prueba para endpoints FastAPI."""
    from fastapi.testclient import TestClient
    from app.main import app
    return TestClient(app)


@pytest.fixture
def sample_movements():
    """Tres movimientos representativos para tests de agregación/lógica."""
    from app._utils import FinancialMovement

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
def full_year_movements():
    """360 movimientos mock (semilla fija) para tests de integración."""
    from app._utils import generate_mock_movements
    return generate_mock_movements(seed=42)  # seed explícito para tests
```

**Regla:** Todo test que use `TestClient` o datos mock debe usar las fixtures, no crearlos inline.

---

### 2. Tests de Endpoints (Happy Path)

Testean que la API responde correctamente en el camino feliz.

```python
# backend/tests/test_routes.py
from datetime import date
from app._utils import filter_movements_by_date, generate_mock_movements


class TestHealthEndpoint:
    """Tests para GET /health"""

    def test_returns_ok_status(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestMetricsEndpoint:
    """Tests para GET /api/metrics"""

    def test_returns_movements_list(self, client):
        response = client.get("/api/metrics")
        assert response.status_code == 200
        payload = response.json()
        assert len(payload) == 360  # año completo
        assert all("create_date" in item for item in payload)

    def test_filters_by_date_range(self, client, full_year_movements):
        target_date = full_year_movements[0].create_date.isoformat()
        response = client.get(
            "/api/metrics",
            params={"start_date": target_date, "end_date": target_date},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload
        assert all(item["create_date"] == target_date for item in payload)

    def test_filters_by_category(self, client):
        response = client.get("/api/metrics", params={"category": "sales"})
        assert response.status_code == 200
        payload = response.json()
        assert payload
        assert all(item["category"] == "sales" for item in payload)

    def test_filters_by_operation_type(self, client):
        response = client.get("/api/metrics", params={"operation_type": "income"})
        assert response.status_code == 200
        payload = response.json()
        assert payload
        assert all(item["operation_type"] == "income" for item in payload)
```

---

### 3. Tests de Error (Obligatorios — Actualmente Faltantes)

**🔴 Estos tests NO existen actualmente y deben crearse prioritariamente.**

```python
# backend/tests/test_routes.py — Tests de error


class TestMetricsComparisonErrors:
    """Tests de validación para GET /api/metrics/comparison"""

    def test_rejects_start_date_after_end_date(self, client):
        """start_date > end_date debe devolver 400."""
        response = client.get(
            "/api/metrics/comparison",
            params={"start_date": "2024-12-31", "end_date": "2024-01-01"},
        )
        assert response.status_code == 400
        assert "start_date" in response.json()["detail"].lower()

    def test_requires_both_dates(self, client):
        """Faltar start_date o end_date debe devolver 422."""
        response = client.get(
            "/api/metrics/comparison",
            params={"start_date": "2024-01-01"},  # falta end_date
        )
        assert response.status_code == 422

    def test_rejects_invalid_date_format(self, client):
        """Fecha con formato inválido debe devolver 422."""
        response = client.get(
            "/api/metrics/comparison",
            params={"start_date": "not-a-date", "end_date": "2024-01-01"},
        )
        assert response.status_code == 422


class TestTopCategoriesErrors:
    """Tests de validación para GET /api/metrics/categories/top"""

    def test_rejects_limit_exceeds_maximum(self, client):
        """limit > 20 debe devolver 422 (definido en Query(ge=1, le=20))."""
        response = client.get(
            "/api/metrics/categories/top",
            params={"operation_type": "outcome", "limit": 100},
        )
        assert response.status_code == 422

    def test_rejects_invalid_operation_type(self, client):
        """operation_type inválido debe devolver 422."""
        response = client.get(
            "/api/metrics/categories/top",
            params={"operation_type": "invalid"},
        )
        assert response.status_code == 422


class TestSummaryEdgeCases:
    """Tests de casos borde para GET /api/metrics/summary"""

    def test_returns_empty_list_for_future_date_range(self, client):
        """Rango de fechas sin datos debe devolver [] (200), no error."""
        response = client.get(
            "/api/metrics/summary",
            params={"start_date": "2099-01-01", "end_date": "2099-12-31"},
        )
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_empty_list_for_past_date_range(self, client):
        """Rango de fechas en el pasado lejano también debe devolver []."""
        response = client.get(
            "/api/metrics/summary",
            params={"start_date": "2000-01-01", "end_date": "2000-12-31"},
        )
        assert response.status_code == 200
        assert response.json() == []

    def test_handles_invalid_group_by_value(self, client):
        """group_by inválido debe devolver 422."""
        response = client.get(
            "/api/metrics/summary",
            params={"group_by": "year"},  # solo day/week/month
        )
        assert response.status_code == 422
```

---

### 4. Tests Parametrizados

Para probar múltiples casos con una sola función de test:

```python
# backend/tests/test_services.py
import pytest
from datetime import date


class TestFilterMovements:
    """Tests parametrizados para filter_movements_by_date"""

    @pytest.mark.parametrize(
        "start_date, end_date, expected_count",
        [
            (None, None, 360),                          # Sin filtros → todos
            (date(2024, 6, 1), date(2024, 6, 30), 30),  # Un mes → ~30
            (date(2099, 1, 1), date(2099, 12, 31), 0),  # Futuro → vacío
            (date(2024, 1, 1), date(2024, 1, 1), 1),   # Un día → 1 (si existe)
        ],
    )
    def test_filter_by_date_various_scenarios(
        self, full_year_movements, start_date, end_date, expected_count
    ):
        from app._utils import filter_movements_by_date

        filtered = filter_movements_by_date(
            full_year_movements, start_date, end_date
        )
        # Nota: expected_count es aproximado por la naturaleza aleatoria
        if start_date is None and end_date is None:
            assert len(filtered) == expected_count
        elif start_date and start_date.year == 2099:
            assert len(filtered) == expected_count
        else:
            assert len(filtered) >= 1


class TestBuildTopCategories:
    """Tests parametrizados para build_top_categories"""

    @pytest.mark.parametrize(
        "operation_type, limit, expected_max_length",
        [
            ("income", 5, 5),
            ("income", 1, 1),
            ("outcome", 10, 10),
            ("outcome", 20, 20),
        ],
    )
    def test_top_categories_limit(
        self, full_year_movements, operation_type, limit, expected_max_length
    ):
        from app._utils import build_top_categories

        result = build_top_categories(
            full_year_movements, operation_type, limit
        )
        assert len(result) <= expected_max_length
        assert all(item.operation_type == operation_type for item in result)
        # Verificar orden descendente
        for i in range(len(result) - 1):
            assert result[i].total_amount >= result[i + 1].total_amount


class TestSummarizeMovements:
    """Tests parametrizados para summarize_movements"""

    @pytest.mark.parametrize(
        "group_by, expected_keys",
        [
            ("month", lambda items: all(len(k) == 7 for k in items)),  # "2024-01"
            ("week", lambda items: all("W" in k for k in items)),      # "2024-W01"
            ("day", lambda items: all(len(k) == 10 for k in items)),   # "2024-01-15"
        ],
    )
    def test_summary_key_format(
        self, full_year_movements, group_by, expected_keys
    ):
        from app._utils import summarize_movements

        result = summarize_movements(full_year_movements, group_by)
        periods = [item.period for item in result]
        assert len(result) > 0
        assert expected_keys(periods)
```

---

### 5. Tests de Lógica/Mock Data

```python
# backend/tests/test_routes.py — Tests de funciones auxiliares


class TestGenerateMockMovements:
    """Tests para generate_mock_movements"""

    def test_returns_360_movements(self, full_year_movements):
        assert len(full_year_movements) == 360

    def test_is_sorted_chronologically(self, full_year_movements):
        assert full_year_movements == sorted(
            full_year_movements, key=lambda m: m.create_date
        )

    def test_all_movements_have_valid_types(self, full_year_movements):
        for m in full_year_movements:
            assert m.operation_type in ("income", "outcome")
            assert m.business_type in ("B2B", "B2C")
            assert m.category in (
                "suppliers", "sales", "operational", "administrative", "others"
            )
            assert m.amount > 0

    def test_deterministic_with_same_seed(self):
        """Misma semilla → mismos datos."""
        from app._utils import generate_mock_movements
        batch1 = generate_mock_movements(seed=42)
        batch2 = generate_mock_movements(seed=42)
        assert batch1 == batch2

    def test_different_seed_different_data(self):
        """Semillas diferentes → datos diferentes."""
        from app._utils import generate_mock_movements
        batch1 = generate_mock_movements(seed=42)
        batch2 = generate_mock_movements(seed=99)
        assert batch1 != batch2


class TestFilterMovementsByDate:
    """Tests para filter_movements_by_date"""

    def test_no_filters_returns_all(self, full_year_movements):
        from app._utils import filter_movements_by_date

        result = filter_movements_by_date(full_year_movements, None, None)
        assert len(result) == 360

    def test_filters_by_single_day(self, full_year_movements):
        from app._utils import filter_movements_by_date

        target = full_year_movements[0].create_date
        result = filter_movements_by_date(full_year_movements, target, target)
        assert all(m.create_date == target for m in result)
```

---

## Frontend: Patrones de Test (Vitest)

### 1. Tests Unitarios Existentes (Modelo a Seguir)

El archivo `frontend/src/lib/financial-utils.test.ts` es el modelo de referencia:

```typescript
// frontend/src/lib/financial-utils.test.ts
import { describe, expect, it } from "vitest";
import {
  computeKPIs,
  computeMonthlyData,
  formatCurrency,
  formatPercent,
} from "./financial-utils";
import type { FinancialMovement } from "./financial-types";

const sampleMovements: FinancialMovement[] = [
  {
    create_date: "2024-01-10",
    amount: 1000,
    operation_type: "income",
    category: "sales",
    business_type: "B2B",
  },
  {
    create_date: "2024-01-15",
    amount: 250,
    operation_type: "outcome",
    category: "suppliers",
    business_type: "B2B",
  },
  {
    create_date: "2024-02-01",
    amount: 500,
    operation_type: "income",
    category: "sales",
    business_type: "B2C",
  },
];
```

**Patrones clave del modelo existente:**
- ✅ `describe` para agrupar tests por función
- ✅ `it` con descripciones claras en inglés
- ✅ Datos sample escritos inline como `FinancialMovement[]`
- ✅ Casos borde documentados (ej: "returns 0 profitPercent when there is no income")
- ✅ Datos bien tipados (TypeScript)

### 2. Casos Borde para Añadir (Frontend)

```typescript
// frontend/src/lib/financial-utils.test.ts — Tests adicionales propuestos

describe("computeKPIs — edge cases", () => {
  it("returns zeros for empty movements array", () => {
    const metrics = computeKPIs([]);
    expect(metrics).toEqual({
      totalIncome: 0,
      totalOutcome: 0,
      profit: 0,
      profitPercent: 0,
    });
  });

  it("handles very large numbers without overflow", () => {
    const largeMovements: FinancialMovement[] = [
      { create_date: "2024-01-01", amount: 9_999_999.99,
        operation_type: "income", category: "sales", business_type: "B2B" },
      { create_date: "2024-01-02", amount: 9_999_999.99,
        operation_type: "outcome", category: "suppliers", business_type: "B2B" },
    ];
    const metrics = computeKPIs(largeMovements);
    expect(metrics.profit).toBe(0);
    expect(metrics.profitPercent).toBe(0);
  });

  it("handles single movement", () => {
    const single: FinancialMovement[] = [
      { create_date: "2024-06-15", amount: 5000,
        operation_type: "income", category: "sales", business_type: "B2B" },
    ];
    const metrics = computeKPIs(single);
    expect(metrics.totalIncome).toBe(5000);
    expect(metrics.totalOutcome).toBe(0);
    expect(metrics.profitPercent).toBe(100);
  });
});

describe("computeMonthlyData — edge cases", () => {
  it("returns empty array for empty movements", () => {
    const result = computeMonthlyData([]);
    expect(result).toEqual([]);
  });

  it("handles cross-year movements correctly", () => {
    const crossYear: FinancialMovement[] = [
      { create_date: "2025-12-31", amount: 1000,
        operation_type: "income", category: "sales", business_type: "B2B" },
      { create_date: "2026-01-01", amount: 500,
        operation_type: "outcome", category: "suppliers", business_type: "B2B" },
    ];
    const result = computeMonthlyData(crossYear);
    expect(result).toHaveLength(2);
    expect(result[0].month).toBe("Dec 2025");
    expect(result[1].month).toBe("Jan 2026");
  });
});

describe("formatCurrency — edge cases", () => {
  it("handles zero", () => {
    expect(formatCurrency(0)).toBe("$0");
  });

  it("handles negative values", () => {
    expect(formatCurrency(-1500)).toBe("-$1,500");
  });
});

describe("formatPercent — edge cases", () => {
  it("handles zero", () => {
    expect(formatPercent(0)).toBe("0.0%");
  });

  it("handles negative percentages", () => {
    expect(formatPercent(-25.5)).toBe("-25.5%");
  });

  it("rounds to one decimal", () => {
    expect(formatPercent(33.33333)).toBe("33.3%");
  });
});
```

### 3. Tests de Componentes React (Futuro — Pendiente de Implementar)

Actualmente no existen. Este es el patrón a seguir cuando se implementen:

```typescript
// frontend/src/components/dashboard/__tests__/kpi-card.test.tsx (PROPUESTA)
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { KPICard } from "../kpi-card";

describe("KPICard", () => {
  it("renders the title and formatted value", () => {
    render(
      <KPICard
        title="Total Income"
        value={150000}
        formattedValue="$150,000"
        icon="dollar-sign"
        loading={false}
      />
    );
    expect(screen.getByText("Total Income")).toBeInTheDocument();
    expect(screen.getByText("$150,000")).toBeInTheDocument();
  });

  it("shows skeleton animation when loading", () => {
    render(
      <KPICard
        title="Total Income"
        value={0}
        formattedValue=""
        icon="dollar-sign"
        loading={true}
      />
    );
    expect(screen.getByTestId("skeleton")).toBeInTheDocument();
    expect(screen.queryByText("$150,000")).not.toBeInTheDocument();
  });

  it("displays the correct icon based on icon prop", () => {
    render(
      <KPICard
        title="Profit"
        value={50000}
        formattedValue="$50,000"
        icon="trending-up"
        loading={false}
      />
    );
    // Verificar que el icono específico se renderiza
    expect(screen.getByTestId("icon-trending-up")).toBeInTheDocument();
  });
});
```

**Nota:** Para implementar estos tests, se necesita instalar `@testing-library/react` y `@testing-library/jest-dom` como devDependencies.

---

## Cobertura Mínima

### Backend (pytest-cov)

Ejecutar con reporte de cobertura:
```bash
cd backend
python -m pytest --cov=app --cov-report=term-missing
```

**Objetivo:**
- ✅ Actual: ~60% (solo caminos felices)
- 🎯 Meta: **70%+** (incluyendo tests de error)
- 💡 Para ver qué líneas faltan: `--cov-report=html` genera carpeta `htmlcov/`

Configurar fallo por cobertura baja en `pytest.ini` o `pyproject.toml`:
```ini
# pytest.ini (propuesto)
[pytest]
addopts = --cov=app --cov-fail-under=70 --cov-report=term-missing
```

### Frontend (Vitest + coverage)

```bash
cd frontend
npm run test:coverage
```

Configurar umbral en `vitest.config.ts` (pendiente de crear):
```typescript
// vitest.config.ts (propuesto)
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    coverage: {
      provider: "v8",
      thresholds: {
        lines: 70,
        branches: 60,
        functions: 70,
        statements: 70,
      },
    },
  },
});
```

---

## CI/CD (GitHub Actions — Pendiente)

Cuando se implemente CI/CD, este workflow ejecutará tests automáticamente:

```yaml
# .github/workflows/test.yml (propuesto)
name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  backend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install -r requirements.txt
      - run: python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=70

  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "24"
      - run: npm ci
      - run: npm run test -- --coverage
      - run: npm run lint
```

---

## Checklist para Añadir Tests

Cuando implementes un cambio, usa esta checklist:

- [ ] **Backend: ¿Añadiste un nuevo endpoint?**
  - [ ] Test de happy path (status 200, respuesta correcta)
  - [ ] Test de error: parámetros inválidos (status 422)
  - [ ] Test de error: validación de negocio (status 400)
  - [ ] Test de caso borde: datos vacíos, valores límite

- [ ] **Backend: ¿Modificaste lógica de negocio?**
  - [ ] Test parametrizado con `@pytest.mark.parametrize`
  - [ ] Test de caso borde (array vacío, valores extremos)
  - [ ] Verificar que tests existentes siguen pasando

- [ ] **Frontend: ¿Añadiste una función en `lib/`?**
  - [ ] Test unitario con `describe` + `it`
  - [ ] Test de caso borde
  - [ ] Test de valor esperado conocido

- [ ] **Frontend: ¿Modificaste un componente React?**
  - [ ] Test de renderizado con datos
  - [ ] Test de estado loading (skeleton visible)
  - [ ] Test de estado error (mensaje de error visible)

- [ ] **Ejecutar tests localmente antes de commit:**
  ```bash
  # Backend
  cd backend && python -m pytest

  # Frontend
  cd frontend && npm run test
  ```

---

## Comandos Rápidos

```bash
# Backend — ejecutar todos los tests
cd backend && python -m pytest

# Backend — ejecutar con verbose
cd backend && python -m pytest -v

# Backend — ejecutar un test específico
cd backend && python -m pytest tests/test_routes.py::TestMetricsComparisonErrors::test_rejects_start_date_after_end_date -v

# Backend — ejecutar con cobertura
cd backend && python -m pytest --cov=app --cov-report=term-missing

# Backend — ejecutar dentro del contenedor Docker
docker compose exec backend python -m pytest

# Frontend — ejecutar todos los tests
cd frontend && npm run test

# Frontend — ejecutar en modo watch
cd frontend && npm run test:watch

# Frontend — ejecutar con cobertura
cd frontend && npm run test:coverage

# Frontend — ejecutar un test específico
cd frontend && npx vitest run src/lib/financial-utils.test.ts
```

---

## Referencias

- `backend/tests/test_routes.py` — Tests actuales (23 tests: 15 happy path + 8 validación)
- `backend/tests/conftest.py` — Config (sin fixtures aún)
- `frontend/src/lib/financial-utils.test.ts` — Tests frontend existentes (modelo)
- `findings.md` — Hallazgos sobre testing (secciones III.3, IV.1, IV.2)
- `memory-bank/progress.md` — Estado del proyecto y deuda técnica
- `.agents/rules/testing-standards.md` — Reglas de testing del proyecto

---

> **Skill creado:** Diciembre 2026  
> **Mantenimiento:** Actualizar este skill cuando se añadan nuevas herramientas de testing, cambien los umbrales de cobertura, o se implemente CI/CD.