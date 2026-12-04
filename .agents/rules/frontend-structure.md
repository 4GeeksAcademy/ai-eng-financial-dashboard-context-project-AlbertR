# Frontend Structure — React + TypeScript Dashboard

## Nombre
**frontend-structure.md**

## Alcance
Reglas de arquitectura, separación de capas, tipado, nomenclatura de componentes y estructura de directorios para el frontend en `/frontend/`. Aplica a todo archivo TypeScript/React dentro de `frontend/src/`.

## Justificación
El frontend tiene una buena separación inicial (`lib/` para lógica vs `components/` para UI), pero carece de hooks reutilizables, tipos sincronizados con backend y convenciones claras de nomenclatura. Los hallazgos en `findings.md` (I.1, II.1, II.4, III.1, V.3) identifican riesgos de contaminación de lógica en componentes y tipos inconsistentes.

---

## Guía Específica del Proyecto

### 1. Separación de Capas (Presentational + Business Logic)

Estructura obligatoria de directorios:

```
frontend/src/
├── main.tsx                        # Punto de entrada (renderiza <App />)
├── App.tsx                         # Orquestador principal — solo coordinación
├── index.css                       # Tailwind CSS + variables de tema
├── lib/
│   ├── financial-types.ts          # Tipos compartidos (contrato central)
│   ├── financial-utils.ts          # Lógica de negocio (cálculos, formatos)
│   ├── financial-utils.test.ts     # Tests unitarios de utilidades
│   ├── mock-data.ts                # Datos mock estáticos para desarrollo offline
│   └── utils.ts                    # Utilidades genéricas (cn, etc.)
├── components/
│   ├── dashboard/
│   │   ├── dashboard-header.tsx    # Header con período
│   │   ├── kpi-card.tsx            # Card individual de KPI
│   │   ├── kpi-row.tsx             # Fila de 4 KPICards
│   │   ├── income-outcome-chart.tsx # Gráfico ingresos vs egresos
│   │   └── profit-percent-chart.tsx # Gráfico margen de ganancia %
│   └── ui/
│       ├── card.tsx                # Componente Card genérico (shadcn/ui)
│       └── skeleton.tsx            # Componente Skeleton loading (shadcn/ui)
└── assets/
```

**Ejemplo real — `App.tsx` NO debe contener lógica de negocio:**

```typescript
// frontend/src/App.tsx
// ✅ CORRECTO — App.tsx solo orquesta: fetch → compute → render
import { computeKPIs, computeMonthlyData, computePeriodLabel } from "@/lib/financial-utils";

function App() {
  // Estado
  const [metrics, setMetrics] = useState<KPIMetrics | null>(null);
  const [monthlyData, setMonthlyData] = useState<MonthlyDataPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Coordinación (no lógica)
  useEffect(() => {
    fetchFinancialData()
      .then((movements) => {
        setMetrics(computeKPIs(movements));
        setMonthlyData(computeMonthlyData(movements));
        setPeriodLabel(computePeriodLabel(movements));
      })
      .catch((err) => {
        console.error("FetchError:", err.message, err.status);
        setError(determineUserMessage(err));
      })
      .finally(() => setLoading(false));
  }, []);

  return ( /* solo JSX */ );
}
```

### 2. Tipos Centralizados en `financial-types.ts` (Contrato Único)

**Ejemplo real — contrato central:**

```typescript
// frontend/src/lib/financial-types.ts
export type OperationType = 'income' | 'outcome'
export type Category = 'suppliers' | 'sales' | 'operational' | 'administrative' | 'others'
export type BusinessType = 'B2B' | 'B2C'

export interface FinancialMovement {
  create_date: string   // ISO date — siempre string desde API
  amount: number
  operation_type: OperationType
  category: Category
  business_type: BusinessType
}

export interface KPIMetrics {
  totalIncome: number
  totalOutcome: number
  profit: number
  profitPercent: number
}

export interface MonthlyDataPoint {
  month: string
  income: number
  outcome: number
  profitPercent: number
}
```

**Reglas:**
- `financial-types.ts` es la **fuente única de verdad** para tipos de datos financieros
- No duplicar tipos en otros archivos; importar desde aquí siempre
- Sincronizar con backend: considerar `openapi-typescript` para auto-generar desde OpenAPI
- Validar en runtime que la respuesta API cumple con las interfaces (ej: check de campos requeridos)

### 3. Nomenclatura Consistente de Funciones

Basado en hallazgo II.4 de `findings.md`:

| Prefijo | Propósito | Ejemplo real |
|----------|-----------|-------------|
| `compute*` | Cálculos/lógica de negocio | `computeKPIs()`, `computeMonthlyData()` |
| `format*` | Formateo a string para display | `formatCurrency()`, `formatPercent()` |
| `to*` | Conversión de tipos/formatos | `toYearMonthKey()` |
| `fetch*` | Llamadas a API externa | `fetchFinancialData()` |
| `_*` (guion bajo) | Funciones privadas/internas | `_toYearMonthKey()`, `_buildMovement()` |

