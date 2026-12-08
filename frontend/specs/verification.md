# Verificación

## Mis dudas antes de mirar la API
- Funcionalidad 1:
  - ¿Qué datos debe mostrar el dashboard si solo se indica la fecha de inicio?
  - ¿Se incluyen los movimientos que caen exactamente en la fecha de inicio o en la fecha de fin?
- Funcionalidad 2:
  - Si el filtro de fechas está activo, ¿se usan períodos anteriores al inicio del rango para calcular la media de los tres períodos previos?
  - Si el gasto aumenta exactamente un 30 % y el umbral es `0.3`, ¿debe aparecer una alerta?
- Funcionalidad 3:
  - ¿Cómo se distingue en la respuesta de facetas qué categorías corresponden a B2B y cuáles a B2C?
  - ¿El gráfico compara todos los ingresos de cada línea de negocio en el rango elegido o solo la suma de sus cinco categorías principales?

## Afirmaciones verificadas

Fuente del contrato: [OpenAPI](http://localhost:8000/openapi.json). Las tres peticiones enlazadas devolvieron HTTP 200. «Obligatorio» indica si el parámetro debe enviarse o si el campo debe estar presente en la respuesta. Los ejemplos observados no son límites del contrato.

### Facetas — `GET /api/metrics/facets`

✅ El endpoint no declara parámetros. La [respuesta real de facetas](http://localhost:8000/api/metrics/facets) fue un objeto.

| Campo de respuesta | Tipo | Obligatorio | Valores válidos y evidencia observada | Fuente | Estado |
|---|---|---|---|---|---|
| `operation_types` | array de strings | Sí | `income`, `outcome`; se recibieron ambos. | `MetricsFacets` + respuesta | ✅ |
| `business_types` | array de strings | Sí | `B2B`, `B2C`; se recibieron ambos. | `MetricsFacets` + respuesta | ✅ |
| `categories` | array de strings | Sí | `suppliers`, `sales`, `operational`, `administrative`, `others`; se recibieron los cinco en una sola lista, sin agrupación por negocio. | `MetricsFacets` + respuesta | ✅ |
| `min_date` | string (date) | Sí | Fecha `YYYY-MM-DD`; se recibió `2025-12-02`. | `MetricsFacets` + respuesta | ✅ |
| `max_date` | string (date) | Sí | Fecha `YYYY-MM-DD`; se recibió `2026-11-27`. | `MetricsFacets` + respuesta | ✅ |

### Alertas — `GET /api/metrics/alerts`

| Parámetro de consulta | Tipo | Obligatorio | Valores válidos según el esquema | Fuente | Estado |
|---|---|---|---|---|---|
| `threshold` | number | No | Mínimo `0` inclusive; sin máximo declarado. Por defecto `0.3`, también usado en la petición. El intervalo `0.01`–`1.0` del PM no es el límite declarado por la API. | OpenAPI: `alerts`, `parameters` | ✅ |
| `group_by` | string | No | `day`, `week`, `month`; por defecto `month`. | OpenAPI: `alerts`, `parameters` | ✅ |
| `start_date` | string (date) o null | No | Fecha `YYYY-MM-DD`; se puede omitir. | OpenAPI: `alerts`, `parameters` | ✅ |
| `end_date` | string (date) o null | No | Fecha `YYYY-MM-DD`; se puede omitir. | OpenAPI: `alerts`, `parameters` | ✅ |
| `business_type` | string o null | No | `B2B` o `B2C`; se puede omitir. | OpenAPI: `alerts`, `parameters` | ✅ |

✅ La [respuesta real con `threshold=0.3`](http://localhost:8000/api/metrics/alerts?threshold=0.3) fue un array con tres alertas. Los ejemplos corresponden al primer elemento.

| Campo de cada alerta | Tipo | Obligatorio | Valores válidos y ejemplo observado | Fuente | Estado |
|---|---|---|---|---|---|
| `period` | string | Sí | Sin patrón declarado; se recibió `2026-03` con agrupación mensual. | `MetricsAlert` + respuesta | ✅ |
| `outcome_total` | number | Sí | Sin límites declarados; se recibió `88076.9`. | `MetricsAlert` + respuesta | ✅ |
| `baseline_average` | number | Sí | Sin límites declarados; se recibió `59977.58`. | `MetricsAlert` + respuesta | ✅ |
| `increase_ratio` | number | Sí | Sin límites declarados; se recibió `0.4685`. | `MetricsAlert` + respuesta | ✅ |

❌ En junio de 2026, la media de marzo, abril y mayo en el [resumen mensual](http://localhost:8000/api/metrics/summary?group_by=month) es `60192.76`, pero la alerta devuelve `60085.17`. ✅ Este último valor coincide, redondeado a dos decimales, con la media de los seis meses anteriores de esa consulta. El ejemplo descarta la regla de tres períodos del PM; no demuestra una fórmula universal. ❓ Pendiente del PM: aceptar la referencia de la API o mantener el requisito de tres períodos.

### Categorías principales — `GET /api/metrics/categories/top`

| Parámetro de consulta | Tipo | Obligatorio | Valores válidos según el esquema | Fuente | Estado |
|---|---|---|---|---|---|
| `operation_type` | string | No | `income` u `outcome`; por defecto `outcome`. Se solicitó `income`. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `limit` | integer | No | De `1` a `20` inclusive; por defecto `5`. Se solicitó `5`. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `start_date` | string (date) o null | No | Fecha `YYYY-MM-DD`; se puede omitir. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `end_date` | string (date) o null | No | Fecha `YYYY-MM-DD`; se puede omitir. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `business_type` | string o null | No | `B2B` o `B2C`; se puede omitir. | OpenAPI: `categories/top`, `parameters` | ✅ |

✅ La [respuesta real con `operation_type=income` y `limit=5`](http://localhost:8000/api/metrics/categories/top?operation_type=income&limit=5) fue un array con dos elementos. Ni el esquema ni la respuesta incluyen un campo de porcentaje del total del grupo.

| Campo de cada categoría | Tipo | Obligatorio | Valores válidos y evidencia observada | Fuente | Estado |
|---|---|---|---|---|---|
| `category` | string | Sí | `suppliers`, `sales`, `operational`, `administrative`, `others`; se recibieron `sales` y `others`. | `TopCategoryItem` + respuesta | ✅ |
| `operation_type` | string | Sí | `income` u `outcome`; se recibió `income` en ambos elementos. | `TopCategoryItem` + respuesta | ✅ |
| `total_amount` | number | Sí | Sin límites declarados; se recibieron `1132097.38` (`sales`) y `126049.49` (`others`). | `TopCategoryItem` + respuesta | ✅ |

### Fechas y errores de validación

✅ Según [OpenAPI](http://localhost:8000/openapi.json), `start_date` y `end_date` son opcionales en métricas, resumen, alertas y ranking; en `/api/metrics/comparison` ambas son obligatorias. En `/api/metrics`, la [consulta del 1 de marzo](http://localhost:8000/api/metrics?start_date=2026-03-01&end_date=2026-03-01) devolvió movimientos de ese día: ambos extremos están incluidos en ese endpoint.

✅ Un [rango invertido](http://localhost:8000/api/metrics?start_date=2026-03-02&end_date=2026-03-01) y una [fecha imposible](http://localhost:8000/api/metrics?start_date=2026-02-30) devolvieron HTTP 422. En el primer caso `detail` fue texto; en el segundo, una lista de errores. La evidencia de estas formas es la respuesta real: OpenAPI describe el 422 sin especificar su cuerpo.

### Propuesta pendiente: total y porcentaje por negocio

✅ Con B2B y sin fechas, sumar `income` en el [resumen de ingresos](http://localhost:8000/api/metrics/summary?business_type=B2B&operation_type=income) dio `615540.72`; el [ranking limitado a una categoría](http://localhost:8000/api/metrics/categories/top?business_type=B2B&operation_type=income&limit=1) devolvió `557903.97`. Un ranking parcial no es el total del grupo.

❓ Propuesta sin aprobar: usar la suma de `income` del resumen del mismo negocio y rango para el gráfico y como denominador de `100 × total_amount / ingresos del grupo`. Si el denominador es cero, no dividir; queda pendiente acordar cómo mostrar ese caso.

## Decisiones
| Duda | Decisión | Quién la confirma (yo / el PM) |
|---|---|---|
| ¿Qué categorías mostrar por negocio si facetas devuelve una lista global? | Mostrar solo las categorías que devuelva el ranking de ingresos con `business_type=B2B` o `business_type=B2C` y `limit=5`, aunque sean menos de cinco. | yo |
| ¿Qué intervalo debe admitir el control de umbral? | Mantener el intervalo `0.01`–`1.0`, ambos extremos incluidos, y validarlo en el control sin cambiar el backend. | yo |
