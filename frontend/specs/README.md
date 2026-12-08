# Frontend API and feature specification

This directory records the PM brief, verified API contract, and UI behavior decisions. It is specification only: it does not add dashboard components, frontend API calls, or backend behavior.

## Verification marks

| Mark | Meaning |
| --- | --- |
| ✅ | Confirmed in a real API response or `openapi.json`. |
| ❌ | Checked and incorrect: the PM request says one thing and the API says another. |
| ❓ | Not confirmed yet. |

Apply these marks to factual claims throughout the specs. Keep the original PM request in [`pm-brief.md`](./pm-brief.md) verbatim; its request text is not itself a verified API claim, so marks are recorded alongside it in [`verification.md`](./verification.md) instead.

## Source of truth

- Original, immutable product request: [`pm-brief.md`](./pm-brief.md)
- Verified API behavior, evidence and discrepancies: [`verification.md`](./verification.md)
- **API response/domain types (single source):** [`api-types.ts`](./api-types.ts)
- **API query parameter types (single source):** [`param-types.ts`](./param-types.ts)
- UI-only types used by component props (not API contract): [`ui-types.ts`](./ui-types.ts)
- Component layout and loading/empty/error states: [`components.md`](./components.md)
- Known API gaps, recommended resolutions and no-backend alternatives: [`implementation-plan.md`](./implementation-plan.md)

The types in the TypeScript files above are not duplicated in this README. Response fields trace to live OpenAPI schemas and sample responses; query parameters trace to live OpenAPI path definitions. Product requirements that the running API does not satisfy are marked as discrepancies in verification rather than assumed facts.

## Known API gaps and suggested resolutions

The following accepted product requirements are **not fully supported by the live API**. This section is a durable handoff for future maintainers; it documents work to consider and does not authorize or imply that code changes have been made. Evidence and detailed acceptance criteria are in [`verification.md`](./verification.md) and [`implementation-plan.md`](./implementation-plan.md).

| Gap | Current evidence | Preferred resolution | Alternative / limitation |
|---|---|---|---|
| Categories are global, not separated by B2B/B2C. | ❌ Live `MetricsFacets` exposes only `categories`. | Extend `GET /api/metrics/facets` with the approved target field `categories_by_business_type: { B2B: Category[]; B2C: Category[] }`; require both keys, including empty arrays, and document it in OpenAPI. | Without backend changes, the frontend could fetch all movements from existing `/api/metrics/b2b` and `/api/metrics/b2c` endpoints and derive unique categories. This requires frontend code, may transfer large payloads, and only lists categories present in returned movements; it does not literally provide the approved catalog from facets. Product must accept this semantic difference first. With no code changes at all, this gap cannot be functionally solved using the global category list. |
| Alert baseline is not exactly the previous three complete periods. | ❌ Live results use preceding periods present in a date-filtered summary; the number of periods and baseline vary with the selected start. The strict `>` check also omits equality at threshold. | Change the alert service/API contract to use exactly the three complete calendar months immediately before each visible month, independent of `start_date`; exclude partially covered visible months; emit on `increase_ratio >= threshold`; do not alert with insufficient history or zero baseline. | No frontend-only workaround can reliably reconstruct the missing alert history and exact server-side trigger from the current alert response alone. Keep the discrepancy visible and do not label the live baseline as the approved three-month average until corrected. |
| Empty income summary semantics are undocumented. | ❓ No contractual test currently confirms that a successful `[]` means zero income. | Product decision: treat a successful empty income summary as zero for those filters; document it in OpenAPI and add an endpoint test before considering it a verified API guarantee. HTTP failure remains unavailable, not zero. | Until the API contract/test is verified, record the UI behavior as an approved requirement, not as current live behavior. |

These preferred resolutions require future backend changes and tests. The existing scope remains documentation-only; no frontend/backend implementation is included here. See the plan for phase boundaries and verification criteria.

**Approved presentation decisions:** the dashboard header reflects the period present in returned results; the comparison page keeps its own date range during the app session; threshold changes apply on Enter or blur; monetary values use USD/`en-US` with zero decimals, and percentages use `en-US` with two decimals. These are UI requirements, not claims about current API behavior.

