# Product Context — Financial Metrics Dashboard

> **Última actualización:** Diciembre 2026
> **Fuente:** Análisis del código fuente del repositorio (`findings.md`, `ANALYSIS_SUMMARY.md`, `verification.md`)

---

## 1. ¿Qué hace la aplicación?

Es un **dashboard financiero (panel de métricas)** que genera datos mock aleatorios pero deterministas (semilla configurable vía `MOCK_SEED` env var, default `42`) para visualizar **ingresos/egresos** de un año completo. No consume una base de datos real ni una API externa; todo el dato es sintético.

## 2. Funcionalidad principal

### Backend (API REST — FastAPI)
- **9 endpoints REST** que permiten consultar, filtrar y analizar movimientos financieros mock:
  - `GET /health` → Health check simple.
  - `GET /api/metrics` → Lista completa de movimientos financieros, filtrable por `start_date`, `end_date`, `category`, `operation_type`.
  - `GET /api/metrics/b2b` → Solo movimientos B2B (con los mismos filtros).
  - `GET /api/metrics/b2c` → Solo movimientos B2C (con los mismos filtros).
  - `GET /api/metrics/facets` → Devuelve las facetas disponibles para filtrar: tipos de operación, tipos de negocio, categorías, rango de fechas.
  - `GET /api/metrics/summary` → Resumen agrupado por `day`/`week`/`month` con income/outcome/net.
  - `GET /api/metrics/categories/top` → Top N categorías por tipo de operación.
  - `GET /api/metrics/comparison` → Comparación entre período actual y anterior con delta absoluto y porcentual.
  - `GET /api/metrics/alerts` → Alertas de gasto anómalo en un período respecto a la media histórica.

- **Modelos Pydantic**: `FinancialMovement`, `MetricsFacets`, `MetricsSummaryItem`, `TopCategoryItem`, `MetricsComparison`, `MetricsAlert`.
- **Generación de datos**: `generate_mock_movements(seed)` con semilla desde `_get_mock_seed()` (lee `MOCK_SEED` env var, default 42) produce **360 movimientos** (30 por mes × 12 meses) con valores pseudoaleatorios deterministas.
- **Backend tests**: 23 tests con `pytest` + `TestClient` (15 happy path + 8 validación de fechas).

### Frontend (Interfaz React + TypeScript)
- **Punto de entrada**: `main.tsx` monta `<App />` en el elemento `#root`.
- **Componente App** (`App.tsx`): Obtiene datos de `/api/metrics` mediante fetch, llama a funciones de negocio (`computeKPIs`, `computeMonthlyData`) y renderiza:
  1. **DashboardHeader** → Título "Financial Overview" con badge que muestra el período (ej: "2024 — Full Year").
  2. **KPIRow** → 4 KPICards en grid responsive (1 columna móvil → 2 tablet → 4 escritorio):
     - **Total Income** → Ingresos acumulados.
     - **Total Outcome** → Egresos acumulados.
     - **Profit** → Ganancia neta (Income - Outcome).
     - **Profit Margin** → Margen de ganancia como porcentaje del income.
  3. **IncomeOutcomeChart** → Gráfico de líneas (Recharts) mostrando ingresos vs egresos por mes.
  4. **ProfitPercentChart** → Gráfico de líneas mostrando el margen de ganancia % mensual.

- **Estados UI**: Cada componente maneja `loading` (esqueleto con `Skeleton`) y `error` (banner rojo con mensaje genérico).
- **Tipos compartidos**: `financial-types.ts` (centralizado) — `FinancialMovement`, `KPIMetrics`, `MonthlyDataPoint`.
- **Mock data estática**: `mock-data.ts` con 57 movimientos mock de 2024 (no se usa en la App principal, disponible para tests/desarrollo offline).
- **Frontend tests**: 3 suites unitarias con Vitest (`computeKPIs`, `computeMonthlyData`, `formatters`).

## 3. Usuarios objetivo

El README posiciona esto como un proyecto educativo de 4Geeks Academy para estudiantes de **AI Engineering** y **Full-Stack Development**. No está orientado a producción real; es un ejercicio de:

- Análisis y revisión de código con agentes de IA.
- Documentación de reglas y memory bank.
- Refactorización supervisada.

## 4. Limitaciones actuales (deuda funcional)

| Aspecto | Detalle | Evidencia | Estado |
|---------|---------|-----------|:------:|
| **Datos ficticios** | No hay conexión a base de datos ni API externa — todo es generado con `random.seed` | `_utils.py` | ❌ |
| **Sin autenticación** | Cero middleware de auth, no hay usuarios ni sesiones | `main.py` | ❌ |
| **Seed configurable** | `MOCK_SEED` vía env var con default 42 | `routes.py` `_get_mock_seed()` | ✅ |
| **CORS restringido** | `allow_origins` por env var, métodos `GET,POST`, headers `Content-Type` | `main.py` | ✅ |
| **Validación fechas** | `start_date > end_date` → HTTP 422 | `routes.py` `_validate_dates_or_raise()` | ✅ |
| **Período fijo** | Los datos siempre representan el año completo anterior al actual | `_utils.py` `_year_for_month()` | ❌ |
| **Sin caché** | Cada request regenera los 360 movimientos — sin memoización ni cache | `_utils.py` | ❌ |
| **UI informativa** | Solo lectura — no permite crear/editar/eliminar movimientos | `App.tsx` | ❌ |
| **Sin exportación** | No hay opción de descargar datos (CSV, PDF, etc.) | — | ❌ |

## 5. Stack de funcionalidades por capa

```
┌─────────────────────────────────────────────────────┐
│                   FRONTEND (React 19)                │
│  App.tsx (fetch → computeKPIs → render components)  │
│  ├─ DashboardHeader     (título + badge período)    │
│  ├─ KPIRow              (4 KPICards con esqueleto)   │
│  ├─ IncomeOutcomeChart  (Recharts LineChart)         │
│  └─ ProfitPercentChart  (Recharts LineChart)         │
│  lib/ → financial-utils.ts (lógica de negocio)       │
│  lib/ → financial-types.ts (contrato de datos)       │
├─────────────────────────────────────────────────────┤
│  VITE PROXY (/api → http://backend:8000)            │
│  └─ changeOrigin: true                              │
├─────────────────────────────────────────────────────┤
│                  BACKEND (FastAPI)                   │
│  _utils.py (modelos + lógica + validación)          │
│  routes.py (9 endpoints — solo controladores)       │
│  └─ generate_mock_movements(seed=_get_mock_seed())  │
│      → 360 records desde MOCK_SEED env var          │
│  main.py (CORS restringido + include_router)        │
└─────────────────────────────────────────────────────┘
```

## 6. Flujo de usuario (happy path)

1. Usuario abre `http://localhost:5173`.
2. `main.tsx` monta `<App />` en el elemento `#root` mediante `createRoot`.
3. `App.tsx` ejecuta `fetchFinancialData()` → GET `/api/metrics` (Vite proxy → backend:8000).
4. Backend recibe request → ejecuta `generate_mock_movements(seed=_get_mock_seed())` → 360 movimientos → filtra (sin filtros = todos) → responde JSON.
5. Frontend recibe JSON → `computeKPIs(movements)` + `computeMonthlyData(movements)` + `computePeriodLabel(movements)`.
6. Se renderizan los 4 componentes con datos reales.
7. Usuario visualiza KPI cards y gráficos de líneas.

---

> **Documentación generada a partir del código fuente del repositorio.**
> Ver también: [`techContext.md`](./techContext.md), [`systemPatterns.md`](./systemPatterns.md), [`progress.md`](./progress.md).