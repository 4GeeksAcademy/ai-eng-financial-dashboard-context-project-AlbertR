# Skill: API Endpoints — Financial Metrics API

> **Propósito:** Proporcionar una referencia completa y actualizada de todos los endpoints REST de la API, con ejemplos de request/response, parámetros, tipos y casos de error. Elimina la necesidad de leer `backend/app/routes.py` para entender el contrato API.

---

## Convenciones Generales

| Aspecto | Detalle |
|---------|---------|
| **Base URL (dev)** | `http://localhost:8000` |
| **Base URL (Docker)** | `http://backend:8000` (proxy Vite: `/api` → `backend:8000`) |
| **Formato request/response** | JSON |
| **Formato de fechas** | ISO 8601 (`YYYY-MM-DD`) — backend serializa `datetime.date` automáticamente |
| **Mock data** | Todos los endpoints generan datos con `seed` desde `MOCK_SEED` env var (default 42) — determinista, 360 movimientos |
| **Autenticación** | ❌ No implementada |
| **CORS** | ✅ Configurado vía `CORS_ORIGINS` env var, métodos GET/POST, header Content-Type |
| **Validación de fechas** | ✅ `start_date > end_date` retorna HTTP 422. `validate_date_range()` y `validate_year_month()` en `_utils.py` |
| **Documentación interactiva** | `http://localhost:8000/docs` (Swagger UI — OpenAPI automático de FastAPI) |

---

## Tipos Compartidos (Backend → Frontend)

Estos tipos se usan en las respuestas. Definidos en `backend/app/_utils.py` (Pydantic) y `frontend/src/lib/financial-types.ts` (TypeScript).

### `FinancialMovement`
```python
# Backend (Pydantic)
class FinancialMovement(BaseModel):
    create_date: date          # ISO 8601 → frontend: string
    amount: float
    operation_type: Literal["income", "outcome"]
    category: Literal["suppliers", "sales", "operational", "administrative", "others"]
    business_type: Literal["B2B", "B2C"]
```

```typescript
// Frontend (TypeScript)
export interface FinancialMovement {
  create_date: string         // ISO date
  amount: number
  operation_type: 'income' | 'outcome'
  category: Category
  business_type: 'B2B' | 'B2C'
}
```

### `KPIMetrics` (solo frontend — computado en `financial-utils.ts`)
```typescript
export interface KPIMetrics {
  totalIncome: number
  totalOutcome: number
  profit: number
  profitPercent: number
}
```

### `MetricsFacets`
```python
class MetricsFacets(BaseModel):
    operation_types: list[Literal["income", "outcome"]]
    business_types: list[Literal["B2B", "B2C"]]
    categories: list[Literal["suppliers", "sales", "operational", "administrative", "others"]]
    min_date: date
    max_date: date
```

### `MetricsSummaryItem`
```python
class MetricsSummaryItem(BaseModel):
    period: str       # "2024-01" (month), "2024-W01" (week), "2024-01-15" (day)
    income: float
    outcome: float
    net: float        # income - outcome
```

### `TopCategoryItem`
```python
class TopCategoryItem(BaseModel):
    category: Category
    operation_type: Literal["income", "outcome"]
    total_amount: float
```

### `MetricsComparison`
```python
class MetricsComparison(BaseModel):
    current_period: float
    previous_period: float
    delta_abs: float
    delta_pct: float | None   # None cuando previous_period == 0
```

### `MetricsAlert`
```python
class MetricsAlert(BaseModel):
    period: str
    outcome_total: float
    baseline_average: float
    increase_ratio: float     # > threshold definido por usuario
```

---

## Endpoints

### 1. `GET /health`

Health check simple.

**Response (200):**
```json
{
  "status": "ok"
}
```

**Ejemplo curl:**
```bash
curl http://localhost:8000/health
```

**Códigos de error:** Ninguno.

---

### 2. `GET /api/metrics`

Lista completa de movimientos financieros, filtrable.

**Parámetros de query (todos opcionales):**

| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `start_date` | `date` (ISO) | `null` | Fecha inicial (inclusive) |
| `end_date` | `date` (ISO) | `null` | Fecha final (inclusive) |
| `category` | `Category` | `null` | Categoría del movimiento |
| `operation_type` | `"income" \| "outcome"` | `null` | Tipo de operación |

**Response (200):** `FinancialMovement[]` — ordenado cronológicamente por `create_date`.

**Ejemplo curl:**
```bash
# Todos los movimientos
curl http://localhost:8000/api/metrics

# Solo ingresos de Junio 2024
curl "http://localhost:8000/api/metrics?start_date=2024-06-01&end_date=2024-06-30&operation_type=income"

# Solo egresos de categoría "suppliers"
curl "http://localhost:8000/api/metrics?category=suppliers&operation_type=outcome"
```

**Códigos de error:**
| Código | Cuándo ocurre |
|--------|---------------|
| 200 | Éxito (puede devolver array vacío si no hay datos en el rango) |
| 422 | Parámetros mal formados (ej: fecha inválida, start_date > end_date) |

---

### 3. `GET /api/metrics/b2b`

Solo movimientos Business-to-Business.

**Parámetros de query:** Mismos que `/api/metrics` (todos opcionales).

**Response (200):** `FinancialMovement[]` — solo `business_type: "B2B"`, ordenado cronológicamente.

**Ejemplo curl:**
```bash
curl "http://localhost:8000/api/metrics/b2b?operation_type=income&category=sales"
```

---

### 4. `GET /api/metrics/b2c`

Solo movimientos Business-to-Consumer.

**Parámetros de query:** Mismos que `/api/metrics` (todos opcionales).

**Response (200):** `FinancialMovement[]` — solo `business_type: "B2C"`, ordenado cronológicamente.

**Ejemplo curl:**
```bash
curl "http://localhost:8000/api/metrics/b2c?operation_type=outcome"
```

---

### 5. `GET /api/metrics/facets`

Devuelve las facetas/filtros disponibles deducidas de los datos mock.

**Response (200):** `MetricsFacets`
```json
{
  "operation_types": ["income", "outcome"],
  "business_types": ["B2B", "B2C"],
  "categories": ["administrative", "operational", "others", "sales", "suppliers"],
  "min_date": "2024-01-05",
  "max_date": "2024-12-28"
}
```

**Ejemplo curl:**
```bash
curl http://localhost:8000/api/metrics/facets
```

**Nota:** Útil para poblar dropdowns de filtros en la UI sin hardcodear valores.

---

### 6. `GET /api/metrics/summary`

Resumen de ingresos/egresos/net agrupado por período.

**Parámetros de query:**

| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `group_by` | `"day" \| "week" \| "month"` | `"month"` | Granularidad del agrupamiento |
| `start_date` | `date` | `null` | Fecha inicial |
| `end_date` | `date` | `null` | Fecha final |
| `category` | `Category` | `null` | Categoría |
| `operation_type` | `"income" \| "outcome"` | `null` | Tipo de operación |
| `business_type` | `"B2B" \| "B2C"` | `null` | Tipo de negocio |

**Response (200):** `MetricsSummaryItem[]`
```json
[
  {
    "period": "2024-01",
    "income": 60600.0,
    "outcome": 28000.0,
    "net": 32600.0
  },
  {
    "period": "2024-02",
    "income": 61900.0,
    "outcome": 30900.0,
    "net": 31000.0
  }
]
```

**Ejemplo curl:**
```bash
# Por mes (default)
curl http://localhost:8000/api/metrics/summary

# Por semana, solo B2C
curl "http://localhost:8000/api/metrics/summary?group_by=week&business_type=B2C"

# Por día en rango específico
curl "http://localhost:8000/api/metrics/summary?group_by=day&start_date=2024-06-01&end_date=2024-06-30"
```

**Casos borde:**
- Rango sin datos → `[]` (array vacío, código 200)
- `business_type` se aplica **antes** de los filtros de fecha/categoría y operation_type

---

### 7. `GET /api/metrics/categories/top`

