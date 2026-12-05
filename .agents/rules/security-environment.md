# Security & Environment — Financial Metrics Dashboard

## Nombre
**security-environment.md**

## Alcance
Reglas de seguridad, configuración de entorno (variables de entorno, CORS, Docker), manejo de secrets y buenas prácticas de hardening para el proyecto. Aplica a `backend/app/main.py`, `frontend/src/App.tsx`, `docker-compose.yml`, y cualquier archivo de configuración de entorno (`.env`, `.env.example`).

## Justificación
Se identificaron vulnerabilidades críticas de seguridad: CORS abierto con `allow_origins=["*"]` combinado con `allow_credentials=True` (hallazgo I.4, crítico en `findings.md`). Además, no existen archivos `.env.example`, la variable `VITE_API_BASE_URL` tiene default vacío sin validación (hallazgo V.4), y Docker expone puertos de debug en producción (puerto 5678).

---

## Guía Específica del Proyecto

### 1. CORS: Configuración Segura

**Código actual vulnerado (`backend/app/main.py`):**

```python
# ❌ INCORRECTO — NUNCA en producción
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # ⚠️ Permite cualquier origen
    allow_credentials=True,     # ⚠️ Vulnerabilidad CSRF con wildcard
    allow_methods=["*"],        # ⚠️ Expone métodos no necesarios
    allow_headers=["*"],        # ⚠️ Expone headers no necesarios
)
```

**Código corregido:**

```python
# ✅ CORRECTO — Usar variable de entorno para orígenes permitidos
import os

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],     # Solo métodos usados por el frontend
    allow_headers=["Content-Type"],    # Solo headers necesarios
)
```

**Variable de entorno requerida (`.env.example`):**

```bash
# backend/.env.example
CORS_ORIGINS=http://localhost:5173,https://app.example.com
```

### 2. Variables de Entorno: Crear `.env.example`

**Backend (`backend/.env.example`):**

```bash
# Backend Environment Variables
# Copy this file to .env and adjust values

# CORS allowed origins (comma-separated)
# Frontend URL(s) that are allowed to call the API
CORS_ORIGINS=http://localhost:5173

# FastAPI debug mode
DEBUG=true

# Logging level
LOG_LEVEL=INFO
```

**Frontend (`frontend/.env.example`):**

```bash
# Frontend Environment Variables
# Copy this file to .env.local and adjust values

# Base URL for the backend API
# Leave empty to use Vite proxy (/api → http://backend:8000)
# Set for production or when not using the Vite proxy
VITE_API_BASE_URL=http://localhost:8000
```

### 3. Validación de Variables de Entorno al Inicio

**Frontend — Validar que VITE_API_BASE_URL no esté vacío en producción:**

```typescript
// frontend/src/App.tsx
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

// ✅ Añadir validación en entorno production
if (!API_BASE_URL && import.meta.env.PROD) {
  throw new Error(
    "VITE_API_BASE_URL not configured. Set it in .env.local for production builds.",
  );
}
```

**Backend — Validar variables críticas al inicio:**

```python
# backend/app/main.py
import os

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173")
if not CORS_ORIGINS:
    raise RuntimeError("CORS_ORIGINS environment variable is required in production.")
```

### 4. Docker: No Exponer Puertos de Debug en Producción

**Verificación actual — puerto debug expuesto:**

```yaml
# docker-compose.yml
services:
  backend:
    ports:
      - "8000:8000"
      - "5678:5678"     # ⚠️ debugpy — no exponer en producción
```

**Regla:**
- Usar perfiles de Docker Compose para separar dev de producción:
  - `docker compose up` (dev) → expone 5678
  - `docker compose --profile production up` → NO expone 5678
- O documentar claramente que 5678 es solo para desarrollo

```yaml
# docker-compose.yml (propuesta)
services:
  backend:
    ports:
      - "8000:8000"
      - "${EXPOSE_DEBUG:-5678}:5678"  # Deshabilitar con EXPOSE_DEBUG="" en prod
```

### 5. Secrets y Credenciales

- **Nunca** committear archivos `.env` con secrets reales
- Usar `.env.example` como template (committeado)
- Mantener `.env` en `.gitignore` (verificar que esté incluido)
- Para GitHub Actions, usar [repository secrets](https://docs.github.com/en/actions/security-guides/using-secrets-in-github-actions)

### 6. Mock Data con Seed Determinista

El backend usa semilla determinista para generar datos mock:

```python
# backend/app/_utils.py
def _get_mock_seed() -> int:
    """Lee MOCK_SEED env var, default 42."""
    return int(os.getenv("MOCK_SEED", "42"))

def generate_mock_movements(seed: int | None = None) -> list[FinancialMovement]:
    seed = seed or _get_mock_seed()
    ...
```

**✅ Corregido:**
- Semilla configurable vía `MOCK_SEED` env var
- Documentado en `backend/.env.example`
- Backward compatible (default 42)

**Consideraciones:**
- En producción, reemplazar con datos reales (base de datos)
- Documentar que los datos mock no representan datos reales de clientes

### 7. Headers de Seguridad HTTP (Futuro)

Para producción, añadir headers de seguridad en el backend:

```python
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "app.example.com", "*.example.com"],
)

# En producción, redirigir HTTP a HTTPS
if os.getenv("ENVIRONMENT") == "production":
    app.add_middleware(HTTPSRedirectMiddleware)
```

### 8. Validación de Input en API

**Toda ruta debe validar entrada explícitamente:**

```python
# ✅ CORRECTO — Validación con Query constraints
@router.get("/api/metrics/categories/top")
def get_top_categories(
    operation_type: OperationType = Query(default="outcome"),
    limit: int = Query(default=5, ge=1, le=50, description="Number of categories (1-50)"),
):
    ...

# ✅ CORRECTO — Validación de rango de fechas
@router.get("/api/metrics/comparison")
def get_metrics_comparison(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
):
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date must be before or equal to end_date",
        )
    ...
```

### 9. Resumen de Riesgos de Seguridad Identificados

| # | Riesgo | Archivo | Prioridad | Solución |
|---|--------|---------|-----------|----------|
| 1 | CORS `allow_origins=["*"]` + `allow_credentials=True` | ~~`backend/app/main.py`~~ → ✅ Corregido: `CORS_ORIGINS` env var | 🔴 ~~Crítico~~ → ✅ Resuelto |
| 2 | Sin validación de `start_date` vs `end_date` | ~~`backend/app/routes.py`~~ → ✅ Corregido: `validate_date_range()` en `_utils.py` | 🟠 ~~Alto~~ → ✅ Resuelto |
| 3 | `VITE_API_BASE_URL` default vacío | `frontend/src/App.tsx` | 🟠 Alto | Validar en startup |
| 4 | Puerto debug (5678) expuesto siempre | `docker-compose.yml` | 🟡 Medio | Perfil de compose o condicional |
| 5 | Mock data sin documentación de propósito | ~~`backend/app/routes.py`~~ → ✅ Documentado en `_utils.py` | 🟢 ~~Bajo~~ → ✅ Resuelto |
| 6 | Sin `.env.example` en frontend/backend | ~~(ambos)~~ → ✅ Creado `backend/.env.example` | 🟡 ~~Medio~~ → ✅ Resuelto |

---
*Basado en hallazgos de `findings.md` (I.4 — CORS crítico, V.4 — VITE_API_BASE_URL, V.2 — Docker) y código verificado en `backend/app/main.py`, `frontend/src/App.tsx`, `docker-compose.yml`.*