# Progress — Financial Metrics Dashboard

> **Última actualización:** Diciembre 2026
> **Fuente:** `findings.md`, `ANALYSIS_SUMMARY.md`, `verification.md`, código fuente

---

## 1. Estado Actual del Proyecto

**Fase:** MVP funcional (prototipo educativo).  
**Propósito:** Ejercicio de análisis de código con agentes de IA para estudiantes de 4Geeks Academy.  
**Calificación general:** ⚠️ Funcional pero con deuda técnica significativa.

---

## 2. ¿Qué funciona correctamente? ✅

### Frontend

| Componente | Estado | Evidencia |
|-----------|--------|-----------|
| **Renderizado del dashboard** | ✅ Funcional | `App.tsx` — fetch + render completo |
| **DashboardHeader** | ✅ Muestra título + badge de período | `dashboard-header.tsx` |
| **KPIRow con 4 KPICards** | ✅ Layout responsive (1→2→4 columnas) | `kpi-row.tsx`, `kpi-card.tsx` |
| **IncomeOutcomeChart** | ✅ Líneas income/outcome por mes con tooltips | `income-outcome-chart.tsx` |
| **ProfitPercentChart** | ✅ Línea de margen % mensual con referencia | `profit-percent-chart.tsx` |
| **Cálculo de KPIs** | ✅ `computeKPIs` — income/outcome/profit/margin | `financial-utils.ts` |
| **Agregación mensual** | ✅ `computeMonthlyData` — agrupación por mes | `financial-utils.ts` |
| **Formateo moneda/porcentaje** | ✅ `formatCurrency`, `formatPercent` | `financial-utils.ts` |
| **Estados de carga (Skeleton)** | ✅ Animación pulse mientras fetch | `skeleton.tsx`, todos los componentes |
| **Tema oscuro** | ✅ CSS con variables OKLCH + clase `.dark` | `index.css` |
| **Iconos Lucide** | ✅ 5 iconos diferentes en dashboard | `kpi-row.tsx`, `dashboard-header.tsx` |
| **UI shadcn/ui** | ✅ Cards con slots, border, shadow | `card.tsx` |

### Backend

| Endpoint | Estado | Evidencia |
|----------|--------|-----------|
| `GET /health` | ✅ Responde `{"status": "ok"}` | `routes.py` L243 |
| `GET /api/metrics` | ✅ Lista movimientos con filtros | `routes.py` L248 |
| `GET /api/metrics/facets` | ✅ Facetas para filtros | `routes.py` L262 |
| `GET /api/metrics/summary` | ✅ Resumen por day/week/month | `routes.py` L268 |
| `GET /api/metrics/categories/top` | ✅ Top categorías por tipo | `routes.py` L287 |
| `GET /api/metrics/comparison` | ✅ Comparación períodos con delta | `routes.py` L305 |
| `GET /api/metrics/alerts` | ✅ Alertas de gasto anómalo | `routes.py` L342 |
| `GET /api/metrics/b2b` | ✅ Solo movimientos B2B | `routes.py` L362 |
| `GET /api/metrics/b2c` | ✅ Solo movimientos B2C | `routes.py` L378 |
| **Generación mock (seed=42)** | ✅ 360 movimientos deterministas | `routes.py` L94-112 |

### Testing

| Suite | Tests | Estado |
|-------|-------|--------|
| **Frontend unit tests** | 3 suites (computeKPIs, computeMonthlyData, formatters) | ✅ Pasan |
| **Backend integration tests** | 15 tests con TestClient | ✅ Pasan (solo happy path) |

### Infraestructura

| Componente | Estado |
|-----------|--------|
| Docker Compose (2 contenedores) | ✅ Build y función |
| Proxy Vite /api → backend | ✅ Configurado |
| Hot-reload backend (--reload) | ✅ Activo |
| Debug remoto (debugpy :5678) | ✅ Configurado |
| npm install + pip install | ✅ Sin errores |

---

## 3. Deuda Técnica y Problemas Identificados ⚠️🔴

