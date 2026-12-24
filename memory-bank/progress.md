# Progress — Financial Metrics Dashboard

> **Última actualización:** 2026-12-24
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
| **Generación mock (seed configurable)** | ✅ 360 movimientos deterministas | `_utils.py` vía `_get_mock_seed()` |

### Testing

| Suite | Tests | Estado |
|-------|-------|--------|
| **Frontend unit tests** | 3 suites (computeKPIs, computeMonthlyData, formatters) | ✅ Pasan |
| **Backend integration tests** | 23 tests con TestClient (15 happy path + 8 validación) | ✅ Pasan |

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

### 🔴 Críticos (producción-blockers) — Resueltos ✅

| # | Problema | Archivo | Solución | Estado |
|---|----------|---------|----------|:------:|
| 1 | **CORS abierto:** `allow_origins=["*"]` + `allow_credentials=True` | `main.py` | Env var `CORS_ORIGINS`, métodos `GET,POST`, headers `Content-Type` | ✅ |
| 2 | **Sin validación de fechas:** `start_date > end_date` no se valida | `routes.py` + `_utils.py` | `_validate_dates_or_raise()` → HTTP 422 | ✅ |
| 3 | **Error handling genérico:** `.catch()` sin `console.error` | `App.tsx` | `console.error("[App] ...", message)` añadido | ✅ |

### 🟠 Altos (deuda de mantenibilidad)

| # | Problema | Archivo | Solución | Estado |
|---|----------|---------|----------|:------:|
| 4 | **Backend monolítico:** ~391 líneas en un solo archivo (modelos + lógica + rutas) | `routes.py` + `_utils.py` | Helpers extraídos a `_utils.py` — rutas limpias (~135 líneas) | ✅ Parcial |
| 5 | **Mock data no aislada:** `generate_mock_movements` mezclada con rutas | `_utils.py` | Movido a `_utils.py`, importado desde routes | ✅ |
| 6 | **Sin docstrings/JSdoc:** Cero documentación en funciones y endpoints | `routes.py`, `_utils.py`, todos los .tsx | Docstrings añadidos en `_utils.py` | ✅ Parcial |
| 7 | **Sin type strict en TS:** `strict: true` habilitado — la build pasa sin errores | `tsconfig.app.json`, `tsconfig.node.json` | — | ✅ |
| 8 | **Categorías hardcodeadas:** `OUTCOME_CATEGORIES` en backend y `type Category` en frontend duplicados | `_utils.py`, `financial-types.ts` | Pendiente (sync manual) | ❌ |
| 9 | **Sin generación automática de tipos:** Contrato API se mantiene a mano | — | Pendiente | ❌ |
| 10 | **Seed fijo no configurable:** `seed=42` hardcodeado en 8 endpoints | `routes.py` + `.env.example` | `_get_mock_seed()` lee `MOCK_SEED` de env var | ✅ |

### 🟡 Medios (calidad y cobertura)

| # | Problema | Archivo | Solución | Estado |
|---|----------|---------|----------|:------:|
| 11 | **Sin tests de error en backend:** 0/15 tests cubren errores (400, 422, etc.) | `test_routes.py` | 8 nuevos tests: validación de fechas + año-mes + HTTP 422 | ✅ |
| 12 | **Sin tests de componentes frontend:** Solo hay tests unitarios de `lib/` | — | Pendiente | ❌ |
| 13 | **Sin fixtures en conftest.py:** Cada test crea su propio TestClient | `conftest.py` | Pendiente | ❌ |
| 14 | **Sin CI/CD:** No existe `.github/workflows/` | — | Pendiente | ❌ |
| 15 | **Sin carpeta `/docs/`:** Documentación de API y arquitectura ausente | — | Pendiente | ❌ |
| 16 | **Manejo de fechas inconsistente:** Backend usa `date`, frontend recibe string ISO y convierte manualmente | `routes.py`, `financial-types.ts`, `financial-utils.ts` | Pendiente | ❌ |

### 🟢 Bajos (mejora continua)

| # | Problema | Archivo | Solución | Estado |
|---|----------|---------|----------|:------:|
| 17 | **Variables de entorno insuficientes:** No hay `.env` para configuración sensible | `.env.example` | `CORS_ORIGINS` + `MOCK_SEED` documentados | ✅ |
| 18 | **Sin memoización/caché:** Cada request regenera 360 movimientos | `_utils.py` | Pendiente (bajo impacto en mock) | ❌ |
| 19 | **Sin pre-commit hooks:** No hay automatización de linting/testing | — | Pendiente | ❌ |
| 20 | **Nombres de funciones sin prefijo privado:** `toYearMonthKey` no usa `_` | `financial-utils.ts` | Pendiente | ❌ |

---

## 3b. Documentación para Agentes — Skills Creados ✅

| Skill | Archivo | Estado | Contenido |
|-------|---------|:------:|-----------|
| **project-overview** | `.agents/skills/project-overview/SKILL.md` | ✅ Actualizado con fixes | Arquitectura, estructura de directorios, API summary, tech stack, data flow, deuda priorizada |
| **api-endpoints** | `.agents/skills/api-endpoints/SKILL.md` | ✅ Actualizado con fixes | Referencia completa de los 9 endpoints con ejemplos request/response, curl commands, bugs conocidos (✅ corregidos), tipos asociados |
| **testing-patterns** | `.agents/skills/testing-patterns/SKILL.md` | ✅ Actualizado con fixes | Patrones de fixtures, ejemplos de tests de error, tests parametrizados, edge cases frontend, umbrales de cobertura, workflow CI/CD |
| **security-hardening** | `.agents/skills/security-hardening/SKILL.md` | ✅ Actualizado con fixes | Fix CORS (crítico), validación de input, hardening Docker, env vars, security headers, checklist para PRs |
| **accessibility** (comunidad) | `.agents/skills/accessibility/SKILL.md` | ✅ | Auditoría WCAG 2.2 y patrones accesibles; fijado en `skills-lock.json` |
| **vercel-react-best-practices** (comunidad) | `.agents/skills/vercel-react-best-practices/SKILL.md` | ✅ | Reglas de rendimiento React; fijado en `skills-lock.json` |
| **seo** (comunidad) | `.agents/skills/seo/SKILL.md` | ✅ | Auditoría SEO técnica; fijado en `skills-lock.json` |
| **pre-merge-qa** (proyecto) | `.skills/pre-merge-qa/SKILL.md` | ✅ — probado en esta rama: GO | Build/lint/tests, pytest, preview y smoke checks, regresión Lighthouse, higiene de commits y contrato API condicional |

