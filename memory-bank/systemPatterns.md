# System Patterns — Financial Metrics Dashboard

> **Última actualización:** Diciembre 2026
> **Fuente:** Análisis completo del código fuente (`backend/`, `frontend/`, `docker-compose.yml`, `findings.md`, `verification.md`)

---

## 1. Arquitectura General

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        docker-compose.yml                               │
│                                                                         │
│  ┌────────────────────────────┐      ┌────────────────────────────┐     │
│  │       FRONTEND             │      │        BACKEND             │     │
│  │    (node:24-alpine)        │      │   (python:3.13-slim)       │     │
│  │                            │      │                            │     │
│  │  ┌──────────────────────┐  │      │  ┌──────────────────────┐  │     │
│  │  │   Vite Dev Server    │  │      │  │  Uvicorn + FastAPI   │  │     │
│  │  │   :5173              │  │      │  │  :8000               │  │     │
│  │  └──────┬───────────────┘  │      │  └──────────┬───────────┘  │     │
│  │         │ proxy /api       │      │             │              │     │
│  │         │ http://backend:8000    │             │              │     │
│  └─────────┼──────────────────┘      └─────────────┼──────────────┘     │
└────────────┼────────────────────────────────────────┼───────────────────┘
             │                                         │
             ▼   HTTP Request                          ▼ _utils.py
                                                     ───► generate_mock_movements(seed=_get_mock_seed())
                                                     ───► 360 FinancialMovement objects
```

### Patrón: **Frontend-centric con API REST mock**

- El frontend es el componente activo: inicia el fetch, procesa los datos y renderiza.
- El backend es una **API reactiva y stateless** que siempre devuelve los mismos datos (semilla fija).
- No hay WebSockets, server-sent events, ni polling activo.
- No hay base de datos — cero persistencia.

---

## 2. Flujo de Datos (Data Flow)

### 2.1 Request/Response lifecycle

```
Navegador                     Frontend (Vite)              Backend (FastAPI)
    │                              │                            │
    │   GET /                      │                            │
    │─────────────────────────────►│                            │
    │                              │                            │
    │   ◄── index.html + main.tsx ─│                            │
    │      main.tsx: createRoot()  │                            │
    │      ─► monta <App />        │                            │
    │                              │                            │
    │                              │  GET /api/metrics          │
    │                              │───────────────────────────►│
    │                              │                            │
    │                              │    generate_mock_movements │
    │                              │    (seed=_get_mock_seed())│
    │                              │    ─► 360 movs crudos      │
    │                              │                            │
    │                              │    filter_movements(       │
    │                              │      start_date,           │
    │                              │      end_date,             │
    │                              │      category,             │
    │                              │      operation_type        │
    │                              │    )                       │
    │                              │                            │
    │                              │    ensure_chronological    │
    │                              │    ─► JSON response        │
    │                              │◄───────────────────────────│
    │                              │                            │
    │   ◄────── HTML + JS ────────│                            │
    │                              │                            │
    │   fetch("/api/metrics")      │                            │
    │   proxy Vite ───────────────►│───────────────────────────►│
    │                              │                            │
    │   ◄──── JSON (360 movs) ─────│◄───────────────────────────│
    │                              │                            │
    │   computeKPIs(movements)     │                            │
    │   computeMonthlyData(movs)   │                            │
    │   computePeriodLabel(movs)   │                            │
    │                              │                            │
    │   render DashboardHeader     │                            │
    │   render KPIRow              │                            │
    │   render IncomeOutcomeChart  │                            │
    │   render ProfitPercentChart  │                            │
