# Skill: Security Hardening — Financial Metrics Dashboard

> **Propósito:** Identificar, clasificar y corregir vulnerabilidades de seguridad en el proyecto. Proporciona pasos concretos y verificables para hardening, desde CORS hasta validación de entrada, pasando por configuración de Docker y entorno.

---

## 🔴 Evaluación de Seguridad Actual

| # | Vulnerabilidad | Archivo | Gravedad | Estado |
|---|---------------|---------|:--------:|:------:|
| 1 | **CORS abierto** `allow_origins=["*"]` + `allow_credentials=True` | `main.py:6-9` | 🔴 **Crítica** | ✅ Fix aplicado — env var + métodos restringidos |
| 2 | **Sin validación de fechas** en endpoints | `routes.py` + `_utils.py` | 🟠 **Alta** | ✅ Fix aplicado — HTTP 422 si start > end |
| 3 | **Error handling genérico** sin `console.error` ni clasificación | `App.tsx:37-39` | 🟠 **Alta** | ✅ Fix aplicado — console.error con mensaje |
| 4 | **Puerto debug expuesto** (5678) sin perfil de producción | `docker-compose.yml` | 🟡 **Media** | ❌ Sin fix |
| 5 | **Sin `.env.example`** — configuración no documentada | `backend/` | 🟡 **Media** | ✅ Fix aplicado — CORS_ORIGINS + MOCK_SEED |
| 6 | **Sin validación de entrada** en endpoints críticos | `routes.py` + `_utils.py` | 🟡 **Media** | ✅ Fix aplicado — validate_date_range + validate_year_month |
| 7 | **Sin headers de seguridad HTTP** (HSTS, CSP, X-Frame-Options) | `main.py` | 🟢 **Baja** | ❌ Sin fix |
| 8 | **Seed fijo no configurable** (`seed=42` hardcodeado ×8) | `routes.py` | 🟢 **Baja** | ✅ Fix aplicado — `_get_mock_seed()` lee `MOCK_SEED` env var |

> **Línea base de seguridad:** 0/8 controles implementados. Se requiere acción inmediata en los 3 primeros.

---

## 1. 🔴 CORS: Configuración Segura

### El Problema

```python
# backend/app/main.py — Código ACTUAL (VULNERABLE)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # ⚠️ CUALQUIER sitio web puede llamar a la API
    allow_credentials=True,     # ⚠️ Con wildcard, CSRF es explotable
    allow_methods=["*"],        # ⚠️ Expone DELETE, PUT, PATCH innecesarios
    allow_headers=["*"],        # ⚠️ Expone headers sensibles
)
```

**¿Por qué es crítico?** `allow_origins=["*"]` + `allow_credentials=True` es una **combinación peligrosa**. En producción, un atacante puede crear un sitio web que haga fetch a tu API desde el navegador de un usuario autenticado y robe datos (CSRF). El estándar CORS desaconseja explícitamente esta combinación.

### El Fix (cambio exacto en `main.py`)

```python
# backend/app/main.py — Código CORREGIDO
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import router

# Leer orígenes permitidos desde variable de entorno
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173")
if not CORS_ORIGINS:
    raise RuntimeError("CORS_ORIGINS environment variable is required in production.")

app = FastAPI(title="Financial Metrics API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],      # Solo lo que usa el frontend
    allow_headers=["Content-Type"],     # Solo lo necesario
)
app.include_router(router)
```

### Verificación del Fix

```bash
# 1. Sin variable → usa default (localhost:5173)
curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health
# → 200

# 2. Verificar headers CORS (origen permitido)
curl -s -H "Origin: http://localhost:5173" -H "Access-Control-Request-Method: GET" \
  -X OPTIONS http://localhost:8000/health -D - 2>&1 | grep -i "access-control"
# → access-control-allow-origin: http://localhost:5173

# 3. Verificar que origen NO permitido es rechazado
curl -s -H "Origin: https://malicious-site.com" \
  http://localhost:8000/health -D - 2>&1 | grep -i "access-control"
# → No debe aparecer access-control-allow-origin

# 4. Verificar que método DELETE no está permitido
curl -s -H "Origin: http://localhost:5173" -H "Access-Control-Request-Method: DELETE" \
  -X OPTIONS http://localhost:8000/health -D - 2>&1 | grep -i "allow-methods"
# → No debe incluir DELETE
```