Hay cuatro skills internos existentes en `.agents/skills/`, tres skills comunitarios fijados en `skills-lock.json` y un skill de proyecto en `.skills/pre-merge-qa/`.

### Cambios aplicados y verificados en esta rama

- `b7609bc` — Accesibilidad A1–A9: correcciones de accesibilidad; Lighthouse A11y permaneció en 100 y pasaron las comprobaciones manuales de teclado y estado/recuperación de error.
- `89386bc` — Lazy-loading de gráficos: JS principal 586.00 → 187.91 kB (gzip 175.73 → 59.88 kB), advertencias de build 1 → 0 y CLS 0.027 frente a 0.047 anterior.
- `1ea9c9d` + `f6bd9a6` — SEO: se añadió el skill SEO y luego `robots.txt` con `Disallow: /` intencional (dashboard financiero ejecutivo interno, no debe indexarse) y meta description; Lighthouse SEO 45 → 63.
- Selección de ecosistema: se buscaron `seo` y `performance`; se eligió `addyosmani/web-quality-skills@seo` porque SEO era la puntuación más débil (45) y el skill es independiente del framework. Se revisó el aviso Snyk Medium. El complemento `find-skills` del CLI no se instaló porque su auditoría reportó Snyk Critical.
- Rechazados: tabla de contraste del agente (en conflicto con Lighthouse); reglas solo para Next.js (N/A en Vite); recomendaciones meta/font atribuidas al skill Vercel sin una regla que las respaldara.

### Baseline de calidad — pre-merge-qa

- Frontend: build 0 advertencias; lint 0 errores/advertencias; tests 5/5.
- Backend: pytest 34 passed; 1 advertencia de deprecación de Starlette/httpx (no bloqueante): "Using 'httpx' with 'starlette.testclient' is deprecated; install 'httpx2' instead."
- Lighthouse: Perf 100 / A11y 100 / BP 100 / SEO 63. Configuración: mode `navigation`, Emulated Desktop, incógnito, vite preview en 4173. Comparar solo resultados con la misma configuración.

### Deuda y límites pendientes

- CLS observado entre 0.02–0.05 por diferencias en las alturas de skeletons.
- El proxy Vite tiene `backend:8000` hard-coded.
- `npm ci` reportó 24 vulnerabilidades (1 low, 13 moderate, 8 high, 2 critical); no se ejecutó `npm audit fix`.
- A9 mantiene el string mágico `—`.
- No se corrigieron en esta sesión pasajes obsoletos sobre strict mode, `backend/app/_utils.py` y la forma del backend en `systemPatterns.md`.

---

## 4. Prioridades Inmediatas

### 🎯 Próximos pasos recomendados

```
SEMANA 1 (Crítico — 1-2h) ✅ COMPLETADO
─────────────────────────────────────────────────────────
🔴 1. Arreglar CORS ✅
    ├── Usar variable de entorno para allow_origins
    ├── Especificar métodos permitidos
    └── 15 min

🔴 2. Validación de fechas en /api/metrics/comparison ✅
    ├── HTTPException si start_date > end_date
    └── 10 min

🔴 3. Mejorar error handling en frontend ✅
    ├── console.error(err) en catch
    └── 30 min

SEMANA 2-3 (Alta prioridad — 2-4h c/u)
─────────────────────────────────────────────────────────
🟠 4. Refactor routes.py → modular ✅
    ├── _utils.py con helpers, modelos y validación
    ├── Seed configurable via MOCK_SEED env var
    └── 1h

🟠 5. Documentación
    ├── Crear /docs/ con ARCHITECTURE.md, API.md
    ├── Añadir docstrings a endpoints y funciones clave
    └── Estimar: 2h

🟠 6. CI/CD pipeline
    ├── .github/workflows/ con pytest + vitest
    └── Estimar: 1h

🟠 7. Extender tests backend ✅
    ├── Tests de error (fechas inválidas, año-més)
    ├── Tests de validación HTTP 422
    └── 15 tests → 23 tests (+53%)
    └── 30 min

✅ COMPLETADO — Skills para Agentes
─────────────────────────────────────────────────────────
✅ 14. Crear skills de ejemplo en `.agents/skills/`
    ├── project-overview/SKILL.md     → Visión general del proyecto
    ├── api-endpoints/SKILL.md        → Referencia completa de API
    ├── testing-patterns/SKILL.md     → Patrones y estándares de testing
    └── security-hardening/SKILL.md   → Guía de seguridad y hardening
    └── Estimar: 2h (real: ~45 min c/u)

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
| **Código backend** | ~200 líneas (_utils.py) + ~60 líneas (routes.py) + ~15 líneas (main.py) |
| **Código frontend** | ~570 líneas (componentes + App.tsx) + ~225 líneas (lib) |
| **Tests backend** | 34 pasaron en la verificación de esta rama |
| **Tests frontend** | 5 pasaron en la verificación de esta rama |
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
