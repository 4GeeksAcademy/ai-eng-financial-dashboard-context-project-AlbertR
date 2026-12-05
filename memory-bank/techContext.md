# Tech Context — Financial Metrics Dashboard

> **Última actualización:** Diciembre 2026
> **Fuente:** `backend/Dockerfile`, `backend/requirements.txt`, `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `docker-compose.yml`

---

## 1. Stack Tecnológico General

| Capa | Tecnología | Versión |
|------|-----------|---------|
| **Frontend** | React + TypeScript + Vite | React 19, TypeScript ~6.0, Vite 8 |
| **Backend** | Python + FastAPI + Uvicorn | Python 3.13, FastAPI (última), Uvicorn |
| **Contenedores** | Docker Compose | Dockerfile multi-etapa para cada servicio |
| **Tooling** | Node.js 24 (Alpine) + Python 3.13-slim | — |

---

## 2. Frontend — Dependencias Clave

### Producción (`dependencies`)

| Paquete | Versión | Propósito |
|---------|---------|-----------|
| `react` / `react-dom` | ^19.2.4 | Motor de UI |
| `recharts` | ^3.8.1 | Gráficos de líneas (Income vs Outcome, Profit Margin %) |
| `lucide-react` | ^1.8.0 | Iconos SVG (TrendingUp, TrendingDown, DollarSign, BarChart2, LayoutDashboard) |
| `class-variance-authority` | ^0.7.1 | Gestión de variantes de componentes (shadcn/ui) |
| `clsx` | ^2.1.1 | Utility de condicionales para clases CSS |
| `tailwind-merge` | ^3.5.0 | Merge inteligente de clases Tailwind |

### Desarrollo (`devDependencies`)

| Paquete | Versión | Propósito |
|---------|---------|-----------|
| `typescript` | ~6.0.2 | Tipado estático |
| `vite` | ^8.0.4 | Dev server y build (incluye proxy reverso `/api`) |
| `@vitejs/plugin-react` | ^6.0.1 | Plugin JSX para Vite |
| `tailwindcss` | ^4.2.2 | Framework CSS utility-first |
| `@tailwindcss/vite` | ^4.2.2 | Plugin Tailwind para Vite |
| `postcss` | ^8.5.9 | Post-procesador CSS |
| `autoprefixer` | ^10.4.27 | Prefijos CSS automáticos |
| `vitest` | ^4.1.4 | Test runner unitario (alternativa a Jest) |
| `@vitest/coverage-v8` | ^4.1.4 | Reportes de cobertura |
| `eslint` | ^9.39.4 | Linter |
| `typescript-eslint` | ^8.58.0 | Reglas ESLint para TypeScript |
| `@types/react` | ^19.2.14 | Tipos de React |
| `@types/react-dom` | ^19.2.3 | Tipos de React DOM |
| `@types/node` | ^24.12.2 | Tipos de Node |

### Scripts disponibles

```json
{
  "dev": "vite",
  "build": "tsc -b && vite build",
  "lint": "eslint .",
  "preview": "vite preview",
  "test": "vitest run",
  "test:watch": "vitest",
  "test:coverage": "vitest run --coverage"
}
```

---

## 3. Backend — Dependencias Clave

### Producción (`requirements.txt`)

| Paquete | Propósito |
|---------|-----------|
| `fastapi` | Framework web asíncrono con validación Pydantic |
| `uvicorn[standard]` | Servidor ASGI para FastAPI |

### Desarrollo/Testing

| Paquete | Propósito |
|---------|-----------|
| `debugpy` | Depurador Python para VS Code (expuesto en puerto 5678) |
| `pytest` | Test runner |
| `pytest-cov` | Cobertura de código |
| `httpx` | Cliente HTTP para tests (usado por `TestClient` de FastAPI) |

### Comandos de ejecución

| Acción | Comando (Docker) |
|--------|------------------|
| **Inicio** | `python -m debugpy --listen 0.0.0.0:5678 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload` |
| **Tests** | `pytest` (dentro del contenedor) |

---

## 4. Base de Datos

**No hay base de datos.** La aplicación es completamente stateless:

- El backend genera **360 movimientos mock** en memoria usando `random.seed(MOCK_SEED)` (desde `_get_mock_seed()` → env var `MOCK_SEED`, default 42) cada vez que se invoca un endpoint.
- No hay persistencia, migraciones, ni ORM.
- Los datos se destruyen al reiniciar el contenedor.

### Implicaciones

| Aspecto | Consecuencia |
|---------|-------------|
| Escalabilidad | Sin estado compartido, cada instancia es independiente |
| Consistencia | Misma semilla → mismos datos (útil para debug) |
| Rendimiento | Cada request regenera 360 objetos (no hay caché) |
| Testing | Datos predecibles, tests deterministas |

---

## 5. Docker

### Estructura de contenedores

```
docker-compose.yml
├── frontend (puerto 5173)
│   ├── build: ./frontend/Dockerfile
│   ├── base: node:24-alpine
│   ├── EXPOSE: 5173
│   ├── CMD: npm run dev
│   └── volumes: ./frontend:/app (bind mount, excluyendo node_modules)
│
└── backend (puertos 8000 y 5678)
    ├── build: ./backend/Dockerfile
    ├── base: python:3.13-slim
    ├── EXPOSE: 8000, 5678
    ├── CMD: debugpy + uvicorn --reload
    └── volumes: ./backend:/app