```

### 2.2 Transformación de datos

```
FinancialMovement[] (backend JSON)
│
│  create_date: string (ISO date)
│  amount: number
│  operation_type: "income" | "outcome"
│  category: Category
│  business_type: "B2B" | "B2C"
│
▼  computeKPIs()
│
├── totalIncome: number  (sum de todos los income)
├── totalOutcome: number (sum de todos los outcome)
├── profit: number       (income - outcome)
└── profitPercent: number (profit / income * 100)
│
▼  computeMonthlyData()
│  Agrupa por mes (año-mes) y calcula:
│
├── MonthlyDataPoint[]
│   ├── month: string          (e.g. "Jan 2024")
│   ├── income: number
│   ├── outcome: number
│   └── profitPercent: number
│
▼  Charts
│
IncomeOutcomeChart: LineChart (x=month, y=income/outcome)
ProfitPercentChart: LineChart (x=month, y=profitPercent)
```

---

## 3. Patrón de Capas (Layering)

### 3.1 Frontend: Separación Presentacional + Lógica de Negocio

```
┌──────────────────────────────────────────────────┐
│  UI Layer (components/)                           │
│                                                   │
│  App.tsx (orquestador)                            │
│  ├── dashboard/dashboard-header.tsx               │
│  ├── dashboard/kpi-row.tsx                        │
│  │   └── dashboard/kpi-card.tsx                   │
│  ├── dashboard/income-outcome-chart.tsx           │
│  └── dashboard/profit-percent-chart.tsx           │
│                                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │  Business Logic Layer (lib/)                  │ │
│  │                                               │ │
│  │  financial-types.ts  ← contrato de datos     │ │
│  │  financial-utils.ts  ← computeKPIs, monthly  │ │
│  │  mock-data.ts        ← estático para tests   │ │
│  │  utils.ts            ← cn() helper shadcn    │ │
│  └──────────────────────────────────────────────┘ │
│                                                   │
│  ┌──────────────────────────────────────────────┐ │
│  │  UI Primitives (components/ui/)               │ │
│  │                                               │ │
│  │  card.tsx      ← Card, CardHeader, CardTitle │ │
│  │  skeleton.tsx  ← Skeleton (loading state)    │ │
│  └──────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────┘
```

**Regla**: `lib/` nunca importa de `components/`. `components/` importa de `lib/`.

### 3.2 Backend: Separación Parcial (Routes + Utils)

Se ha extraído la lógica de negocio a `_utils.py`. `routes.py` queda como controlador puro:

```
backend/app/
├── __init__.py          (marca el paquete)
├── main.py              (FastAPI app + CORS middleware + router)
├── _utils.py            (lógica de negocio aislada)
│   ├── Modelos Pydantic (6 clases)
│   │   ├── FinancialMovement
│   │   ├── MetricsFacets
│   │   ├── MetricsSummaryItem
│   │   ├── TopCategoryItem
│   │   ├── MetricsComparison
│   │   └── MetricsAlert
│   ├── Lógica de negocio (11 funciones)
│   │   ├── _year_for_month(), _build_movement()
│   │   ├── generate_mock_movements()
│   │   ├── filter_movements_by_date(), filter_movements()
│   │   ├── ensure_chronological_order()
│   │   ├── build_metrics_facets()
│   │   ├── summarize_movements()
│   │   ├── build_top_categories()
│   │   ├── calculate_net_value()
│   │   └── detect_outcome_alerts()
│   └── Validación
│       ├── validate_date_range()
│       └── validate_year_month()
│
└── routes.py            (~60 líneas — solo controladores)
    ├── _get_mock_seed()         (lee env var MOCK_SEED)
    ├── _validate_dates_or_raise()  (HTTP 422 en fechas inválidas)
    ├── GET /health
    ├── GET /api/metrics
    ├── GET /api/metrics/b2b
    ├── GET /api/metrics/b2c
    ├── GET /api/metrics/facets
    ├── GET /api/metrics/summary
    ├── GET /api/metrics/categories/top
    ├── GET /api/metrics/comparison
    └── GET /api/metrics/alerts
```

---

## 4. Patrón de Componentes UI (shadcn/ui)

El frontend implementa el **sistema de design shadcn/ui** adaptado con Tailwind CSS v4:

| Componente | Uso | Variantes |
|-----------|-----|-----------|
| `Card` | Contenedor con borde redondeado, sombra, padding | — |
| `CardHeader` | Cabecera de card con grid layout | — |
| `CardTitle` | Título semibold | — |
| `CardDescription` | Descripción muted | — |
| `CardContent` | Contenido del card | — |
| `Skeleton` | Estado de carga con animate-pulse | — |
| `KPICard` | Card con icono, badge, label, value, helper text | `income`, `outcome`, `profit`, `profitPercent` |

### Variant Styles (KPICard)

| Variant | Badge | Icono | Uso |
|---------|-------|-------|-----|
| `income` | Verde | TrendingUp | Total Income |
| `outcome` | Rojo/ámbar | TrendingDown | Total Outcome |
| `profit` | Azul | DollarSign | Profit |
| `profitPercent` | Azul | BarChart2 | Profit Margin |

---

## 5. Patrón de Estados (Loading/Error/Empty/Data)

Cada componente visual maneja cuatro estados posibles:

```
                    ┌──────────┐
                    │  loading │ (true)
                    └────┬─────┘
                         │
                    ┌────▼─────┐
                    │  fetch   │
                    └────┬─────┘
                         │
              ┌──────────┼──────────┐
              ▼          ▼          ▼
        ┌─────────┐ ┌────────┐ ┌───────┐
        │  error  │ │  data  │ │ empty │
        │ (banner)│ │ (render)│ │(no-op)│
        └─────────┘ └────────┘ └───────┘