### 🔴 Críticos (producción-blockers)

| # | Problema | Archivo | Línea | Impacto |
|---|----------|---------|-------|---------|
| 1 | **CORS abierto:** `allow_origins=["*"]` + `allow_credentials=True` | `main.py` | 6-9 | Vulnerabilidad CSRF en producción |
| 2 | **Sin validación de fechas:** `start_date > end_date` no se valida | `routes.py` | ~L306 | 400 error silencioso |
| 3 | **Error handling genérico:** `.catch()` sin `console.error` | `App.tsx` | 37-39 | Debugging imposible |

### 🟠 Altos (deuda de mantenibilidad)

| # | Problema | Archivo | Línea | Impacto |
|---|----------|---------|-------|---------|
| 4 | **Backend monolítico:** ~391 líneas en un solo archivo (modelos + lógica + rutas) | `routes.py` | 1-391 | Testing difícil, baja cohesión |
| 5 | **Mock data no aislada:** `generate_mock_movements` mezclada con rutas | `routes.py` | L94 | No reutilizable |
| 6 | **Sin docstrings/JSdoc:** Cero documentación en funciones y endpoints | `routes.py`, todos los .tsx | — | Baja legibilidad |
| 7 | **Sin type strict en TS (RESUELTO ✅):** `strict: true` habilitado — la build pasa sin errores | `tsconfig.app.json`, `tsconfig.node.json` | — | ✅ Corregido — build limpia |
| 8 | **Categorías hardcodeadas:** `OUTCOME_CATEGORIES` en backend y `type Category` en frontend duplicados | `routes.py` L17, `financial-types.ts` L2 | Inconsistencia potencial |
| 9 | **Sin generación automática de tipos:** Contrato API se mantiene a mano | — | — | Desincronización posible |
| 10 | **Seed fijo no configurable:** `seed=42` hardcodeado en 8 endpoints | `routes.py` | L255+ | Sin flexibilidad |

### 🟡 Medios (calidad y cobertura)

| # | Problema | Archivo | Línea | Impacto |
|---|----------|---------|-------|---------|
| 11 | **Sin tests de error en backend:** 0/15 tests cubren errores (400, 422, etc.) | `test_routes.py` | — | Edge cases no validados |
| 12 | **Sin tests de componentes frontend:** Solo hay tests unitarios de `lib/` | — | — | UI no testeada |
| 13 | **Sin fixtures en conftest.py:** Cada test crea su propio TestClient | `conftest.py` | — | Código repetido |
| 14 | **Sin CI/CD:** No existe `.github/workflows/` | — | — | Sin automatización |
| 15 | **Sin carpeta `/docs/`:** Documentación de API y arquitectura ausente | — | — | Dificulta onboarding |
| 16 | **Manejo de fechas inconsistente:** Backend usa `date`, frontend recibe string ISO y convierte manualmente | `routes.py`, `financial-types.ts`, `financial-utils.ts` | — | Parsing frágil |

### 🟢 Bajos (mejora continua)

| # | Problema | Archivo | Línea | Impacto |
|---|----------|---------|-------|---------|
| 17 | **Variables de entorno insuficientes:** No hay `.env` para configuración sensible | — | — | Rigidez |
| 18 | **Sin memoización/caché:** Cada request regenera 360 movimientos | `routes.py` | — | Rendimiento sub-óptimo |
| 19 | **Sin pre-commit hooks:** No hay automatización de linting/testing | — | — | Calidad inconsistente |
| 20 | **Nombres de funciones sin prefijo privado:** `toYearMonthKey` no usa `_` | `financial-utils.ts` | L7 | Convención rota |

---

## 4. Prioridades Inmediatas

### 🎯 Próximos pasos recomendados