**Future backend/test checklist:** [`implementation-plan.md` — P2](./implementation-plan.md#p2--backend-and-tests) details the proposed model/service/OpenAPI work and the minimum deterministic cases for category facets, exact three-month alert baselines, partial-month boundaries, threshold equality, and empty income summaries. Treat it as a handoff checklist only; no such changes are implemented by this specification.

Paths and parameter rules below refer to the [Swagger UI](http://localhost:8000/docs) and its [OpenAPI contract](http://localhost:8000/openapi.json). All requests below are GETs without a body. ❓ UI outcomes are requirements, not verified implementation behavior. ✅ The service was live-checked on 2026-12-08; the container had been stopped and was started with `docker compose up -d backend`. Current OpenAPI details and observed samples are recorded in [`verification.md`](./verification.md). No unverified response fields are inferred here.

## Feature 1 — Home dashboard date filter

### Swagger-verified endpoints
✅ `GET /api/metrics/facets` supplies the dataset bounds; `GET /api/metrics` supplies the movements used by the existing home-dashboard KPIs and charts. Apply the selected dates to that `/api/metrics` request and to the alerts request in Feature 2. The home dashboard continues to derive its existing KPIs and charts from `/api/metrics`; it does not migrate to `/api/metrics/summary`.

### TypeScript request and response types
| Endpoint | Query type | Success response type |
|---|---|---|
| `/api/metrics/facets` | None | `FacetsResponse` |
| `/api/metrics` | `MetricsParams` | `MetricsResponse` (array of `FinancialMovement`) |
| `/api/metrics/summary` | `MetricsSummaryParams` | `SummaryResponse` |

### Parameter values, constraints and defaults
✅ Facets takes no parameters. All metrics and summary parameters below are optional.

| Parameter | Applies to | Rule |
|---|---|---|
| `start_date`, `end_date` | Metrics and summary | Calendar dates, `YYYY-MM-DD`. Omit each blank bound; omit both for all history. Start must not be after end. A same-day metrics query includes that day. |
| `category` | Metrics and summary | `suppliers`, `sales`, `operational`, `administrative`, `others`; omit for all categories. |
| `operation_type` | Metrics and summary | `income` or `outcome`; omit for both. |
| `group_by` | Summary only | `day`, `week`, `month`; default `month`. |
| `business_type` | Summary only | `B2B` or `B2C`; omit for both. |

### Edge cases and required UI outcomes
- **One date entered:** keep the other input blank. Show movements from the start day onward or through the end day, depending on which is set. Beside the inputs show «Rango disponible: {min_date} a {max_date}» from the global facets, not the filtered rows.
- **Reversed dates:** show «Hasta no puede ser anterior a Desde», send no new request and retain the last valid results. ✅ A reversed range or impossible date returned HTTP 422 on `/api/metrics`; the observed error bodies differed.
- **Dates outside the dataset (home and comparison):** the facets bounds are a reference, not input limits. Send valid dates as entered, without clamping them. For partial overlap, show only matching data. If a valid home query succeeds with no movements, retain the controls and show «No hay movimientos en este rango».

## Feature 2 — Home dashboard anomaly alerts

### Swagger-verified endpoints
✅ `GET /api/metrics/alerts` supplies one row per returned alert.

### TypeScript request and response types
`AlertsParams` → `AlertsResponse` (array of `AlertEntry`).

### Parameter values, constraints and defaults
✅ All query parameters are optional in the API.

| Parameter | Rule |
|---|---|
| `threshold` | Numeric ratio; API minimum `0`, no declared maximum, default `0.3`. The approved frontend range is `0.01`–`1.0` inclusive. |
| `group_by` | `day`, `week`, `month`; default `month`. |
| `business_type` | `B2B` or `B2C`; omit for both. |
| `start_date`, `end_date` | Use the active dashboard dates in `YYYY-MM-DD`; omit each blank bound and reject a reversed range in the UI. |

### Edge cases and required UI outcomes
- **Successful empty list:** keep the headers and show «No se detectaron anomalías para el umbral X», replacing X with the applied ratio.
- **Blank, nonnumeric or out-of-range threshold:** show «Introduce un umbral entre 0,01 y 1,00». Do not request new alerts; keep the results labeled with their last valid threshold.
- **Approved alert rule:** compare spending with the mean of the three immediately preceding complete periods of the selected `group_by`. The date range limits visible alerts, not their reference history. With sufficient history and a nonzero mean, return an alert when `(outcome_total - baseline_average) / baseline_average >= threshold`, including equality. Otherwise, insufficient history or a zero mean produces no percentage alert.
- **API discrepancy:** ❌ Without date bounds, June's `baseline_average` matches the mean of the six prior periods, not the required three. With `start_date=2026-03-01`, it matches the mean of March–May; with `start_date=2026-01-01`, it matches the mean of January–May. The live calculation therefore uses the preceding periods left inside the filtered summary; the count and baseline depend on the range start. The backend must use the approved three complete periods before each visible period, independent of that start date, and use that mean both to select rows and compute `increase_ratio` before the UI labels `baseline_average` «Media de los tres períodos anteriores».

## Feature 3 — B2B vs B2C income comparison

### Swagger-verified endpoints
✅ `GET /api/metrics/facets` supplies the global catalog; `GET /api/metrics/categories/top` supplies a separate ranking for each business line. `GET /api/metrics/summary` returns amounts by period. The approved source for both the chart and the percentages is each business's income summary.

**Approved requirement (3B):** facets must identify the available categories separately for B2B and B2C. ❌ The current `FacetsResponse` does not provide that breakdown; the facets API contract must be extended. This catalog is required API metadata, but it does not add rows to the comparison tables. The ranking alone determines the rows, order and amounts in each business's top five for the selected dates. Do not add a table row solely because a category is in the catalog. No separate UI control using the catalog has been specified.

### TypeScript request and response types
| Endpoint | Query type | Success response type |
|---|---|---|
| `/api/metrics/facets` | None | `FacetsResponse` |
| `/api/metrics/categories/top` | `TopCategoriesParams` | `TopCategoriesResponse` |
| `/api/metrics/summary` | `MetricsSummaryParams` | `SummaryResponse` |

### Other verified API type used outside these three feature flows

| Endpoint | Query type | Success response type |
|---|---|---|
| `/api/metrics/comparison` | `MetricsComparisonParams` (required `start_date`, `end_date`) | `MetricsComparison` |

### Parameter values, constraints and defaults
✅ Facets has no query parameters. All ranking and summary parameters are optional in the API; the B2B/B2C comparison feature explicitly chooses the following values.

| Parameter | Applies to | Rule for the comparison |
|---|---|---|
| `business_type` | Ranking and summary | `B2B` or `B2C`; request each separately. |
| `operation_type` | Ranking and summary | `income` or `outcome`; explicitly send `income` to both. Ranking defaults to `outcome`; summary is unfiltered if omitted. |
| `start_date`, `end_date` | Ranking and summary | Use identical `YYYY-MM-DD` bounds for both businesses and endpoints. Omit each blank bound; reject reversed dates in the UI. |
| `limit` | Ranking only | Integer `1`–`20` inclusive; default `5`. Request `5` for each panel. |
| `group_by` | Comparison summary only | `day`, `week`, `month`; default `month`. Sum `income` across all returned periods for that business. This summary supplies the comparison totals; it does not replace `/api/metrics` as the home dashboard's source. |
| `category` | Summary only | `suppliers`, `sales`, `operational`, `administrative`, `others`; omit to include all categories in the total. |

### Edge cases and required UI outcomes
- **Successful ranking:** only zero rows trigger «Sin categorías de ingresos B2B en este rango» or «Sin categorías de ingresos B2C en este rango» in the affected panel. For one to five rows, render exactly those rows, with no placeholders or empty message. This also applies when the selected dates extend beyond the dataset. A failed ranking shows a panel error instead.
- **Unavailable total:** if the summary request fails, show «Total no disponible» for that business, no bar, and «No disponible» for its percentages. Keep the other business's available total visible. Product has approved treating a successful empty income summary (`[]`) as zero, but its contractual verification remains unresolved; do not present that interpretation as a guaranteed live API contract yet. An empty ranking does not establish a zero total.
- **Available total:** use the same full business income for the bar and each row's share (`100 × total_amount / business income`), never the top-five subtotal. For a confirmed zero, label the bar `$0` (USD, `en-US`, zero decimal places) and show «No aplicable» instead of dividing by zero.