```

- **Loading**: `Skeleton` components (efecto `animate-pulse` de Tailwind).
- **Error**: Banner rojo con mensaje genérico más `console.error()` con el error original para debugging.
- **Data**: Render normal de cards y gráficos.
- **Empty**: Los gráficos muestran "No data available to display".

**Carencia actual**: No hay estado `error` detallado — el `.catch()` en `App.tsx` traga el error sin loguearlo (`console.error` ausente).

---

## 6. Conexión Frontend-Backend

| Mecanismo | Detalle | Configuración |
|-----------|---------|---------------|
| **Proxy Vite** | En desarrollo, Vite redirige `/api/*` a `http://backend:8000` | `vite.config.ts` |
| **Fetch directo** | Si `VITE_API_BASE_URL` está definida, se usa como base URL | `App.tsx` L13 |
| **Sin autenticación** | No hay headers de auth, API keys, ni tokens | — |
| **CORS restringido** | `allow_origins` desde `CORS_ORIGINS` env var, métodos `GET,POST`, headers `Content-Type` | `main.py` |

### Contrato API (interfaz entre frontend y backend)

```
GET /api/metrics → FinancialMovement[]
└── Tipos alineados manualmente entre:
    ├── backend: FinancialMovement (Pydantic BaseModel)
    └── frontend: FinancialMovement (TypeScript interface)
```

**Riesgo**: No hay generación automática de tipos — los contratos se mantienen a mano y pueden desincronizarse.

---

## 7. Generación de Datos Mock

La semilla se obtiene de `_get_mock_seed()` que lee `MOCK_SEED` del entorno (default `42`):

```
_get_mock_seed() → int (del env MOCK_SEED, default 42)
│
├── generate_mock_movements(seed) ← determinista
│   │
│   ├── random.seed(seed)  ← determinista
│   │
│   ├── Para cada mes (1..12):
│   │   ├── income_probability = random.uniform(0.45, 0.7)
│   │   └── 30 movimientos por mes:
│   │       ├── operation_type: "income" (si random < income_prob)
│   │       │   └── category: "sales" (90%) o "others" (10%)
│   │       │   └── amount: uniform(800, 12000)
│   │       └── "outcome" (si no)
│   │           └── category: random de OUTCOME_CATEGORIES
│   │           └── amount: uniform(500, 9000)
│   │       └── business_type: "B2B" (55%) o "B2C" (45%)
│   │
│   └── 360 movimientos ordenados por fecha
```

### Semilla configurable (`MOCK_SEED` env var)

- `_get_mock_seed()` se llama en cada endpoint.
- Cada llamada **regenera** los 360 movimientos desde cero.
- La semilla garantiza datos idénticos entre llamadas y entornos para un mismo valor.

---

## 8. Patrones de Código Observados

### Frontend

| Patrón | Uso | Ejemplo |
|--------|-----|---------|
| **Composición de componentes** | KPIRow compone 4 KPICard | `kpi-row.tsx` |
| **Importación directa de funciones** | Sin hooks personalizados | `App.tsx` importa `computeKPIs` |
| **fetch en useEffect** | Llamada única al montar App | `App.tsx` L24-38 |
| **Estados con null/string** | `loading: boolean`, `error: string\|null` | `App.tsx` |
| **shadcn/ui slots** | Atributos `data-slot="card"` | `card.tsx` |
| **CSS custom properties** | Variables OKLCH para colores | `index.css` |
| **Gráficos Recharts** | `LineChart` + ejes custom + tooltips | `income-outcome-chart.tsx` |

### Backend

| Patrón | Uso | Ejemplo |
|--------|-----|---------|
| **Type hints modernos** | `from __future__ import annotations`, `list[...]`, `\| None` | `routes.py` L1, L32 |
| **Pydantic v2 BaseModel** | Validación y serialización automática | `routes.py` L35-64 |
| **APIRouter** | Router modular incluido en app principal | `routes.py` L29, `main.py` L10 |
| **Query parameters** | Filtros opcionales y obligatorios | `routes.py` L225+ |
| **Funciones helper privadas** | Prefijo `_` en `_year_for_month`, `_build_movement` | `routes.py` L66, L80 |
| **Default dict para agregación** | `collections.defaultdict` para sumarizar | `routes.py` L161 |
| **Seed fijo** | `random.seed(seed)` para determinismo | `routes.py` L96 |

---

## 9. Endpoints API — Resumen

| Endpoint | Método | Parámetros | Respuesta | Uso en frontend |
|----------|--------|-------------|-----------|-----------------|
| `/health` | GET | — | `{"status": "ok"}` | No |
| `/api/metrics` | GET | `start_date`, `end_date`, `category`, `operation_type` | `FinancialMovement[]` | **Sí** (App.tsx) |
| `/api/metrics/b2b` | GET | `start_date`, `end_date`, `category`, `operation_type` | `FinancialMovement[]` (solo B2B) | No |
| `/api/metrics/b2c` | GET | `start_date`, `end_date`, `category`, `operation_type` | `FinancialMovement[]` (solo B2C) | No |
| `/api/metrics/facets` | GET | — | `MetricsFacets` | No |
| `/api/metrics/summary` | GET | `group_by`, `start_date`, `end_date`, `category`, `operation_type`, `business_type` | `MetricsSummaryItem[]` | No |
| `/api/metrics/categories/top` | GET | `operation_type`, `limit`, `start_date`, `end_date`, `business_type` | `TopCategoryItem[]` | No |
| `/api/metrics/comparison` | GET | `start_date`**, `end_date`**, `business_type` | `MetricsComparison` | No |
| `/api/metrics/alerts` | GET | `threshold`, `group_by`, `start_date`, `end_date`, `business_type` | `MetricsAlert[]` | No |

> **Nota**: El frontend solo consume `/api/metrics` — los otros 8 endpoints existen pero no tienen representación visual.

---

> **Documentación generada a partir del código fuente del repositorio.**
> Ver también: [`productContext.md`](./productContext.md), [`techContext.md`](./techContext.md), [`progress.md`](./progress.md).