```
SEMANA 1 (Crítico — 1-2h)
─────────────────────────────────────────────────────────
🔴 1. Arreglar CORS
    ├── Usar variable de entorno para allow_origins
    ├── Especificar métodos permitidos
    └── Estimar: 15 min

🔴 2. Validación de fechas en /api/metrics/comparison
    ├── HTTPException si start_date > end_date
    └── Estimar: 10 min

🔴 3. Mejorar error handling en frontend
    ├── console.error(err) en catch
    ├── Clasificador de errores
    └── Estimar: 30 min

SEMANA 2-3 (Alta prioridad — 2-4h c/u)
─────────────────────────────────────────────────────────
🟠 4. Refactor routes.py → modular
    ├── models.py, services.py, schemas.py
    ├── data/mock.py para generate_mock_movements
    └── Estimar: 2-3h

🟠 5. Documentación
    ├── Crear /docs/ con ARCHITECTURE.md, API.md
    ├── Añadir docstrings a endpoints y funciones clave
    └── Estimar: 2h

🟠 6. CI/CD pipeline
    ├── .github/workflows/ con pytest + vitest
    └── Estimar: 1h

🟠 7. Extender tests backend
    ├── Tests de error (fechas inválidas, parámetros faltantes)
    ├── Fixtures en conftest.py
    ├── Tests parametrizados
    └── Estimar: 2h

SEMANA 4+ (Prioridad media)
─────────────────────────────────────────────────────────
🟡 8. Auto-generar tipos desde OpenAPI
    ├── openapi-typescript o pydantic-to-typescript
    └── Estimar: 1-2h

🟡 9. Habilitar strict mode en TypeScript
    └── Estimar: 1h

🟡 10. Tests de componentes frontend
    └── Estimar: 2-3h
```

---

## 5. Lo que NO existe (brechas funcionales)

| Funcionalidad | Estado | Prioridad estimada |
|--------------|--------|-------------------|
| Base de datos real | ❌ No existe | Futuro |
| Autenticación/Autorización | ❌ No existe | Futuro |
| CRUD de movimientos | ❌ Solo lectura | Futuro |
| Panel de administración | ❌ No existe | Futuro |
| Exportación de datos (CSV, PDF) | ❌ No existe | Baja |
| Filtros interactivos en UI | ❌ No existen (solo backend) | Media |
| Tests de integración frontend-backend | ❌ No existen | Media |
| Modo oscuro/claro toggle | ❌ Hardcodeado como dark | Baja |
| Internacionalización (i18n) | ❌ Solo EN/ES en README | Baja |
| Responsive móvil testing | ❌ No verificado | Media |

---

## 6. Estadísticas del Proyecto

| Métrica | Valor |
|---------|-------|
| **Archivos analizados** | 20+ (frontend + backend) |
| **Hallazgos totales** | 18 (4 arquitectura, 4 naming, 3 error handling, 3 testing, 4 DX) |
| **Reglas accionables generadas** | 50+ |
| **Código backend** | ~391 líneas (routes.py) + ~15 líneas (main.py) |
| **Código frontend** | ~570 líneas (componentes + App.tsx) + ~225 líneas (lib) |
| **Tests backend** | 15 (0% error coverage) |
| **Tests frontend** | 3 suites (100% unit, 0% component) |
| **Cobertura estimada** | ~60% backend (solo caminos felices), ~40% frontend |
| **Esfuerzo de implementación** | 25-35 horas total para saldar deuda técnica |
| **Quick wins** | 5-6 items (< 2 horas cada uno) |

---

## 7. Resumen de Riesgos

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| **CORS abierto en deploy público** | Alta | 🔴 Crítico | Usar variable de entorno para origins |
| **Error silencioso en frontend** | Alta | 🟠 Alto | console.error + clasificador |
| **Datos mock como única fuente** | Media | 🟠 Alto | Documentar limitación; preparar interfaz para DB |
| **Inconsistencia tipos FE/BE** | Media | 🟡 Medio | Generación automática desde OpenAPI |
| **Fechas mal formadas** | Baja | 🟡 Medio | Helper centralizado + validación Pydantic |

---

> **Documentación generada a partir del código fuente del repositorio.**
> Ver también: [`productContext.md`](./productContext.md), [`techContext.md`](./techContext.md), [`systemPatterns.md`](./systemPatterns.md).