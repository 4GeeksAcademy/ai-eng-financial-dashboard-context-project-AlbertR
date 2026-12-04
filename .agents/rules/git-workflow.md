# Git Workflow — Financial Metrics Dashboard

## Nombre
**git-workflow.md**

## Alcance
Reglas de flujo de trabajo Git, estructura de ramas, convenciones de commits, integración continua (CI/CD) y revisión de PRs para el repositorio `ai-eng-financial-dashboard-context-project-AlbertR`. Aplica a todo el repositorio.

## Justificación
El repositorio actual no tiene archivos de workflow de GitHub Actions visibles (hallazgo IV.3 en `findings.md`). No hay automatización de tests en PRs, ni convenciones de commits, ni estructura de ramas definida. Esto genera riesgos de regresiones no detectadas y falta de trazabilidad en los cambios.

---

## Guía Específica del Proyecto

### 1. Estructura de Ramas

```
main                    # Producción — solo merge via PR aprobado
├── develop             # Integración — rama base para features
│   ├── feature/*       # Nuevas funcionalidades
│   ├── fix/*           # Corrección de bugs
│   ├── refactor/*      # Refactorización de código
│   └── docs/*          # Cambios de documentación
└── release/*           # Preparación de release (cuando aplique)
```

**Convención de nombres:**
- `feature/nombre-descriptivo` — Ej: `feature/backend-modular-separation`
- `fix/issue-descripcion` — Ej: `fix/cors-origins-env-var`
- `refactor/area-descripcion` — Ej: `refactor/routes-to-services`
- `docs/que-documenta` — Ej: `docs/api-endpoints-guide`

### 2. Formato de Commits (Conventional Commits)

Usar [Conventional Commits](https://www.conventionalcommits.org/) para trazabilidad automática:

```
<tipo>(<alcance opcional>): <descripción>

[optional body]
```

**Tipos permitidos:**

| Tipo | Uso | Ejemplo real |
|------|-----|-------------|
| `feat` | Nueva funcionalidad | `feat(api): add comparison endpoint with validation` |
| `fix` | Corrección de bug | `fix(cors): replace wildcard origins with env variable` |
| `refactor` | Cambio de estructura sin funcionalidad nueva | `refactor(backend): extract models and services from routes.py` |
| `test` | Adición o modificación de tests | `test(backend): add date range validation tests` |
| `docs` | Documentación | `docs: add .agents/rules with backend and frontend conventions` |
| `chore` | Tareas de mantenimiento | `chore: add .env.example and update README` |
| `style` | Cambios de formato (sin lógica) | `style: apply ESLint fixes and format imports` |
| `ci` | Cambios en CI/CD | `ci: add GitHub Actions workflow for tests` |

**Ejemplos reales contextualizados al proyecto:**

```bash
# ❌ INCORRECTO
git commit -m "fixed stuff"
git commit -m "update routes"

# ✅ CORRECTO
git commit -m "feat(api): add metrics comparison endpoint with start/end date validation"
git commit -m "refactor(backend): extract Pydantic models from routes.py to models.py"
git commit -m "fix(security): replace CORS allow_origins=['*'] with env var"
git commit -m "test(frontend): add component tests for KPICard loading state"
git commit -m "ci: add GitHub Actions workflow for pytest and vitest"
```

### 3. Workflow de Pull Requests

Cada PR debe incluir:

1. **Título claro** con el tipo de cambio: `[Tipo] Descripción breve`
2. **Descripción** que explique el qué y el por qué
3. **Referencia a hallazgos** de `findings.md` cuando aplique

**Template de PR:**

```markdown
## Descripción
<!-- Explica qué cambio y por qué -->

## Hallazgo relacionado
<!-- findings.md referencia, ej: "Hallazgo I.2 — Backend Monolithic Route-Based Design" -->

## Cambios principales
- [x] Archivo 1: qué cambió
- [x] Archivo 2: qué cambió

## Tests
- [ ] Tests unitarios pasan: `pytest` / `vitest run`
- [ ] Nuevos tests agregados para el cambio
- [ ] Verificado manualmente con `docker compose up --build`

## Checklist
- [ ] Sigue las reglas en `.agents/rules/`
- [ ] No introduce regresiones
- [ ] Tipos actualizados si cambió interfaz pública
```

### 4. CI/CD con GitHub Actions

**Workflow mínimo (`./.github/workflows/test.yml`):**

```yaml
name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - run: pip install -r requirements.txt
      - run: python -m pytest --cov=app --cov-report=term-missing
      - run: python -m pytest --cov-fail-under=70

  frontend-tests:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: ./frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "24"
      - run: npm ci
      - run: npm run test -- --coverage
      - run: npm run lint
```

**Reglas:**
- Todo PR debe pasar tests de backend y frontend
- Coverage mínimo: 70% (backend y frontend)
- Linting debe pasar (`flake8`/`ruff` para Python, `eslint` para TypeScript)

### 5. Antes de Committear (Pre-commit Hooks)

Considerar usar `husky` + `lint-staged` para el frontend:

```json
// frontend/package.json (propuesta)
{
  "husky": {
    "hooks": {
      "pre-commit": "lint-staged"
    }
  },
  "lint-staged": {
    "*.ts": ["eslint --fix", "vitest related"],
    "*.tsx": ["eslint --fix"]
  }
}
```

Para el backend, usar `pre-commit`:

```yaml
# .pre-commit-config.yaml (propuesta)
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.0
    hooks:
      - id: ruff
      - id: ruff-format
```

### 6. Reglas para Agentes IA

Basado en `AGENTS.md`:

- Los agentes **deben** buscar reglas en `./.agents/rules/`
- Los agentes **deben** revisar `./.agents/skills/` si existe
- Los agentes **deben** consultar `memory-bank/` antes de modificar código
- **Nunca modificar** reglas sin actualizar también los hallazgos relacionados en `findings.md`

### 7. Política de Merge

| Situación | Acción |
|-----------|--------|
| Feature completo + tests + revisado | Merge a `develop` |
| Develop estable + tests pasan | PR a `main` |
| Fix crítico (seguridad, bug en prod) | Hotfix directo a `main` + backport a `develop` |
| Cambios de documentación | Pueden ir directo a `main` si son archivos `.md` |

### 8. Versionado

Usar versionado semántico (`major.minor.patch`) para releases:

```
v1.0.0  — Primer release estable
v1.1.0  — Nueva funcionalidad (backward compatible)
v1.1.1  — Bug fix
v2.0.0  — Breaking change
```

---
*Basado en hallazgos de `findings.md` (IV.3, V.1, V.2) y `AGENTS.md`.*