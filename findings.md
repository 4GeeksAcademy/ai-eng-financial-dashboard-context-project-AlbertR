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

#### 2. **Backend Architecture: Monolithic Route-Based Design**
- **Archivo relevante:** [`/backend/app/routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/routes.py>)
- **Observación:** 400+ líneas de un archivo principal que contiene modelos Pydantic, lógica de negocio y rutas API. Incluye funciones de mock generation (`generate_mock_movements`), filtrado, agregación y análisis.
- **Patrón:** FastAPI sin separación entre modelos, servicios y controladores
- **Riesgo:** Dificulta testing unitario, reutilización de lógica y mantenimiento a escala
- **Regla Accionable:**
  - ✅ **Separar módulos:** Crear `app/models.py`, `app/services.py`, `app/schemas.py`
  - ✅ **Extraer lógica:** Funciones como `filter_movements`, `summarize_movements` → servicio de agregación
  - ✅ **Aislar mock data:** `generate_mock_movements` → `app/data/mock.py`

#### 3. **Frontend Type Safety with TypeScript + Multi-Level tsconfig**
- **Archivo relevante:** [`/frontend/tsconfig.json`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/tsconfig.json>) (múltiples configs: `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`)
- **Observación:** Configuración TypeScript segmentada pero no explícitamente documentada. Tipos compartidos en [`financial-types.ts`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/lib/financial-types.ts>) con `OperationType`, `Category`, `BusinessType` como literales.
- **Patrón:** Type-driven development con tipos centralizados
- **Riesgo:** Falta de sincronización de tipos entre frontend y backend
- **Regla Accionable:**
  - ✅ **Generar tipos desde backend:** Usar `pydantic-to-typescript` o `openapi-typescript` para auto-generar tipos frontend desde schemas backend
  - ✅ **Validar al fetch:** Integrar validación de runtime en frontend (ej: Zod, io-ts) para asegurar respuestas API cumplen tipos

#### 4. **CORS Configuration: Overly Permissive**
- **Archivo relevante:** [`/backend/app/main.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/main.py>)
- **Código:**
  ```python
  app.add_middleware(
      CORSMiddleware,
      allow_origins=["*"],  # ⚠️ RIESGO
      allow_credentials=True,
      allow_methods=["*"],
      allow_headers=["*"],
  )
  ```
- **Riesgo:** Permite cualquier origen (inseguro en producción). Combinado con `allow_credentials=True`, abre vulnerabilidades CSRF
- **Regla Accionable:**
  - ✅ **Usar variable de entorno:** `allow_origins = os.getenv("CORS_ORIGINS", "").split(",")`
  - ✅ **Especificar métodos:** `allow_methods=["GET", "POST"]` en lugar de `["*"]`
  - ✅ **Producción:** Listar origen específico (ej: `https://app.example.com`)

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

#### 1. **Frontend: Generic Error Message Hides Real Issues**
- **Archivo relevante:** [`/frontend/src/App.tsx`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/frontend/src/App.tsx>) línea 15-17
- **Código:**
  ```typescript
  .catch(() => {
    setError(
      "No se pudo cargar la informacion financiera. Revisa la API de backend.",
    );
  })
  ```
- **Problema:** No captura detalles del error (timeout, 500, CORS, red)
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

#### 2. **Backend: Missing Error Codes and Validation Response**
- **Archivo relevante:** [`/backend/app/routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/app/routes.py>)
- **Observación:** 
  - No hay manejo de excepciones explícito
  - Rutas no validan entrada (ej: `/api/metrics/comparison` requiere `start_date`, `end_date` pero no valida relación)
  - Sin docstrings de errores HTTP esperados
- **Riesgo:** Cliente no sabe qué falló (400 vs 500 vs 422)
- **Regla Accionable:**
  - ✅ **Validación clara:** Usar `Query(...)` constraints:
    ```python
    @router.get("/api/metrics/comparison")
    def get_metrics_comparison(
        start_date: date = Query(..., description="Must be before end_date"),
        end_date: date = Query(...),
    ):
        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail="start_date must be before end_date"
            )
    ```
  - ✅ **Documentar respuestas:** OpenAPI/Swagger con ejemplos de error
  - ✅ **Custom exceptions:** Crear `app/exceptions.py` con tipos de error

#### 3. **Testing: Limited Error Scenario Coverage**
- **Archivo relevante:** [`/backend/tests/test_routes.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/tests/test_routes.py>)
- **Observación:** Tests existentes verifican caminos felices, sin tests de error:
  - No hay test para `start_date > end_date`
  - No hay test para datos vacíos
  - No hay test para valores extremos de `limit` en top categories