Top N categorías por tipo de operación.

**Parámetros de query:**

| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `operation_type` | `"income" \| "outcome"` | `"outcome"` | Tipo de operación a analizar |
| `limit` | `int` | `5` | Número de categorías a devolver (1-20) |
| `start_date` | `date` | `null` | Fecha inicial |
| `end_date` | `date` | `null` | Fecha final |
| `business_type` | `"B2B" \| "B2C"` | `null` | Tipo de negocio |

**Response (200):** `TopCategoryItem[]` — ordenado por `total_amount` descendente.
```json
[
  {
    "category": "sales",
    "operation_type": "income",
    "total_amount": 150000.50
  },
  {
    "category": "others",
    "operation_type": "income",
    "total_amount": 12000.30
  }
]
```

**Ejemplo curl:**
```bash
curl "http://localhost:8000/api/metrics/categories/top?operation_type=income&limit=3"
```

**Validación:** `limit` tiene constraint `ge=1, le=20` — valores fuera de rango devuelven 422.

---

### 8. `GET /api/metrics/comparison`

Compara el net value de un período actual con el período anterior de la misma duración.

**Parámetros de query:**

| Parámetro | Tipo | Requerido | Descripción |
|-----------|------|:--------:|-------------|
| `start_date` | `date` | ✅ **Sí** | Fecha inicio del período actual |
| `end_date` | `date` | ✅ **Sí** | Fecha fin del período actual |
| `business_type` | `"B2B" \| "B2C"` | No | Tipo de negocio |

**Response (200):** `MetricsComparison`
```json
{
  "current_period": 32600.0,
  "previous_period": 29500.0,
  "delta_abs": 3100.0,
  "delta_pct": 10.51
}
```

**Lógica:**
- `current_period` = net value entre `start_date` y `end_date`
- `previous_period` = net value entre `(start_date - duration)` y `(end_date - duration)`
- `delta_abs = current_period - previous_period`
- `delta_pct = (delta_abs / |previous_period|) * 100`, o `null` si `previous_period == 0`

**Ejemplo curl:**
```bash
# Comparar Marzo 2024 con Febrero 2024 (misma duración)
curl "http://localhost:8000/api/metrics/comparison?start_date=2024-03-01&end_date=2024-03-31"
```

**✅ Bug corregido:** `_validate_dates_or_raise(start_date, end_date)` en cada endpoint retorna HTTP 422 si `start_date > end_date`.

---

### 9. `GET /api/metrics/alerts`

Detecta períodos donde el gasto supera un umbral respecto a la media histórica.

**Parámetros de query:**

| Parámetro | Tipo | Default | Descripción |
|-----------|------|---------|-------------|
| `threshold` | `float` | `0.3` | Umbral de incremento (0.3 = 30% sobre la media) |
| `group_by` | `"day" \| "week" \| "month"` | `"month"` | Granularidad del análisis |
| `start_date` | `date` | `null` | Fecha inicial |
| `end_date` | `date` | `null` | Fecha final |
| `business_type` | `"B2B" \| "B2C"` | `null` | Tipo de negocio |

**Response (200):** `MetricsAlert[]`
```json
[
  {
    "period": "2024-03",
    "outcome_total": 35600.0,
    "baseline_average": 28150.0,
    "increase_ratio": 0.265
  }
]
```

**Lógica:**
1. Agrupa los outcomes por período (day/week/month)
2. Para cada período, calcula la media de outcomes de los períodos anteriores
3. Si `(outcome - baseline) / baseline > threshold`, genera una alerta

**Ejemplo curl:**
```bash
# Alertas con umbral del 50%
curl "http://localhost:8000/api/metrics/alerts?threshold=0.5&group_by=month"

# Alertas solo B2B con umbral del 20%
curl "http://localhost:8000/api/metrics/alerts?threshold=0.2&group_by=month&business_type=B2B"
```

---

## Mapa Endpoint ↔ Frontend