### Variables de Entorno Requeridas

Crear `backend/.env.example`:
```bash
# Backend Environment Variables
# Copy this file to .env and adjust values

# CORS allowed origins (comma-separated list)
# In development: http://localhost:5173
# In production: https://app.example.com,https://www.example.com
CORS_ORIGINS=http://localhost:5173

# Set to "production" to enable HTTPS redirect and security headers
ENVIRONMENT=development

# FastAPI debug mode (true/false)
DEBUG=true

# Logging level: DEBUG, INFO, WARNING, ERROR
LOG_LEVEL=INFO

# Mock data seed (change to get different data)
MOCK_SEED=42
```

Crear `frontend/.env.example`:
```bash
# Frontend Environment Variables
# Copy this file to .env.local and adjust values

# Base URL for the backend API
# Leave empty to use Vite proxy (/api → http://backend:8000)
# Set for production builds or when not using the Vite proxy
VITE_API_BASE_URL=http://localhost:8000
```

---

## 2. 🟠 Validación de Fechas en Endpoints

### El Problema

El endpoint `GET /api/metrics/comparison` requiere `start_date` y `end_date` pero **no valida** que `start_date <= end_date`. Si se invierten las fechas, el "período anterior" se calcula incorrectamente y el usuario recibe datos engañosos sin ningún error.

```python
# routes.py — Código original (sin validación)
@router.get("/api/metrics/comparison", response_model=MetricsComparison)
def get_metrics_comparison(
    start_date: date = Query(...),       # ⚠️ Usuario pasa "2024-12-31"
    end_date: date = Query(...),         # ⚠️ Usuario pasa "2024-01-01"
):
    # ❌ No hay validación → período anterior = (start_date - duration) que es
    #    anterior a (end_date - duration), pero con fechas invertidas el
    #    "período actual" es negativo y el "anterior" no tiene sentido
    ...
```

### El Fix Aplicado

Se movió la validación a `_utils.py` como funciones reutilizables:

```python
# backend/app/_utils.py — Validación centralizada
def validate_date_range(start_date: date | None, end_date: date | None) -> None:
    """Valida que start_date <= end_date. HTTP 400 si no."""
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date must be before or equal to end_date",
        )

def validate_year_month(year: int, month: int) -> None:
    """Valida que mes esté entre 1 y 12. HTTP 422 si no."""
    if month < 1 or month > 12:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid month: {month}. Must be between 1 and 12",
        )
```

Los endpoints en `routes.py` ahora llaman a estas funciones en lugar de tener la validación inline.

```python
# routes.py — El endpoint llama a validate_date_range
from app._utils import validate_date_range, generate_mock_movements

@router.get("/api/metrics/comparison", response_model=MetricsComparison)
def get_metrics_comparison(
    start_date: date = Query(...),
    end_date: date = Query(...),
    business_type: BusinessType | None = Query(default=None),
) -> MetricsComparison:
    validate_date_range(start_date, end_date)  # ✅ Validación delegada
    movements = generate_mock_movements()
    # ... resto de la lógica ...
```

### Mismo patrón para otros endpoints con fechas

```python
# backend/app/_utils.py — Funciones helper reutilizables
from fastapi import HTTPException
from datetime import date

def validate_date_range(start_date: date | None, end_date: date | None) -> None:
    """Validate that start_date <= end_date if both are provided."""
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date must be before or equal to end_date",
        )


# Uso en cualquier endpoint
@router.get("/api/metrics/summary", response_model=list[MetricsSummaryItem])
def get_metrics_summary(
    group_by: GroupBy = Query(default="month"),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    ...
) -> list[MetricsSummaryItem]:
    validate_date_range(start_date, end_date)  # ✅ Una línea
    ...
```

---

## 3. 🟠 Error Handling Clasificado (Frontend)

