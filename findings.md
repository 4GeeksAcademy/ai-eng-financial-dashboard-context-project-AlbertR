# Code Analysis & Architecture Review

**Repository:** 4GeeksAcademy/ai-eng-financial-dashboard-context-project-AlbertR  
**Date:** December 2026  
**Scope:** Frontend (React/TypeScript) + Backend (FastAPI/Python)

---

## 📋 Hallazgos Organizados

### I. ARQUITECTURA

#### 1. **Frontend Architecture: Presentational + Business Logic Layering**
- **Archivo relevante:** [`/frontend/src/lib/financial-utils.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-utils.ts>)
- **Observación:** La lógica de cálculo de KPIs (`computeKPIs`, `computeMonthlyData`) está separada del componente presentacional ([`/frontend/src/components/dashboard/kpi-card.tsx`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/components/dashboard/kpi-card.tsx>)). Esto permite reutilizar la lógica financiera en múltiples contextos.
- **Patrón:** Module-based separation: `lib/` (business logic) vs `components/` (UI)
- **Riesgo:** A medida que crece, sin una estructura clara de servicios/hooks, la lógica de negocio puede contaminar componentes.
- **Regla Accionable:**
  - ✅ **Mantener:** Separación entre `lib/` (business) y `components/` (UI)
  - ✅ **Crear custom hooks para estado:** Extraer `fetchFinancialData` en hook reutilizable (ej: `useFinancialMetrics`)
  - ✅ **Documentar interfaces:** Mantener tipos en `financial-types.ts` como contrato central

#### 2. **Backend Architecture: Separated Design (antes: Monolithic)** ✅ FIXED PARTIAL
- **Archivo relevante:** [`/backend/app/_utils.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/_utils.py>) + [`/backend/app/routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/routes.py>)
- **Observación:** ~391 líneas originalmente en `routes.py`. Ahora separado: `_utils.py` (~200 líneas) contiene modelos Pydantic + lógica de negocio + validación; `routes.py` (~60 líneas) solo controladores.
- **Patrón:** FastAPI con separación incipiente: `_utils.py` (modelos + lógica) + `routes.py` (controladores)
- **Riesgo (parcialmente mitigado):** La lógica está extraída, pero los modelos Pydantic están duplicados en `_utils.py` (no en `models.py` separado)
- **Regla Accionable:**
  - ✅ **Separar módulos:** Crear `app/models.py`, `app/services.py`, `app/schemas.py` — Parcialmente hecho en `_utils.py`
  - ✅ **Extraer lógica:** Funciones como `filter_movements`, `summarize_movements` → `_utils.py` ✅ HECHO
  - ✅ **Aislar mock data:** `generate_mock_movements` → `_utils.py` ✅ HECHO

#### 3. **Frontend Type Safety with TypeScript + Multi-Level tsconfig**
- **Archivo relevante:** [`/frontend/tsconfig.json`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/tsconfig.json>) (múltiples configs: `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`)
- **Observación:** Configuración TypeScript segmentada pero no explícitamente documentada. Tipos compartidos en [`financial-types.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-types.ts>) con `OperationType`, `Category`, `BusinessType` como literales.
- **Patrón:** Type-driven development con tipos centralizados
- **Riesgo:** Falta de sincronización de tipos entre frontend y backend
- **Regla Accionable:**
  - ✅ **Generar tipos desde backend:** Usar `pydantic-to-typescript` o `openapi-typescript` para auto-generar tipos frontend desde schemas backend
  - ✅ **Validar al fetch:** Integrar validación de runtime en frontend (ej: Zod, io-ts) para asegurar respuestas API cumplen tipos