- **Riesgo:** Bugs silenciosos en edge cases
- **Regla Accionable:**
  - ✅ **Añadir tests de error:**
    ```python
    def test_comparison_rejects_invalid_date_range():
        response = client.get(
            "/api/metrics/comparison",
            params={"start_date": "2024-12-31", "end_date": "2024-01-01"}
        )
        assert response.status_code == 400
    ```
  - ✅ **Parametrized tests:** `pytest.mark.parametrize` para múltiples escenarios
  - ✅ **Coverage minimum:** Mínimo 70% de ramas en rutas críticas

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

#### 2. **Backend: Minimal Test Suite, No Fixtures**
- **Archivo relevante:** [`/backend/tests/conftest.py`](</workspaces/ai-eng-financial-dashboard-context-project-AlbertR/backend/tests/conftest.py>)
- **Observación:** 
  - Solo 3 pruebas en `test_routes.py`
  - No hay fixtures compartidas (ej: datos mock pre-generados)
  - No hay tests para lógica de agregación (`summarize_movements`, `build_top_categories`)
- **Riesgo:** Cambios en lógica de negocios no se verifican
- **Regla Accionable:**
  - ✅ **Crear fixtures en conftest:**
    ```python
    @pytest.fixture
    def sample_movements():
        return [
            FinancialMovement(create_date=date(2024,1,1), amount=100, ...),
            ...
        ]
    ```
  - ✅ **Parametrized tests para funciones puras:**
    ```python
    @pytest.mark.parametrize("movements,expected_income", [
        ([...], 1500),
        ([...], 0),
    ])
    def test_calculate_income(movements, expected_income):
        ...
    ```
  - ✅ **Target:** Mínimo 10 tests de rutas API, 15 de lógica de servicios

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

#### 3. **TypeScript/ESLint Configuration: Not Leveraging Full Strictness**
- **Archivo relevante:** Proyecto usa TypeScript pero no hay evidencia de `strict: true`
- **Riesgo:** Tipos inseguros (`any`, implicit `any`) pueden introducir bugs
- **Regla Accionable:**
  - ✅ **Validar tsconfig.json:**
    ```json
    {
      "compilerOptions": {
        "strict": true,
        "noImplicitAny": true,
        "strictNullChecks": true,
        "strictFunctionTypes": true
      }
    }
    ```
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

| Categoría | Regla | Prioridad | Archivo(s) |
|-----------|-------|-----------|-----------|
| **Arquitectura** | Separar `app/models.py`, `app/services.py` en backend | Alta | `routes.py` |
| **Arquitectura** | Generar tipos frontend desde OpenAPI/Pydantic | Alta | `financial-types.ts` |
| **Arquitectura** | Remover `allow_origins=["*"]`, usar variable env | Crítica | `main.py` |
| **Naming** | Crear `date-utils.ts` para conversiones centralizadas | Media | `financial-utils.ts` |
| **Naming** | Usar `_privateFunction()` para funciones internas | Baja | `financial-utils.ts` |
| **Error Handling** | Capturar y clasificar errores en fetch | Alta | `App.tsx` |
| **Error Handling** | Validar `start_date < end_date` en rutas | Media | `routes.py` |
| **Testing** | Crear 10+ tests para lógica de agregación backend | Media | `test_routes.py` |
| **Testing** | Tests de componentes React con React Testing Library | Media | (nuevo) |
| **Testing** | Setup CI/CD con GitHub Actions | Alta | (nuevo: `.github/workflows/`) |
| **DX** | Crear `/docs/ARCHITECTURE.md` y `/docs/API.md` | Alta | (nuevo) |
| **DX** | Habilitar `strict: true` en TypeScript | Alta | `tsconfig.app.json` |
| **DX** | Crear `.env.example` y validar variables en startup | Media | (frontend + backend) |

---

## 🔍 Hallazgos Críticos de Seguridad

1. **CORS overly permissive** (`allow_origins=["*"]`): Vulnerabilidad CSRF en combinación con `allow_credentials=True`
2. **Date parsing sin validación**: Frontend recibe string, convierte manualmente sin validar formato
3. **Mock data con seed fijo**: Backend siempre devuelve mismos datos (ej: `seed=42`) — no es problema para dev pero confunde en testing
4. **Sin validación de rango de fechas**: Rutas como `/api/metrics/comparison` no validan que `start_date < end_date`

---

## 📝 Notas Finales

- **Fortalezas:** Separación clara entre frontend y backend, tipos bien definidos, composición modular en componentes
- **Oportunidades:** Modularizar backend, mejorar tests, documentar contratos, implementar CI/CD, validar seguridad de CORS
- **Siguiente paso:** Crear tickets para resolver reglas **Crítica** y **Alta** en orden, comenzando por CORS