**Ejemplos reales del código:**

```typescript
// ✅ CORRECTO — Nombres que reflejan la acción
export function computeKPIs(movements: FinancialMovement[]): KPIMetrics { ... }
export function formatCurrency(value: number): string { ... }

// ❌ ACTUAL — toYearMonthKey es privada pero no usa convención _
function toYearMonthKey(value: Date): string { ... }
// ✅ DEBE SER
function _toYearMonthKey(value: Date): string { ... }
```

### 4. Date Handling: Helper Centralizado

**Regla:** Toda conversión de fechas debe pasar por un helper en `date-utils.ts` (pendiente de crear).

```typescript
// frontend/src/lib/date-utils.ts (PROPUESTA)
/**
 * Parsea un string ISO 8601 a objeto Date.
 * @param isoString - Fecha en formato "YYYY-MM-DD"
 * @returns Date object
 * @throws Si el formato no es válido
 */
export function parseMovementDate(isoString: string): Date {
  const parsed = new Date(isoString);
  if (isNaN(parsed.getTime())) {
    throw new Error(`Invalid date format: "${isoString}". Expected ISO 8601 (YYYY-MM-DD).`);
  }
  return parsed;
}
```

**Uso actual que DEBE refactorizarse:**

```typescript
// ❌ INCORRECTO — Conversión manual y repetida
const yearMonthKey = toYearMonthKey(new Date(m.create_date));

// ✅ CORRECTO — Usar helper centralizado
import { parseMovementDate } from '@/lib/date-utils';
const date = parseMovementDate(m.create_date);
const yearMonthKey = _toYearMonthKey(date);
```

### 5. Manejo de Errores en Fetch

Basado en hallazgo III.1 de `findings.md`:

```typescript
// ✅ CORRECTO — Error clasificado y con logging
async function fetchFinancialData(): Promise<FinancialMovement[]> {
  const response = await fetch(`${API_BASE_URL}/api/metrics`);
  if (!response.ok) {
    throw new Error(`Failed to fetch financial data: ${response.status}`);
  }
  return response.json();
}

function determineUserMessage(err: Error): string {
  if (err instanceof TypeError) {
    return "Conexión perdida. Verifica tu red.";
  }
  if (err.message.includes("401")) {
    return "No autorizado. Recarga la página.";
  }
  if (err.message.includes("500")) {
    return "Error interno del servidor. Intenta más tarde.";
  }
  return "No se pudo cargar la información financiera. Revisa la API de backend.";
}
```

### 6. Componentes: UI vs Dashboard

- `components/ui/` → Componentes genéricos reutilizables (Card, Skeleton)
- `components/dashboard/` → Componentes específicos del dashboard (KPI, charts)
- Cada componente debe tener una interfaz `Props` explícita y tipada

**Ejemplo real de componente dashboard:**

```typescript
// frontend/src/components/dashboard/kpi-card.tsx
interface KPICardProps {
  label: string
  value: string
  helperText: string
  icon: LucideIcon
  variant: 'income' | 'outcome' | 'profit' | 'profitPercent'
  loading?: boolean
}

// ✅ CORRECTO — Props tipadas, variant como union type, loading state
export function KPICard({ label, value, helperText, icon: Icon, variant, loading }: KPICardProps) {
  if (loading) {
    return ( /* Skeleton UI */ );
  }
  return ( /* Card con datos */ );
}
```

### 7. Loading States en Componentes

Todo componente que muestre datos debe manejar `loading`:

```typescript
// ✅ CORRECTO — Todos los componentes dashboard aceptan loading
export function IncomeOutcomeChart({ data, loading }: IncomeOutcomeChartProps) {
  if (loading) {
    return (
      <Card>
        <Skeleton className="h-5 w-52" />
        <Skeleton className="h-[280px] w-full rounded-lg" />
      </Card>
    );
  }
  // ... render normal
}
```

### 8. TypeScript Strict Mode (Pendiente)

**Objetivo:** Habilitar `strict: true` en `tsconfig.app.json`:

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

Actualmente el proyecto NO tiene `strict: true` (verificado en `tsconfig.app.json`).

### 9. Variables de Entorno

```typescript
// ✅ CORRECTO — Validar que API_BASE_URL exista
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

if (!API_BASE_URL) {
  console.warn(
    "VITE_API_BASE_URL is not set. The Vite proxy for /api will be used.",
  );
}
```

---
*Basado en hallazgos de `findings.md` (I.1, II.1, II.4, III.1, V.3, V.4) y código verificado en `frontend/src/App.tsx`, `financial-utils.ts`, `financial-types.ts`, `kpi-card.tsx`, `income-outcome-chart.tsx`.*