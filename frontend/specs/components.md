# Especificación de componentes

Fuentes: [pedido del PM](./pm-brief.md), [verificación y decisiones](./verification.md), [tipos de respuesta](./api-types.ts), [tipos de parámetros](./param-types.ts) y [tipos de interfaz](./ui-types.ts) (`RequestStatus`). ❓ Los textos y comportamientos de interfaz que siguen son una especificación, no una implementación verificada. Cada control tendrá una etiqueta visible; sus mensajes de validación y estado también serán accesibles para lectores de pantalla.

## Funcionalidad 1 — Filtro de fechas del dashboard

### 1. Propósito

Filtrar todos los datos del dashboard por el período elegido sin perder de vista las fechas disponibles.

### 2. Componentes

`DateRangeFilterBar`, encima de los indicadores y gráficos, con dos controles etiquetados «Desde» y «Hasta» y el rango de referencia a su lado.

### 3. Props de cada componente

**DateRangeFilterBar**

| Nombre | Tipo | Obligatoria sí/no | Descripción |
|---|---|---|---|
| value | `DateRangeFilter` | Sí | Filtro aplicado; un extremo ausente deja ese lado abierto. |
| onChange | `(range: DateRangeFilter) => void` | Sí | Notifica un rango válido para actualizar indicadores, gráficos, tablas y alertas con las mismas fechas. |
| facets | `FacetsResponse` | No | Muestra «Rango disponible: {min_date} a {max_date}» en `YYYY-MM-DD`, sin rellenar automáticamente los controles. |
| facetsStatus | `RequestStatus` | Sí | Estado de la consulta de referencia, independiente de la consulta de movimientos. |

### 4. Estados

| Estado | Qué ve exactamente el usuario |
|---|---|
| Cargando | «Cargando rango disponible…» junto a los controles mientras se consultan las facetas. Al aplicar fechas, cada sección pendiente muestra «Actualizando datos…». |
| Vacío | Con ambos campos en blanco se muestra todo el historial, no una pantalla vacía. Si la consulta termina sin movimientos, se mantienen los controles y se muestra «No hay movimientos en este rango». |
| Error | Si fallan las facetas: «No se pudo cargar el rango disponible»; las fechas siguen siendo editables. Si falla una consulta filtrada: «No se pudieron cargar los datos» en la sección afectada, no un mensaje de cero resultados. |
| Dato parcial o inválido | Solo «Desde»: se envía `start_date` y se muestran datos desde ese día. Solo «Hasta»: se envía `end_date` y se muestran datos hasta ese día. Una fecha imposible muestra «Introduce una fecha válida»; un rango invertido, «Hasta no puede ser anterior a Desde». No se consulta ni se reemplaza el último resultado válido. Si falta un límite en las facetas, se indica «Rango disponible incompleto» sin inventarlo. |

### 5. Decisiones aplicadas

- ✅ Las fechas son opcionales en métricas, resumen, alertas y ranking. Se envía cada fecha presente en `YYYY-MM-DD`; no se envían cadenas vacías. En `/api/metrics` se verificó que un rango de un solo día incluye los movimientos de ese día.
- ✅ Las facetas proporcionan `min_date` y `max_date` globales, no límites recalculados para el filtro activo. Un rango invertido o una fecha imposible devolvieron 422 en métricas; la interfaz valida antes de solicitar datos.

## Funcionalidad 2 — Tabla de alertas de gasto

### 1. Propósito

Mostrar debajo de los gráficos los períodos con aumentos de gasto para el umbral y el rango de fechas activos.

### 2. Componentes

`AnomalyAlertsTable`, con el control numérico «Umbral» y una tabla de cuatro columnas.

| Columna | Campo y tipo de `AlertEntry` | Formato visible |
|---|---|---|
| Período | `period: string` | Etiqueta tal como llega, por ejemplo `2026-03`; no se convierte en una fecha diaria. |
| Gasto registrado | `outcome_total: number` | Importe con separador de miles y dos decimales, por ejemplo `88.076,90`. |
| Promedio de referencia | `baseline_average: number` | Mismo formato que el gasto, por ejemplo `59.977,58`. |
| Aumento | `increase_ratio: number` | Porcentaje con dos decimales: `0.4685` se muestra como `46,85 %`. |

### 3. Props de cada componente

**AnomalyAlertsTable**

| Nombre | Tipo | Obligatoria sí/no | Descripción |
|---|---|---|---|
| params | `AlertsParams` | Sí | Consulta aplicada: usa las fechas del dashboard y un umbral inicial de `0.3`. |
| onThresholdChange | `(threshold: number) => void` | Sí | Solicita las alertas con el nuevo ratio válido sin cambiar las fechas. |
| alerts | `AlertsResponse` | No | Filas de la consulta aplicada; solo una lista recibida con éxito puede indicar que no hay anomalías. |
| status | `RequestStatus` | Sí | Distingue una respuesta pendiente o fallida de una respuesta vacía. |

### 4. Estados

| Estado | Qué ve exactamente el usuario |
|---|---|
| Cargando | Se conservan el control y las cabeceras; el cuerpo muestra «Cargando alertas…». |
| Vacío | Si llega `[]`, una fila ocupa las cuatro columnas: «No se detectaron anomalías para el umbral X», donde X es el ratio aplicado, por ejemplo `0,3`. |
| Error | «No se pudieron cargar las alertas para este período» bajo las cabeceras; no se muestra el mensaje de ausencia de anomalías. |
| Dato parcial o inválido | Un umbral vacío, no numérico, menor que `0.01` o mayor que `1.0` muestra «Introduce un umbral entre 0,01 y 1,00». No se envía la consulta y se conserva el resultado identificado con su último umbral válido. Si una fila tiene un campo ausente o inválido, su celda muestra «No disponible»; el resto sigue visible. |

