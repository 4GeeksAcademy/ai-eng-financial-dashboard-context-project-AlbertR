# Skill: Project Overview — Financial Metrics Dashboard

> **Propósito:** Proporcionar a cualquier agente IA una visión general rápida de la arquitectura, stack tecnológico, estructura de directorios y convenciones del proyecto para que pueda trabajar de forma eficiente sin tener que inspeccionar cada archivo desde cero.

---

## ¿Qué es este proyecto?

Un **dashboard financiero (panel de métricas)** con frontend en React + TypeScript y backend en FastAPI (Python). Genera datos mock deterministas (semilla configurable vía `MOCK_SEED` env var, default `42`) para visualizar ingresos/egresos de un año completo. Es un proyecto educativo de 4Geeks Academy para estudiantes de AI Engineering y Full-Stack Development.

---

## Stack Tecnológico

| Capa | Tecnología | Versión |
|------|-----------|---------|
| **Frontend** | React + TypeScript + Vite | React 19, TypeScript ~6.0, Vite 8 |
| **Backend** | Python + FastAPI + Uvicorn | Python 3.13, FastAPI última |
| **Testing Backend** | pytest + httpx + pytest-cov | — |
| **Testing Frontend** | Vitest + @testing-library/react (futuro) | Vitest ~4.1 |
| **UI Toolkit** | Tailwind CSS v4 + shadcn/ui + Recharts 3 | — |
| **Contenedores** | Docker Compose (2 servicios) | node:24-alpine + python:3.13-slim |
| **Tooling** | ESLint, TypeScript strict mode | — |

---

## Estructura de Directorios

```
/
├── docker-compose.yml          # Orquestación frontend + backend
├── AGENTS.md                   # Guía para agentes IA
├── README.md / README.es.md    # Documentación principal
├── findings.md                 # Hallazgos de análisis de código
├── verification.md             # Verificación de reglas vs código real
├── ANALYSIS_SUMMARY.md         # Resumen ejecutivo de análisis
│
├── .agents/
│   ├── rules/                  # Reglas de convenciones (6 archivos)
│   │   ├── backend-conventions.md
│   │   ├── frontend-structure.md
│   │   ├── security-environment.md
│   │   ├── testing-standards.md
│   │   ├── naming-documentation.md
│   │   └── git-workflow.md
│   └── skills/                 # Skills para agentes (este archivo)
│
├── memory-bank/                # Memoria del proyecto
│   ├── productContext.md
│   ├── techContext.md
│   ├── systemPatterns.md
│   └── progress.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example              # CORS_ORIGINS + MOCK_SEED
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py               # App FastAPI (CORS via env var, router)
│   │   ├── _utils.py             # ~200 líneas: modelos Pydantic + lógica + validación
│   │   └── routes.py             # ~60 líneas: solo endpoints (controladores)
│   └── tests/
│       ├── conftest.py           # Config path (sin fixtures aún)
│       └── test_routes.py       # 23 tests (15 happy path + 8 validación)
│
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── vite.config.ts           # Proxy /api → backend:8000
    ├── tsconfig.json / tsconfig.app.json / tsconfig.node.json
    ├── components.json          # Config shadcn/ui
    ├── index.html
    ├── public/
    └── src/
        ├── main.tsx             # Punto de entrada
        ├── App.tsx              # Orquestador principal
        ├── index.css            # Tailwind + tema oscuro
        ├── lib/
        │   ├── financial-types.ts      # Tipos compartidos (contrato)
        │   ├── financial-utils.ts      # Lógica de negocio
        │   ├── financial-utils.test.ts # Tests unitarios
        │   ├── mock-data.ts            # Mock data offline (57 registros)
        │   └── utils.ts                # Helper cn() para shadcn/ui
        └── components/
            ├── dashboard/
            │   ├── dashboard-header.tsx
            │   ├── kpi-row.tsx
            │   ├── kpi-card.tsx
            │   ├── income-outcome-chart.tsx
            │   └── profit-percent-chart.tsx
            └── ui/
                ├── card.tsx            # shadcn/ui Card
                └── skeleton.tsx        # shadcn/ui Skeleton
```

---

## API REST — Endpoints (Backend FastAPI)

| Método | Ruta | Descripción | Parámetros Clave |
|--------|------|-------------|-------------------|
| GET | `/health` | Health check | — |
| GET | `/api/metrics` | Lista de movimientos | `start_date`, `end_date`, `category`, `operation_type` |
| GET | `/api/metrics/b2b` | Solo B2B | Mismos filtros que /api/metrics |
| GET | `/api/metrics/b2c` | Solo B2C | Mismos filtros que /api/metrics |
| GET | `/api/metrics/facets` | Facetas disponibles | — |
| GET | `/api/metrics/summary` | Resumen agrupado | `group_by` (day/week/month), `business_type` |
| GET | `/api/metrics/categories/top` | Top categorías | `operation_type`, `limit` (1-20), `business_type` |
| GET | `/api/metrics/comparison` | Comparación períodos | `start_date`, `end_date` (requeridos), `business_type` |
| GET | `/api/metrics/alerts` | Alertas de gasto | `threshold`, `group_by`, `business_type` |