| Endpoint | Consumido por | Frecuencia |
|----------|---------------|:----------:|
| `GET /api/metrics` | `App.tsx` → `fetchFinancialData()` | Cada carga de página |
| `GET /api/metrics/facets` | No consumido (futuro: dropdowns de filtros) | — |
| `GET /api/metrics/summary` | No consumido directamente (la lógica de agrupación está en frontend) | — |
| `GET /api/metrics/categories/top` | No consumido | — |
| `GET /api/metrics/comparison` | No consumido | — |
| `GET /api/metrics/alerts` | No consumido | — |
| `GET /api/metrics/b2b` | No consumido | — |
| `GET /api/metrics/b2c` | No consumido | — |

**Nota:** Actualmente solo `GET /api/metrics` se usa desde el frontend. Los demás endpoints existen como API pública para futuros desarrollos o consumo externo.

---

## Flujo de Datos Típico (App principal)

```
fetch(`${API_BASE_URL}/api/metrics`)
  ↓
FinancialMovement[] (JSON — 360 movimientos)
  ↓
computeKPIs(movements)       → KPIMetrics (totalIncome, totalOutcome, profit, profitPercent)
computeMonthlyData(movements) → MonthlyDataPoint[] (agrupado por mes)
computePeriodLabel(movements)  → string (ej: "2024 — Full Year")
  ↓
KPIRow ← KPIMetrics
IncomeOutcomeChart ← MonthlyDataPoint[]
ProfitPercentChart ← MonthlyDataPoint[]
```

---

## Cómo Probar la API Rápidamente

```bash
# 1. Health check
curl -s http://localhost:8000/health | jq .

# 2. Contar movimientos totales
curl -s http://localhost:8000/api/metrics | jq 'length'

# 3. Ver facetas disponibles
curl -s http://localhost:8000/api/metrics/facets | jq .

# 4. Total income del año
curl -s http://localhost:8000/api/metrics?operation_type=income | jq '[.[].amount] | add'

# 5. Comparación rápida
curl -s "http://localhost:8000/api/metrics/comparison?start_date=2024-06-01&end_date=2024-06-30" | jq .
```

> **Requiere `jq`** — si no está instalado: `apt install jq` o `brew install jq`.

---

## ⚠️ Problemas Conocidos de la API

| # | Problema | Impacto | Fix planeado |
|---|----------|---------|:-----------:|
| 1 | `start_date > end_date` no validado en `/comparison` | Período anterior incorrecto sin error | ✅ Corregido — HTTP 422 vía `_validate_dates_or_raise()` |
| 2 | CORS `["*"]` — cualquier origen puede llamar | Vulnerabilidad CSRF en producción | ✅ Corregido — vía `CORS_ORIGINS` env var |
| 3 | Sin `responses={}` en decoradores | Documentación OpenAPI pobre | 📝 Futuro |
| 4 | Sin `summary=`/`description=` en endpoints | Documentación OpenAPI pobre | 📝 Futuro |
| 5 | `seed=42` hardcodeado en 8 call sites | No configurable vía ENV | ✅ Corregido — `_get_mock_seed()` lee `MOCK_SEED` env var |
| 6 | 360 movimientos regenerados en cada request | Sin caché, rendimiento subóptimo | 📝 Futuro |

> Para más detalles, ver `findings.md` y `memory-bank/progress.md`.

---

## Referencias Útiles

- `backend/app/routes.py` — Controladores (endpoints)
- `backend/app/_utils.py` — Modelos Pydantic + lógica de negocio + validación
- `frontend/src/lib/financial-types.ts` — Tipos TypeScript (contrato frontend)
- `frontend/src/App.tsx` — Consumidor principal de la API
- `memory-bank/productContext.md` — Contexto del producto
- `.agents/rules/backend-conventions.md` — Convenciones de backend
- `.agents/rules/naming-documentation.md` — Convenciones de nomenclatura

---

> **Skill creado:** Diciembre 2026  
> **Mantenimiento:** Actualizar este skill cuando se añadan/modifiquen endpoints, cambien los tipos de respuesta, o se implementen fixes a los bugs conocidos.