### El Problema

```typescript
// frontend/src/App.tsx — Código ACTUAL
.catch(() => {
  setError(
    "No se pudo cargar la informacion financiera. Revisa la API de backend.",
  );
  // ❌ No hay console.error → el error se traga
  // ❌ No hay clasificación → mismo mensaje para timeout, 500, CORS, etc.
})
```

### El Fix

```typescript
// frontend/src/App.tsx — Código CORREGIDO
async function fetchFinancialData(): Promise<FinancialMovement[]> {
  const response = await fetch(`${API_BASE_URL}/api/metrics`);
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
  }
  return response.json();
}

function determineUserMessage(err: Error): string {
  if (err instanceof TypeError) {
    return "Conexión perdida. Verifica tu conexión de red.";
  }
  if (err.message?.includes("HTTP 5")) {
    return "Error interno del servidor. Intenta más tarde.";
  }
  if (err.message?.includes("HTTP 4")) {
    return "Error de solicitud. Recarga la página.";
  }
  if (err.message?.includes("Failed to fetch") || err.message?.includes("Network")) {
    return "No se puede conectar con el servidor. Verifica que el backend esté corriendo.";
  }
  // Mensaje genérico como fallback
  return "No se pudo cargar la información financiera. Revisa la API de backend.";
}

// Uso en App()
useEffect(() => {
  fetchFinancialData()
    .then((movements) => {
      setMetrics(computeKPIs(movements));
      setMonthlyData(computeMonthlyData(movements));
      setPeriodLabel(computePeriodLabel(movements));
    })
    .catch((err: Error) => {
      console.error("FetchError:", err.message, err);   // ✅ Log visible
      setError(determineUserMessage(err));                // ✅ Mensaje clasificado
    })
    .finally(() => {
      setLoading(false);
    });
}, []);
```

---

## 4. 🟡 Docker: Puerto de Debug en Producción

### El Problema

```yaml
# docker-compose.yml — Código ACTUAL
services:
  backend:
    ports:
      - "8000:8000"
      - "5678:5678"     # ⚠️ debugpy siempre expuesto
```

`debugpy` permite ejecución remota de código. Exponerlo en producción es un riesgo de **Remote Code Execution (RCE)** si no está configurado con autenticación.

### Solución A: Variable de Entorno (Rápida)

```yaml
# docker-compose.yml — CORREGIDO (opción rápida)
services:
  backend:
    ports:
      - "8000:8000"
      - "${EXPOSE_DEBUG:-5678}:5678"  # ✅ Deshabilitar con EXPOSE_DEBUG="" en prod
```

Uso:
```bash
# Desarrollo (default: expone 5678)
docker compose up

# Producción (deshabilita debug port)
EXPOSE_DEBUG="" docker compose up
```

### Solución B: Perfiles de Docker Compose (Recomendada)

```yaml
# docker-compose.yml — CORREGIDO (opción con perfiles)
services:
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    depends_on:
      - backend

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    profiles: ["production"]    # ✅ Perfil production (SIN debug port)

  backend-dev:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
      - "5678:5678"            # ✅ Solo en dev
    volumes:
      - ./backend:/app
    profiles: ["development"]  # ✅ Perfil development (CON debug port)
```

Uso:
```bash
# Desarrollo
docker compose --profile development up --build

# Producción (sin debug)
docker compose --profile production up --build
```

---

## 5. 🟡 Validación de Variables de Entorno

### Backend — Validar al Inicio

```python
# backend/app/main.py — Validación de entorno
import os


def validate_environment() -> None:
    """
    Validar que las variables de entorno críticas estén configuradas.
    Se ejecuta al inicio de la aplicación.
    """
    required_vars = {
        "CORS_ORIGINS": "Lista de orígenes permitidos para CORS",
    }

    missing = []
    for var, description in required_vars.items():
        if not os.getenv(var):
            missing.append(f"  - {var}: {description}")

    if missing:
        raise RuntimeError(
            "Missing required environment variables:\n" + "\n".join(missing)
        )


# Validar antes de crear la app
validate_environment()

app = FastAPI(title="Financial Metrics API")
# ...
```