```

### Frontend Dockerfile (`frontend/Dockerfile`)

```dockerfile
FROM node:24-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
```

- Usa `node:24-alpine` (imagen mínima ~50MB).
- Instala dependencias por separado del código para aprovechar caching de Docker.
- Sirve en modo desarrollo con hot-reload mediante bind mount.

### Backend Dockerfile (`backend/Dockerfile`)

```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000 5678
CMD ["python", "-m", "debugpy", "--listen", "0.0.0.0:5678",
     "-m", "uvicorn", "app.main:app",
     "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

- Usa `python:3.13-slim` (~120MB).
- `debugpy` escucha en `0.0.0.0:5678` para permitir depuración remota desde el host.
- `--reload` habilita recarga automática al cambiar código (gracias al bind mount).
- `pip install --no-cache-dir` evita acumular caché en la imagen.

### docker-compose.yml

```yaml
services:
  frontend:
    build: ./frontend
    ports: ["5173:5173"]
    volumes:
      - ./frontend:/app
      - /app/node_modules
    depends_on: [backend]

  backend:
    build: ./backend
    ports: ["8000:8000", "5678:5678"]
    volumes:
      - ./backend:/app
```

- **Orden**: `depends_on` asegura que backend arranque antes que frontend.
- **Volúmenes**: Bind mount del código fuente para hot-reload; `node_modules` es anónimo (evita sobreescribir con el del host).
- **Puertos**: 5173 (frontend), 8000 (API), 5678 (debugger Python).

---

## 6. Configuración del Frontend

### Vite (`vite.config.ts`)

```typescript
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    proxy: {
      "/api": {
        target: "http://backend:8000",
        changeOrigin: true,
      },
    },
  },
  resolve: {
    alias: { "@": path.resolve(__dirname, "./src") },
  },
});
```

- **Proxy reverso**: Cualquier request a `/api/*` se redirige a `http://backend:8000` con `changeOrigin: true`.
- **Alias `@`**: Resuelve a `./src` mediante `path.resolve(__dirname, "./src")` para imports como `@/components/ui/card`.
- **Host**: `0.0.0.0` permite acceso desde fuera del contenedor.

### TypeScript — Configuración multi-nivel

- `tsconfig.json`: Archivo raíz que referencia `tsconfig.app.json` y `tsconfig.node.json`.
- `tsconfig.app.json`: Configuración de la app con:
  - `target: es2023`, `lib: [ES2023, DOM, DOM.Iterable]`
  - `moduleResolution: bundler` (compatible con Vite)
  - `jsx: react-jsx`
  - **`strict: true` habilitado** (activa las 8 flags: strictNullChecks, noImplicitAny, strictFunctionTypes, strictBindCallApply, strictPropertyInitialization, noImplicitThis, alwaysStrict, useUnknownInCatchVariables)
  - Opciones adicionales: `noUnusedLocals`, `noUnusedParameters`, `erasableSyntaxOnly`, `noFallthroughCasesInSwitch`

### Variables de entorno

```typescript
// App.tsx
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";
```

- `VITE_API_BASE_URL`: Si se define, sobrescribe el origen de la API (útil si no se usa el proxy de Vite).
- No existe `.env.example` en la raíz ni en backend; solo en `frontend/.env.example`.

---

## 7. Variables de Entorno

| Variable | Ámbito | Propósito | Valor por defecto |
|----------|--------|-----------|-------------------|
| `VITE_API_BASE_URL` | Frontend | URL base de la API backend | `""` (usa proxy Vite) |
| `seed` (hardcodeado) | Backend | Semilla para datos mock | `42` |

**Nota**: No hay variables de entorno para CORS, puertos, debug, ni configuración de backend — todo está hardcodeado.

---

## 8. Estructura de Archivos del Proyecto

```
/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── main.py          # FastAPI app + CORS via env var + router
│       ├── _utils.py        # Modelos Pydantic + lógica negocio + validación (~200 líneas)
│       ├── routes.py        # 9 endpoints (controladores puros, ~60 líneas)
│   ├── tests/
│   │   ├── conftest.py      # Ajuste de sys.path
│   │   └── test_routes.py   # 23 tests (15 happy path + 8 validación)
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig*.json
│   ├── index.html
│   └── src/
│       ├── main.tsx         # Entry point (renderiza App)
│       ├── App.tsx          # Componente principal (fetch + render)
│       ├── index.css        # Tailwind CSS v4 + tema oscuro
│       ├── lib/
│       │   ├── financial-types.ts    # Interfaces compartidas
│       │   ├── financial-utils.ts    # Lógica de negocio (KPIs, monthly)
│       │   ├── financial-utils.test.ts  # Tests unitarios
│       │   ├── mock-data.ts          # Datos mock estáticos
│       │   └── utils.ts              # Utilidades (cn helper)
│       └── components/
│           ├── dashboard/
│           │   ├── dashboard-header.tsx
│           │   ├── kpi-card.tsx
│           │   ├── kpi-row.tsx
│           │   ├── income-outcome-chart.tsx
│           │   └── profit-percent-chart.tsx
│           └── ui/
│               ├── card.tsx
│               └── skeleton.tsx
├── AGENTS.md
├── ANALYSIS_SUMMARY.md
├── findings.md
├── verification.md
├── README.md
├── README.es.md
└── memory-bank/        ← recién creado
```

---

> **Documentación generada a partir del código fuente del repositorio.**
> Ver también: [`productContext.md`](./productContext.md), [`systemPatterns.md`](./systemPatterns.md), [`progress.md`](./progress.md).