---

## Convenciones Clave (Resumen)

### Backend (Python)
- **Type hints modernos:** `from __future__ import annotations`, `list[...]`, `| None`
- **Modelos:** Pydantic `BaseModel` con tipos `date`, `float`, `Literal`
- **Seed configurable:** `_get_mock_seed()` lee `MOCK_SEED` env var (default 42) — 360 movimientos deterministas
- **Separación clara:** `_utils.py` (modelos + lógica + validación) vs `routes.py` (solo controladores)
- **Validación de fechas:** `validate_date_range()` y `validate_year_month()` en `_utils.py`, HTTP 422 si start > end

### Frontend (TypeScript/React)
- **Tipos centralizados** en `financial-types.ts` — fuente única de verdad
- **Separación:** `lib/` (lógica) vs `components/` (UI) — `lib/` nunca importa de `components/`
- **Strict mode:** `strict: true` en tsconfig
- **Convención de funciones:** `compute*` (cálculos), `format*` (strings), `_*` (privadas)
- **shadcn/ui:** Cards con slots, border, shadow via `@/components/ui/card`

### Testing
- **Backend:** pytest + TestClient (FastAPI) — 23 tests (15 happy path + 8 validación)
- **Frontend:** Vitest — 3 suites (computeKPIs, computeMonthlyData, formatters)
- **Cobertura actual:** ~70% backend (happy path + validación de errores), ~40% frontend

---

## Puerto de Datos (Data Flow Típico)

```
Navegador → Frontend:5173
  → fetch("/api/metrics")
    → Vite proxy → Backend:8000
      → _get_mock_seed() del env MOCK_SEED → generate_mock_movements(seed) → 360 registros
      → _validate_dates_or_raise(start_date, end_date) → HTTP 422 si inválido
      → filter_movements(...)
      → JSON response
    → computeKPIs(movements)
    → computeMonthlyData(movements)
    → render KPIRow, IncomeOutcomeChart, ProfitPercentChart
```

---

## Deudas Técnicas (Diciembre 2026 — Estado Actual)

| # | Problema | Archivo | Prioridad | Estado |
|---|----------|---------|-----------|--------|
| 1 | CORS abierto (`["*"]` + `allow_credentials=True`) | ~~`main.py`~~ → ✅ Corregido: `CORS_ORIGINS` env var | ~~🔴 Crítico~~ | ✅ Resuelto |
| 2 | Sin validación `start_date > end_date` | ~~`routes.py`~~ → ✅ Corregido: `validate_date_range()` en `_utils.py` | ~~🟠 Alto~~ | ✅ Resuelto |
| 3 | Error handling genérico sin console.error | `App.tsx` | 🟠 Alto | 🔴 Pendiente |
| 4 | Backend monolítico (~391 líneas) | ~~`routes.py`~~ → ✅ Refactorizado: `_utils.py` (~200 líneas) + `routes.py` (~60 líneas) | ~~🟠 Alto~~ | ✅ Resuelto |
| 5 | Sin tests de error (0/15) | ~~`test_routes.py`~~ → ✅ **8 tests de validación** (23 totales) | ~~🟡 Medio~~ | ✅ Resuelto |
| 6 | Sin carpeta `/docs/` | raíz | 🟡 Medio | 🔴 Pendiente |
| 7 | Sin CI/CD (GitHub Actions) | — | 🟠 Alto | 🔴 Pendiente |

> Para detalles completos, ver `findings.md`, `ANALYSIS_SUMMARY.md` y las reglas en `.agents/rules/`.

---

## Cómo Ejecutar

```bash
# Con Docker (recomendado)
docker compose up --build

# Frontend: http://localhost:5173
# Backend:  http://localhost:8000
# API docs: http://localhost:8000/docs
```

```bash
# Sin Docker
# Backend:
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload

# Frontend:
cd frontend && npm install && npm run dev
```

---

## Guía Rápida para Agentes

1. **Antes de modificar código**, revisar:
   - `.agents/rules/` — convenciones del proyecto
   - `memory-bank/` — contexto y progreso
   
2. **Para entender la arquitectura**, leer:
   - `memory-bank/systemPatterns.md`
   - `memory-bank/productContext.md`

3. **Para estado actual y deuda técnica**, consultar:
   - `memory-bank/progress.md`
   - `findings.md` (análisis detallado)
   - `verification.md` (verificación reglas vs código)

4. **Stack y tecnologías** en `memory-bank/techContext.md`

---

> **Skill creado:** Diciembre 2026  
> **Mantenimiento:** Actualizar este skill cuando cambie la estructura del proyecto, se añadan endpoints, o se modifique el stack tecnológico.