### Frontend — Validar en Tiempo de Build

```typescript
// frontend/src/App.tsx — Validación de API_BASE_URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

// En producción (build), VITE_API_BASE_URL es obligatorio
if (!API_BASE_URL && import.meta.env?.PROD) {
  throw new Error(
    "VITE_API_BASE_URL no está configurada. " +
    "Crea un archivo .env.local con VITE_API_BASE_URL=http://tu-dominio.com",
  );
}
```

---

## 6. 🟡 Headers de Seguridad HTTP

Añadir al backend para protegerse contra ataques comunes:

```python
# backend/app/main.py — Headers de seguridad
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Añade headers de seguridad a todas las respuestas."""

    async def dispatch(self, request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


app = FastAPI(title="Financial Metrics API")

# Middleware de seguridad
app.add_middleware(SecurityHeadersMiddleware)

# Trusted Host — evita Host Header Injection
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
if ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[
            "localhost",
            "app.example.com",
            "*.example.com",
        ],
    )

# CORS (ya corregido)
# ...
```

**Explicación de cada header:**

| Header | Protege contra | Valor |
|--------|---------------|-------|
| `X-Content-Type-Options: nosniff` | MIME-type sniffing (ataques con archivos maliciosos) | Previene que el navegador interprete archivos como un tipo diferente |
| `X-Frame-Options: DENY` | Clickjacking (iframes maliciosos) | Impide que la página se renderice dentro de un `<iframe>` |
| `X-XSS-Protection: 1; mode=block` | Cross-site scripting reflejado | Bloquea la página si detecta XSS reflejado |
| `Referrer-Policy: strict-origin-when-cross-origin` | Fuga de información en URL | Solo envía el origin (no la URL completa) a sitios externos |
| `Permissions-Policy` | Exfiltración de datos por APIs del navegador | Deshabilita cámara, micrófono y geolocalización |
| `TrustedHostMiddleware` | Host Header Injection | Rechaza requests con hosts no autorizados |

---

## 7. 🟢 Seed Configurable y Eliminación de Hardcoding

### El Problema

`seed=42` está hardcodeado en **8 call sites** en `routes.py`:
```
routes.py:255, 264, 277, 295, 311, 350, 370, 386
```

### Solución: Variable de Entorno

```python
# backend/app/main.py — Variable global para seed
import os

MOCK_SEED = int(os.getenv("MOCK_SEED", "42"))
```

```python
# backend/app/routes.py — Usar seed desde app.state o módulo de configuración
from app.main import MOCK_SEED  # o pasar como argumento

@router.get("/api/metrics", response_model=list[FinancialMovement])
def get_metrics(...):
    movements = generate_mock_movements(seed=MOCK_SEED)  # ✅ Configurable
    ...
```

O mejor, crear un módulo de configuración:

```python
# backend/app/config.py (PROPUESTA)
"""Application configuration from environment variables."""
import os


class Settings:
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:5173")
    MOCK_SEED: int = int(os.getenv("MOCK_SEED", "42"))
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
```

---

## 8. 🟢 Validación de Input en Todos los Endpoints

### Checks Mínimos por Endpoint

| Endpoint | Parámetros | Validación Necesaria |
|----------|-----------|---------------------|
| `GET /api/metrics` | `start_date`, `end_date`, `category`, `operation_type` | `start_date <= end_date` (si ambos presentes) |
| `GET /api/metrics/b2b` | (mismos que /api/metrics) |  |
| `GET /api/metrics/b2c` | (mismos que /api/metrics) |  |
| `GET /api/metrics/facets` | (ninguno) | — |
| `GET /api/metrics/summary` | `group_by`, `business_type`, fechas | `start_date <= end_date` |
| `GET /api/metrics/categories/top` | `operation_type`, `limit`, fechas | `limit` en [1,20] (✅ ya implementado via `ge=1, le=20`), `start_date <= end_date` |
| `GET /api/metrics/comparison` | `start_date`, `end_date` | ✅ **CRÍTICO**: `start_date <= end_date` |
| `GET /api/metrics/alerts` | `threshold`, `group_by`, fechas | `threshold >= 0` (✅ ya implementado via `ge=0`) |