#### 4. **CORS Configuration: Overly Permissive** ✅ FIXED
- **Archivo relevante:** [`/backend/app/main.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/main.py>)
- **Código (corregido):**
  ```python
  CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173")
  app.add_middleware(
      CORSMiddleware,
      allow_origins=CORS_ORIGINS.split(","),
      allow_credentials=True,
      allow_methods=["GET", "POST"],      # Solo lo que usa el frontend
      allow_headers=["Content-Type"],     # Solo lo necesario
  )
  ```
      allow_headers=["*"],
  )
  ```
- **Riesgo (corregido):** Ahora limitado a orígenes específicos vía variable de entorno. Métodos y headers restringidos.
- **Regla Accionable:**
  - ✅ **Usar variable de entorno:** `allow_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")` ✅ HECHO
  - ✅ **Especificar métodos:** `allow_methods=["GET", "POST"]` en lugar de `["*"]` ✅ HECHO
  - ✅ **Producción:** Listar origen específico (ej: `https://app.example.com`) vía `CORS_ORIGINS` env var

---

### II. NAMING & CONVENTIONS

#### 1. **Inconsistent Date Representation: String vs Date Objects**
- **Archivos relevantes:**
  - Backend [`routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/routes.py>): `create_date: date` (Python `date` object)
  - Frontend [`financial-types.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-types.ts>): `create_date: string // ISO date`
  - Frontend [`financial-utils.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-utils.ts>): `new Date(m.create_date)` conversión manual
- **Patrón inconsistente:** Backend serializa `date` a string ISO, frontend lo recibe como string y convierte a `Date`
- **Riesgo:** Conversiones repetidas, posibles errores de parsing si formato cambia
- **Regla Accionable:**
  - ✅ **Documentar contrato:** "API devuelve `create_date` siempre como string ISO 8601 (ej: `2024-12-03`)"
  - ✅ **Crear helper centralizado:** `frontend/src/lib/date-utils.ts` con función `parseMovementDate(isoString): Date`
  - ✅ **Backend:** Usar `ConfigDict` Pydantic para controlar serialización: `json_schema_extra = {"format": "date"}`

#### 2. **Operation Type Naming: `income`/`outcome` vs `credit`/`debit`**
- **Archivos relevantes:** 
  - Usado en: [`financial-types.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-types.ts>), [`routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/routes.py>), test suite
- **Observación:** Terminología de negocio (income/outcome) es clara pero no sigue convención contable (credit/debit)
- **Patrón:** Consistente dentro del proyecto, pero no es "accounting standard"
- **Riesgo:** Confusión si se integra con sistemas contables externos
- **Regla Accionable:**
  - ✅ **Mantener si es consistente:** Income/outcome es válido; documentarlo en `/docs/domain-language.md`
  - ✅ **Mapeo explícito:** Si se integra con GL (general ledger), crear tabla de mapeo: `{income → credit, outcome → debit}`
  - ✅ **Validar constantes:** Crear enums compartidas: `OperationType` debe ser fuente única de verdad

#### 3. **Category Enumeration: Hardcoded in Multiple Places**
- **Archivos relevantes:**
  - Backend [`routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/routes.py>) línea: `OUTCOME_CATEGORIES = ["suppliers", "operational", "administrative", "others"]`
  - Frontend [`financial-types.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-types.ts>): `type Category = 'suppliers' | 'sales' | ...`
  - Mock data [`mock-data.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/mock-data.ts>): valores hardcodeados
- **Riesgo:** Cambio de categorías requiere actualizar múltiples archivos; posible inconsistencia
- **Regla Accionable:**
  - ✅ **Crear constantes compartidas:** Backend endpoint `/api/facets` ya devuelve categorías disponibles
  - ✅ **Frontend consume facetas:** Usar `MetricsFacets.categories` en validación, no hardcodear
  - ✅ **Validación en Pydantic:** `Category` debe validarse contra lista central

#### 4. **Function Naming: Ambiguous Prefixes**
- **Archivo relevante:** [`financial-utils.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-utils.ts>)
- **Observación:** Funciones como `toYearMonthKey()`, `formatMonthYearLabel()` son privadas pero no usan convención
- **Patrón:** Mezcla de `to*` (conversion), `format*` (string), `compute*` (calculation)
- **Riesgo:** Falta de claridad sobre si función modifica estado o devuelve valor
- **Regla Accionable:**
  - ✅ **Nomenclatura consistente:**
    - `format*` → salida string (ej: `formatCurrency`)
    - `compute*` → cálculos (ej: `computeKPIs`)
    - `to*` → conversiones/mapeos (ej: `toYearMonthKey`)
  - ✅ **Privadas con `_` prefix:** Marcar funciones internas: `_toYearMonthKey()`
  - ✅ **Documentar contratos:** JSDoc con tipos, ejemplos

---

### III. ERROR HANDLING

#### 1. **Frontend: Generic Error Message Hides Real Issues** ✅ FIXED
- **Archivo relevante:** [`/frontend/src/App.tsx`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/App.tsx>) línea 15-17
- **Código (corregido):**
  ```typescript
  .catch((err: unknown) => {
    const message = err instanceof Error ? err.message : "Unknown...";
    console.error("[App] fetchFinancialData failed:", message);
    setError(
      "No se pudo cargar la informacion financiera. Revisa la API de backend.",
    );
  })
  ```
- **Problema (corregido):** Ahora captura el mensaje de error real y lo registra con `console.error`
- **Riesgo:** Debugging difícil en producción
- **Regla Accionable:**
  - ✅ **Capturar y log error:** 
    ```typescript
    .catch((err) => {
      console.error("FetchError:", err.message, err.status);
      setError(determineUserMessage(err));
    })
    ```
  - ✅ **Crear error classifier:** 
    ```typescript
    function determineUserMessage(err: Error): string {
      if (err instanceof TypeError) return "Conexión perdida. Verifica tu red.";
      if (err.status === 401) return "No autorizado. Recarga la página.";
      return "Error inesperado. Contacta soporte.";
    }
    ```
  - ✅ **Integrar error tracking:** Sentry o similar para capturar errores en prod

#### 2. **Backend: Missing Error Codes and Validation Response** ✅ FIXED PARCIAL
- **Archivo relevante:** [`/backend/app/_utils.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/_utils.py>)
- **Observación (mejorado):** 
  - Validación de fechas implementada: `validate_date_range()` y `validate_year_month()` en `_utils.py`
  - Endpoints llaman a `_validate_dates_or_raise()` que retorna HTTP 422 si `start_date > end_date`
  - 8 tests nuevos cubren validación de fechas
- **Riesgo (parcialmente mitigado):** Validación presente, pero sin `responses={}` en decoradores OpenAPI
- **Riesgo (corregido):** Cliente ahora sabe qué falló (422 vs 500)
- **Regla Accionable:**
  - ✅ **Validación clara:** Usar `_validate_dates_or_raise()` con HTTP 422 ✅ HECHO
  - ✅ **Documentar respuestas:** OpenAPI/Swagger con ejemplos de error — Pendiente
  - ✅ **Custom exceptions:** Crear `app/exceptions.py` con tipos de error — Pendiente

#### 3. **Testing: Limited Error Scenario Coverage** ✅ FIXED PARCIAL
- **Archivo relevante:** [`/backend/tests/test_routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/tests/test_routes.py>)
- **Observación (mejorado):** Tests existentes ahora incluyen 8 tests de validación de fechas:
  - `validate_date_range` (5 tests: invalid order, none, valid order, same day)
  - `validate_year_month` (2 tests: valid, invalid formats)
  - HTTP 422 integration tests (2 tests: /api/metrics, /api/metrics/comparison)
- **Riesgo (parcialmente mitigado):** Ahora hay cobertura de error para fechas, pero faltan tests para valores extremos de `limit`, datos vacíos, etc.
- **Regla Accionable:**
  - ✅ **Añadir tests de error:** 8 tests nuevos añadidos para validación de fechas ✅ HECHO
  - ✅ **Parametrized tests:** Usar `pytest.mark.parametrize` ✅ HECHO en tests de validación
  - ✅ **Coverage minimum:** 23 tests total, cubriendo validación de entrada — Parcialmente hecho

---

### IV. TESTING

#### 1. **Frontend: Good Unit Tests, Missing Integration Tests**
- **Archivo relevante:** [`/frontend/src/lib/financial-utils.test.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-utils.test.ts>)
- **Fortalezas:**
  - Pruebas unitarias claras para `computeKPIs`, `computeMonthlyData`
  - Casos de borde documentados (ej: "returns 0 profitPercent when there is no income")
  - Uso de tipos (sample data bien tipado)
- **Debilidades:**
  - No hay tests de componentes React (snapshot o interaction)
  - No hay tests de integración (fetch + UI)
  - No hay tests de performance para grandes datasets
- **Riesgo:** Cambios en componentes puede romper UI sin detección
- **Regla Accionable:**
  - ✅ **Añadir component tests:** Vitest + React Testing Library
    ```typescript
    it("displays error message on API failure", async () => {
      vi.mocked(fetch).mockRejectedValueOnce(new Error("API down"));
      render(<App />);
      expect(await screen.findByText(/Revisa la API/)).toBeInTheDocument();
    });
    ```
  - ✅ **Performance tests:** Benchmark `computeMonthlyData` con 10k movimientos
  - ✅ **Coverage target:** Mínimo 70% (actual: desconocido, revisar con `npm run test:coverage`)

#### 2. **Backend: Expanded Test Suite (antes: Minimal)** ✅ FIXED PARCIAL
- **Archivo relevante:** [`/backend/tests/conftest.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/tests/conftest.py>)
- **Observación:** 
  - Actualmente **23 pruebas** en `test_routes.py` (15 happy path + 8 validación de fechas)
  - `conftest.py` existe pero no define fixtures pytest (solo ajusta `sys.path`)
  - Tests de validación importan helper de `app._utils`
- **Riesgo (parcialmente mitigado):** Más cobertura, pero sin fixtures pytest ni tests para lógica de agregación
- **Regla Accionable:**
  - ✅ **Crear fixtures en conftest:** Pendiente
  - ✅ **Parametrized tests para funciones puras:** ✅ HECHO en validación de fechas
  - ✅ **Target:** Mínimo 10 tests de rutas API, 15 de lógica de servicios — 23 tests API alcanzados

#### 3. **CI/CD Integration: No GitHub Actions Observable**
- **Observación:** No hay `.github/workflows/` visible en repo
- **Riesgo:** Tests no se ejecutan automáticamente en PRs
- **Regla Accionable:**
  - ✅ **Crear workflow:** `.github/workflows/test.yml`
    ```yaml
    on: [push, pull_request]
    jobs:
      test:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v3
          - name: Setup Node
            uses: actions/setup-node@v3
            with:
              node-version: 18
          - run: npm ci && npm run test
          - run: npm run lint
    ```
  - ✅ **Backend CI:** Setup Python, pytest, coverage
  - ✅ **Coverage reporting:** Codecov o similar

---

### V. DEVELOPER EXPERIENCE (DX)

#### 1. **Documentation: Minimal**
- **Archivos existentes:** 
  - [`README.md`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/README.md>) básico
  - [`verification.md`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/verification.md>) de verificación
  - Sin docstrings en funciones críticas
- **Riesgo:** Nuevos desarrolladores no entienden arquitectura, tipos de datos, o cómo ejecutar localmente
- **Regla Accionable:**
  - ✅ **Crear `/docs` estructura:**
    ```
    docs/
      ├── ARCHITECTURE.md        # Visión general, diagramas
      ├── API.md                 # Endpoints, ejemplos curl
      ├── CONTRIBUTING.md        # Setup local, workflow PR
      ├── TYPES.md              # Explicar tipos de datos, contratos
      └── TROUBLESHOOTING.md     # Problemas comunes
    ```
  - ✅ **Docstrings en funciones críticas:**
    ```typescript
    /**
     * Calcula KPIs agregados a partir de movimientos financieros.
     * @param movements - Array de movimientos (income/outcome)
     * @returns KPIMetrics con totales e indicadores
     * @throws No lanza; retorna 0 si array vacío
     * @example
     *   const kpi = computeKPIs(movements);
     *   console.log(kpi.profitPercent); // 83.33
     */
    export function computeKPIs(movements: FinancialMovement[]): KPIMetrics
    ```
  - ✅ **API spec:** OpenAPI/Swagger en backend (`/docs` en FastAPI)

#### 2. **Local Development Setup: Docker-Compose pero Sin Instrucciones Claras**
- **Archivo observado:** [`docker-compose.yml`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/docker-compose.yml>)
- **Riesgo:** Desarrolladores no saben si usar Docker o setup local
- **Regla Accionable:**
  - ✅ **README section:** "Quick Start" con pasos:
    ```markdown
    ## Quick Start
    
    ### Using Docker (Recommended)
    1. `docker-compose up --build`
    2. Frontend: http://localhost:5173
    3. Backend: http://localhost:8000/docs
    
    ### Local Setup
    1. Backend: `cd backend && pip install -r requirements.txt && python -m uvicorn app.main:app --reload`
    2. Frontend: `cd frontend && npm install && npm run dev`
    ```
  - ✅ **Environment variables:** Crear `.env.example` con valores necesarios
  - ✅ **Troubleshooting:** "Port 5173 already in use?" → "Kill process: lsof -i :5173"

#### 3. **TypeScript/ESLint Configuration: Now Using Strict Mode**
- **Archivo relevante:** `tsconfig.app.json` y `tsconfig.node.json`
- **Observación:** `strict: true` ya está habilitado (corregido recientemente). Sin errores de compilación.
- **Riesgo (mitigado):** El modo estricto previene `any` implícitos y null checks inseguros.
- **Regla Accionable:**
  - ✅ **Mantener:** `strict: true` en ambos tsconfigs
  - ✅ **Linting:** ESLint con `@typescript-eslint/no-explicit-any`
  - ✅ **Pre-commit:** Usar `husky` + `lint-staged` para validar antes de commit

#### 4. **Environment Configuration: Vague API_BASE_URL**
- **Archivo relevante:** [`/frontend/src/App.tsx`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/App.tsx>) línea 10
- **Código:** `const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";`
- **Riesgo:** Default vacío puede pasar desapercibido; requests van a path relativo
- **Regla Accionable:**
  - ✅ **Validar en inicio:**
    ```typescript
    if (!API_BASE_URL) {
      throw new Error(
        "VITE_API_BASE_URL not configured. Set it in .env.local"
      );
    }
    ```
  - ✅ **Crear `.env.example`:**
    ```
    VITE_API_BASE_URL=http://localhost:8000
    ```
  - ✅ **Documentar en README**

---

## 🎯 Resumen de Reglas Clave

| Categoría | Regla | Prioridad | Archivo(s) | Estado |
|-----------|-------|-----------|-----------|--------|
| **Arquitectura** | Separar `app/models.py`, `app/services.py` en backend | Alta | `routes.py` → `_utils.py` | ✅ Parcial |
| **Arquitectura** | Generar tipos frontend desde OpenAPI/Pydantic | Alta | `financial-types.ts` | ❌ Pendiente |
| **Arquitectura** | Remover `allow_origins=["*"]`, usar variable env | Crítica | `main.py` | ✅ HECHO |
| **Naming** | Crear `date-utils.ts` para conversiones centralizadas | Media | `financial-utils.ts` | ❌ Pendiente |
| **Naming** | Usar `_privateFunction()` para funciones internas | Baja | `financial-utils.ts` | ❌ Pendiente |
| **Error Handling** | Capturar y clasificar errores en fetch | Alta | `App.tsx` | ✅ HECHO |
| **Error Handling** | Validar `start_date < end_date` en rutas | Media | `routes.py` | ✅ HECHO |
| **Testing** | Crear 10+ tests para lógica de agregación backend | Media | `test_routes.py` | ✅ Parcial (8 nuevos) |
| **Testing** | Tests de componentes React con React Testing Library | Media | (nuevo) | ❌ Pendiente |
| **Testing** | Setup CI/CD con GitHub Actions | Alta | (nuevo: `.github/workflows/`) | ❌ Pendiente |
| **DX** | Crear `/docs/ARCHITECTURE.md` y `/docs/API.md` | Alta | (nuevo) | ❌ Pendiente |
| **DX** | Habilitar `strict: true` en TypeScript | Alta | `tsconfig.app.json` | ✅ HECHO |
| **DX** | Crear `.env.example` y validar variables en startup | Media | (frontend + backend) | ✅ Parcial (backend listo) |

---

## 🔍 Hallazgos Críticos de Seguridad

1. ~~**CORS overly permissive** (`allow_origins=["*"]`): Vulnerabilidad CSRF en combinación con `allow_credentials=True`~~ ✅ Corregido — vía `CORS_ORIGINS` env var + métodos GET/POST + header Content-Type
2. **Date parsing sin validación**: Frontend recibe string, convierte manualmente sin validar formato
3. ~~**Mock data con seed fijo**: Backend siempre devuelve mismos datos (ej: `seed=42`) — no es problema para dev pero confunde en testing~~ ✅ Corregido — `_get_mock_seed()` lee `MOCK_SEED` env var
4. ~~**Sin validación de rango de fechas**: Rutas como `/api/metrics/comparison` no validan que `start_date < end_date`~~ ✅ Corregido — `_validate_dates_or_raise()` retorna HTTP 422

---

## 📝 Notas Finales

- **Fortalezas:** Separación clara entre frontend y backend, tipos bien definidos, composición modular en componentes
- **Oportunidades:** Modularizar backend, mejorar tests, documentar contratos, implementar CI/CD, validar seguridad de CORS
- **Siguiente paso:** Crear tickets para resolver reglas **Crítica** y **Alta** en orden, comenzando por CORS

