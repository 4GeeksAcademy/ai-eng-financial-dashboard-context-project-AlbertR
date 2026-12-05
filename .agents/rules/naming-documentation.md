# Naming & Documentation Standards — Financial Metrics Dashboard

## Nombre
**naming-documentation.md**

## Alcance
Convenciones de nomenclatura para tipos, funciones, variables y archivos en ambos stacks (TypeScript y Python). Estándares de documentación incluyendo JSDoc, docstrings y estructura de documentación del proyecto (`/docs/`). Aplica a todo archivo en `frontend/src/` y `backend/app/`.

## Justificación
Se identificaron múltiples inconsistencias de nomenclatura en el proyecto (hallazgos II.1 a II.4 en `findings.md`): representación de fechas (string vs Date) no documentada, terminología de tipos de operación (`income`/`outcome`) sin documentación formal, categorías hardcodeadas en múltiples archivos, y funciones privadas sin convención `_` prefix. La documentación general del proyecto es mínima, sin docstrings en funciones críticas ni estructura de documentación (`/docs/`).

---

## Guía Específica del Proyecto

### 1. Domain Language: Terminología Financiera

El proyecto usa terminología `income`/`outcome` consistente a través de todo el código. Esta decisión es válida pero debe documentarse explícitamente.

**Lenguaje oficial del dominio:**

| Término | Significado | Uso en código | Equivalente contable |
|----------|-------------|---------------|---------------------|
| `income` | Ingreso / revenue | `operation_type: "income"` | Credit (haber) |
| `outcome` | Egreso / gasto | `operation_type: "outcome"` | Debit (debe) |
| `profit` | Ganancia neta | `profit = totalIncome - totalOutcome` | Net income |
| `profitPercent` | Margen de ganancia | `profitPercent = (profit / totalIncome) * 100` | Profit margin |
| `create_date` | Fecha del movimiento | `create_date: date` (backend) / `string` (frontend) | Transaction date |
| `B2B` | Business to Business | `business_type: "B2B"` | — |
| `B2C` | Business to Consumer | `business_type: "B2C"` | — |

**Regla:** Si en el futuro se integra con sistemas contables externos, crear tabla de mapeo explícita:

```typescript
// frontend/src/lib/domain-mapping.ts (propuesta)
export const OPERATION_TYPE_MAP: Record<string, string> = {
  income: "credit",
  outcome: "debit",
} as const;
```

### 2. Nomenclatura de Tipos (TypeScript)

Basado en `financial-types.ts`:

```typescript
// ✅ CORRECTO — Convenciones actuales a mantener
export type OperationType = 'income' | 'outcome'       // PascalCase + literal union
export type Category = 'suppliers' | 'sales' | ...      // PascalCase
export type BusinessType = 'B2B' | 'B2C'                // PascalCase

export interface FinancialMovement { ... }              // PascalCase para interfaces
export interface KPIMetrics { ... }                     // Prefijo KPI para métricas
export interface MonthlyDataPoint { ... }                // Descriptivo + DataPoint
```

**Reglas:**
- **Tipos (type/interface):** PascalCase
- **Variables y propiedades:** camelCase
- **Literales de unión:** minúsculas con guiones cuando sea necesario (ej: `'income' | 'outcome'`)
- **Enums:** Nombres en PascalCase, valores en snake_case si se migra a `enum` real

### 3. Nomenclatura de Funciones

**Tabla de prefijos obligatorios:**

| Prefijo | Propósito | Ejemplo Real del Proyecto |
|----------|-----------|--------------------------|
| `compute*` | Cálculos/lógica de negocio | `computeKPIs(movements)`, `computeMonthlyData(movements)` |
| `format*` | Formateo a string | `formatCurrency(1234.56)` → `"$1,235"`, `formatPercent(15.555)` → `"15.6%"` |
| `to*` | Conversión entre tipos | `toYearMonthKey(date)` → `"2024-01"` |
| `fetch*` | Llamadas HTTP/API | `fetchFinancialData()` → `Promise<FinancialMovement[]>` |
| `parse*` | Parsing de strings | `parseMovementDate("2024-12-03")` → `Date` |
| `build*` | Construcción de objetos | `_buildMovement(month, prob, today)` → `FinancialMovement` |
| `generate*` | Generación de datos | `generate_mock_movements(seed)` → `list[FinancialMovement]` (seed desde `_get_mock_seed()`) |
| `filter*` | Filtrado de colecciones | `filter_movements(movements, start_date, end_date)` |
| `summarize*` | Agregación/resumen | `summarize_movements(movements, group_by="month")` |
| `_*` (underscore) | Función privada/interna | `_toYearMonthKey()`, `_buildMovement()` |