### 5. Decisiones aplicadas

- ✅ La API declara un mínimo de `0`, sin máximo, y un valor predeterminado de `0.3`. La decisión para la interfaz es aceptar solo `0.01`–`1.0`, ambos incluidos; el valor enviado es un ratio, no un porcentaje.
- ❌ En junio de 2026 `baseline_average` no coincidió con la media de los tres meses anteriores. Se presenta el valor devuelto sin recalcularlo ni etiquetarlo «media de tres períodos». ❓ La fórmula definitiva sigue pendiente del PM.

## Funcionalidad 3 — Comparativa de ingresos B2B y B2C

### 1. Propósito

Comparar las principales categorías y los ingresos totales de B2B y B2C en el mismo rango de fechas.

### 2. Componentes

`DateRangeFilterBar` encabeza la página. Debajo hay dos paneles `IncomeRankingPanel` en paralelo: B2B a la izquierda y B2C a la derecha. Cada tabla tiene las columnas «Categoría», «Ingresos» y «% del total del grupo». Un solo `IncomeComparisonChart` debajo de ambos paneles muestra dos barras en la misma escala: una para todos los ingresos B2B del rango y otra para todos los ingresos B2C del mismo rango, no para las sumas de los top-5.

### 3. Props de cada componente

**DateRangeFilterBar** (mismo contrato que en la funcionalidad 1)

| Nombre | Tipo | Obligatoria sí/no | Descripción |
|---|---|---|---|
| value | `DateRangeFilter` | Sí | Fechas comunes de la comparación. |
| onChange | `(range: DateRangeFilter) => void` | Sí | Actualiza los dos rankings y los dos totales con el mismo rango válido. |
| facets | `FacetsResponse` | No | Límites globales de fecha para la referencia visual. |
| facetsStatus | `RequestStatus` | Sí | Estado de esa referencia. |

**IncomeRankingPanel** (una instancia por negocio)

| Nombre | Tipo | Obligatoria sí/no | Descripción |
|---|---|---|---|
| params | `TopCategoriesParams & { business_type: BusinessType; operation_type: "income"; limit: 5 }` | Sí | Identifica el negocio del panel, limita el ranking a cinco ingresos por categoría y conserva las fechas compartidas. |
| entries | `TopCategoriesResponse` | No | Una fila por categoría devuelta, sin completar artificialmente hasta cinco; muestra `category` y `total_amount` con dos decimales. |
| status | `RequestStatus` | Sí | Estado del ranking de este negocio, independiente del otro panel. |
| groupIncome | `number` | No | Total de ingresos del negocio y rango, no del ranking: suma de `income` de `SummaryResponse` pedido con `MetricsSummaryParams` (mismo `business_type`, `operation_type: "income"` y fechas). Denominador propuesto para la columna de porcentaje. |

**IncomeComparisonChart**

| Nombre | Tipo | Obligatoria sí/no | Descripción |
|---|---|---|---|
| range | `DateRangeFilter` | Sí | Rango común al que corresponden las barras. |
| totals | `Partial<Record<BusinessType, number>>` | Sí | Importes totales por negocio: la clave B2B es el primer dato y B2C el segundo. Cada valor se calcula sumando `income` de `SummaryResponse`, pedido con `MetricsSummaryParams` (`business_type` del negocio, `operation_type: "income"` y las fechas comunes); la API no lo devuelve directamente. Una clave ausente no equivale a cero. |
| statusByBusiness | `Record<BusinessType, RequestStatus>` | Sí | Permite indicar por separado un total pendiente, disponible o fallido. |

### 4. Estados

| Estado | Qué ve exactamente el usuario |
|---|---|
| Cargando | Cada panel pendiente conserva su título y muestra «Cargando categorías B2B…» o «Cargando categorías B2C…». El gráfico indica «Calculando total…» para el negocio pendiente. |
| Vacío | Si el top-5 B2B llega vacío, ese panel muestra «Sin categorías de ingresos B2B en este rango»; si el B2C llega vacío, el suyo muestra «Sin categorías de ingresos B2C en este rango». Si ambos están vacíos, aparecen ambos mensajes. El gráfico usa sus propios totales: no deduce un cero de un ranking vacío. |
| Error | Si falla un ranking, solo ese panel muestra «No se pudo cargar el ranking de B2B» o «No se pudo cargar el ranking de B2C». Si falla un total, el gráfico indica «Total no disponible» junto a ese negocio y conserva el otro dato disponible. |
| Dato parcial o inválido | Con una a cuatro categorías se muestran solo esas filas. Si el total falta o no es válido, no se dibuja una barra ficticia y el porcentaje muestra «No disponible». Un total confirmado de cero se etiqueta `0,00` en el gráfico; se propone «No aplicable» en el porcentaje para no dividir por cero. Un rango inválido conserva la comparación anterior y muestra el aviso del filtro. |

### 5. Decisiones aplicadas

- ❌ Las facetas no separan las categorías por negocio. ✅ `FacetsResponse.categories` es un catálogo global. La decisión aprobada es mostrar solo las categorías devueltas por el ranking de **cada** negocio con `operation_type=income` y `limit=5`, aunque sean menos.
- ✅ El ranking no devuelve el porcentaje y una suma parcial no equivale al ingreso total. ❓ Pendiente del PM: obtener cada total sumando `income` del resumen del mismo negocio y rango, usarlo para su barra y calcular `100 × total_amount / total del negocio` para cada fila. Mostrar el porcentaje con dos decimales y «No aplicable» si el denominador es cero son propuestas de presentación, no decisiones aprobadas.