### Función Helper Reutilizable

```python
# backend/app/services.py (o app/validation.py) — PROPUESTA
from fastapi import HTTPException
from datetime import date


def validate_date_range(start_date: date | None, end_date: date | None) -> None:
    """
    Valida que start_date <= end_date si ambos están presentes.

    Raises:
        HTTPException(400): Si start_date > end_date
    """
    if start_date is not None and end_date is not None:
        if start_date > end_date:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"start_date ({start_date.isoformat()}) must be before "
                    f"or equal to end_date ({end_date.isoformat()})"
                ),
            )


def validate_positive_number(value: float, name: str) -> None:
    """Valida que un número sea positivo."""
    if value < 0:
        raise HTTPException(
            status_code=400,
            detail=f"{name} must be a positive number, got {value}",
        )
```

---

## 9. 🛡️ Checklist de Seguridad para PRs

Antes de mergear cualquier PR, verificar:

- [ ] **CORS**: ¿`allow_origins` usa variable de entorno? ¿No hay `["*"]`?
- [ ] **Validación de input**: ¿Los endpoints nuevos validan rangos y tipos?
- [ ] **Errores**: ¿Los mensajes de error no exponen información interna (stack traces, rutas)?
- [ ] **Docker**: ¿Puerto 5678 deshabilitado para producción?
- [ ] **Variables de entorno**: ¿Las nuevas variables están documentadas en `.env.example`?
- [ ] **Headers de seguridad**: ¿Se están enviando los headers mínimos?
- [ ] **Dependencias**: ¿Se revisó `pip-audit` o `npm audit` por vulnerabilidades conocidas?
- [ ] **Secrets**: ¿No hay tokens, API keys o contraseñas hardcodeadas en el código?

---

## 💻 Comandos Rápidos de Verificación

```bash
# Verificar CORS actual
curl -s -D - http://localhost:8000/health 2>&1 | grep -i "access-control"

# Verificar headers de seguridad
curl -s -D - http://localhost:8000/health 2>&1 | grep -iE "^(x-|content-security|referrer|permissions)"

# Verificar que debugpy NO está expuesto (producción)
curl -s http://localhost:5678 2>&1 | head -5
# → Debe fallar con "Connection refused" si no está expuesto

# Escanear dependencias Python (requiere pip-audit)
pip-audit -r backend/requirements.txt

# Escanear dependencias Node
cd frontend && npm audit

# Verificar .gitignore exclude .env
grep "\.env" .gitignore 2>/dev/null || echo "⚠️ .env no está en .gitignore"

# Verificar que no hay secrets en el repo (requiere truffleHog o similar)
# docker run --rm -v "$(pwd):/repo" trufflesecurity/trufflehog filesystem /repo
```

---

## 📚 Referencias

- `backend/app/main.py` — Archivo donde se configura CORS y middleware
- `backend/app/routes.py` — Endpoints que necesitan validación de input
- `frontend/src/App.tsx` — Error handling del frontend
- `docker-compose.yml` — Puertos y perfiles
- `.agents/rules/security-environment.md` — Reglas de seguridad del proyecto
- `findings.md` — Hallazgos originales (sección I.4, V.4)
- `memory-bank/progress.md` — Estado y prioridades

### Recursos Externos

- [OWASP CORS Cheatsheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Origin_Resource_Sharing_Cheat_Sheet.html)
- [FastAPI CORS Documentation](https://fastapi.tiangolo.com/tutorial/cors/)
- [Mozilla Observatory](https://observatory.mozilla.org/) — Escanea headers de seguridad de tu sitio
- [CORS Testing Tool](https://cors-test.codehappy.net/) — Prueba configuraciones CORS

---

> **Skill creado:** Diciembre 2026  
> **Mantenimiento:** Actualizar cuando se implementen los fixes, se añadan nuevos mecanismos de seguridad (autenticación, rate limiting, etc.), o se descubran nuevas vulnerabilidades.