**Ejemplos reales a corregir:**

```typescript
// ❌ ACTUAL — función privada sin _
function toYearMonthKey(value: Date): string { ... }

// ✅ CORREGIDO
function _toYearMonthKey(value: Date): string { ... }
```

### 4. Nomenclatura de Archivos

| Tipo de Archivo | Convención | Ejemplos del Proyecto |
|-----------------|------------|----------------------|
| Utilidades/lib | `kebab-case.ts` | `financial-utils.ts`, `date-utils.ts`, `mock-data.ts` |
| Tipos | `kebab-case.ts` | `financial-types.ts` |
| Componentes React | `kebab-case.tsx` | `kpi-card.tsx`, `income-outcome-chart.tsx` |
| Tests | `nombre.test.ts` | `financial-utils.test.ts` |
| Backend Python | `snake_case.py` | `routes.py`, `services.py`, `models.py` |
| Backend tests | `test_nombre.py` | `test_routes.py`, `test_services.py` |
| Migraciones/modelos DB | `snake_case.py` | — (no aplica aún) |

### 5. Documentación: JSDoc (TypeScript)

**Toda función exportada en `lib/` debe tener JSDoc:**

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
export function computeKPIs(movements: FinancialMovement[]): KPIMetrics { ... }

/**
 * Formatea un valor numérico como moneda USD.
 * @param value - Valor numérico a formatear
 * @returns String formateado (ej: "$1,235")
 * @example
 *   formatCurrency(1234.56) // "$1,235"
 */
export function formatCurrency(value: number): string { ... }
```

### 6. Documentación: Docstrings (Python)

**Toda función pública en `backend/app/` debe tener docstring:**

```python
def filter_movements(
    movements: list[FinancialMovement],
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[FinancialMovement]:
    """
    Filter movements by optional date range.

    Parameters
    ----------
    movements : list[FinancialMovement]
        The full list of movements to filter.
    start_date : date | None
        Inclusive start date filter. If None, no lower bound.
    end_date : date | None
        Inclusive end date filter. If None, no upper bound.

    Returns
    -------
    list[FinancialMovement]
        Filtered movements sorted by create_date.

    Examples
    --------
    >>> movements = generate_mock_movements()  # seed=_get_mock_seed()
    >>> filtered = filter_movements(movements, date(2024, 6, 1), date(2024, 6, 30))
    >>> len(filtered)
    30
    """
    ...
```

### 7. Estructura de Documentación del Proyecto

Crear directorio `/docs/` con la siguiente estructura (pendiente):

```
docs/
├── ARCHITECTURE.md       # Visión general, diagramas de flujo
├── API.md                # Endpoints, ejemplos curl, respuestas
├── CONTRIBUTING.md       # Setup local, workflow de PR
├── DOMAIN-LANGUAGE.md    # Terminología financiera y mapeos
└── TROUBLESHOOTING.md    # Problemas comunes y soluciones
```

**Regla:** Toda nueva funcionalidad debe incluir actualización de la documentación relevante en `/docs/`.

### 8. Documentación de Endpoints API

Cada endpoint debe documentar:

```python
@router.get(
    "/api/metrics/comparison",
    summary="Compare metrics between two periods",
    description="Returns the aggregated outcome total for the current period and the previous "
                "period of the same length, along with absolute and percentage deltas.",
    responses={
        200: {
            "description": "Comparison result with delta",
            "model": MetricsComparison,
        },
        400: {
            "description": "Invalid date range (start_date > end_date)",
            "content": {
                "application/json": {
                    "example": {"detail": "start_date must be before end_date"}
                }
            },
        },
        422: {
            "description": "Missing required parameters",
        },
    },
)
def get_metrics_comparison(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    """
    Compare outcome totals between two periods.

    The previous period is calculated as the same length as the requested
    range, immediately preceding start_date.
    """
    ...
```

### 9. README — Quick Start

El README debe incluir (basado en hallazgo V.2):

````markdown
## Quick Start

### Using Docker (Recommended)
```bash
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs

### Local Setup
```bash
# Backend
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

### Troubleshooting
- `Port 5173 already in use?` → `lsof -i :5173` then `kill <PID>`
- `VITE_API_BASE_URL not configured?` → Copy `frontend/.env.example` to `frontend/.env.local`
````

---
*Basado en hallazgos de `findings.md` (II.1, II.2, II.3, II.4, V.1, V.2) y código verificado en todos los archivos del proyecto.*