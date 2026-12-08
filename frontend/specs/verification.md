# Verification

## Initial questions (preserved from the initial review)

The following questions were recorded before inspecting the API. Their current status is noted without removing the original questions.

- Feature 1:
  - What data should the dashboard show when only a start date is provided? **Resolved by the approved decision:** apply whichever date bounds are provided to `/api/metrics` and `/api/metrics/alerts`; empty bounds are omitted. The `/api/metrics` endpoint was verified to include both endpoints of a supplied date range. **Approved future behavior; not a claim that a UI implementation is present.**
  - Are movements that fall exactly on the start date or end date included? **Resolved for verified live `/api/metrics`:** yes, both endpoints are inclusive. The same inclusion rule has not been asserted here for every other endpoint.
- Feature 2:
  - If the date filter is active, are periods before the start of the range used to calculate the average of the previous three periods? **Resolved by the approved decision:** the desired baseline uses the three immediately preceding complete calendar months, even if they precede `start_date`. **The verified live implementation does not generally satisfy this decision.**
  - If spending increases by exactly 30% and the threshold is `0.3`, should an alert appear? **Resolved by the approved decision:** yes, equality activates an alert (`>=`). **This is approved future behavior, not verified live behavior.**
- Feature 3:
  - How can the facets response distinguish which categories belong to B2B and which to B2C? **Resolved by the approved target contract:** required API metadata `categories_by_business_type` with `B2B` and `B2C` lists, both present even when empty. **Not present in the verified live API. It is catalog metadata only: it does not add table rows, and no use of it by a UI control is specified.**
  - Does the chart compare all revenue for each business line in the selected range, or only the sum of its five top categories? **Resolved by the approved decision:** use the full `income` total from summary for each business line and range; the top-category ranking neither supplies nor limits the total.

## Verified claims

Contract source: [OpenAPI](http://localhost:8000/openapi.json). The three linked requests returned HTTP 200. “Required” indicates whether a parameter must be sent or a response field must be present. Observed examples are not contract limits.

✅ **Live revalidation — 2026-12-08:** `/docs` and `/openapi.json` returned HTTP 200 (OpenAPI 3.1.0, `Financial Metrics API`). The backend container was stopped — `docker compose ps` showed no active services — so no process was listening on `8000`; after starting the existing service with `docker compose up -d backend`, `/health` returned `{"status":"ok"}`. The routes, schemas, and examples described below were checked again. GET requests were read-only; no backend code was changed.

### Facets — `GET /api/metrics/facets`

✅ The endpoint declares no parameters. The [actual facets response](http://localhost:8000/api/metrics/facets) was an object.

| Response field | Type | Required | Valid values and observed evidence | Source | Status |
|---|---|---|---|---|---|
| `operation_types` | array of strings | Yes | `income`, `outcome`; both were received. | `MetricsFacets` + response | ✅ |
| `business_types` | array of strings | Yes | `B2B`, `B2C`; both were received. | `MetricsFacets` + response | ✅ |
| `categories` | array of strings | Yes | `suppliers`, `sales`, `operational`, `administrative`, `others`; all five were received in one list, without grouping by business. | `MetricsFacets` + response | ✅ |
| `min_date` | string (date) | Yes | Date `YYYY-MM-DD`; received `2025-12-02`. | `MetricsFacets` + response | ✅ |
| `max_date` | string (date) | Yes | Date `YYYY-MM-DD`; received `2026-11-27`. | `MetricsFacets` + response | ✅ |

### Alerts — `GET /api/metrics/alerts`

| Query parameter | Type | Required | Schema-valid values | Source | Status |
|---|---|---|---|---|---|
| `threshold` | number | No | Minimum `0` inclusive; no maximum declared. Default `0.3`, also used in the request. The PM's `0.01`–`1.0` interval is not the limit declared by the API. | OpenAPI: `alerts`, `parameters` | ✅ |
| `group_by` | string | No | `day`, `week`, `month`; default `month`. | OpenAPI: `alerts`, `parameters` | ✅ |
| `start_date` | string (date) or null | No | Date `YYYY-MM-DD`; may be omitted. | OpenAPI: `alerts`, `parameters` | ✅ |
| `end_date` | string (date) or null | No | Date `YYYY-MM-DD`; may be omitted. | OpenAPI: `alerts`, `parameters` | ✅ |
| `business_type` | string or null | No | `B2B` or `B2C`; may be omitted. | OpenAPI: `alerts`, `parameters` | ✅ |

✅ The [actual response with `threshold=0.3`](http://localhost:8000/api/metrics/alerts?threshold=0.3) was an array containing three alerts. Examples below refer to the first item.

| Field in each alert | Type | Required | Valid values and observed example | Source | Status |
|---|---|---|---|---|---|
| `period` | string | Yes | No pattern declared; received `2026-03` with monthly grouping. | `MetricsAlert` + response | ✅ |
| `outcome_total` | number | Yes | No limits declared; received `88076.9`. | `MetricsAlert` + response | ✅ |
| `baseline_average` | number | Yes | No limits declared; received `59977.58`. | `MetricsAlert` + response | ✅ |
| `increase_ratio` | number | Yes | No limits declared; received `0.4685`. | `MetricsAlert` + response | ✅ |

❌ For June 2026, the average of March, April, and May in the [monthly summary](http://localhost:8000/api/metrics/summary?group_by=month) is `60192.76`, but the alert returns `60085.17`. ✅ The latter value, rounded to two decimal places, matches the average of the six preceding months in that query. This example rules out the PM's three-period rule for this result; it does not establish a universal formula. The three-period requirement remains in force: this discrepancy requires an API change.

### Top categories — `GET /api/metrics/categories/top`

| Query parameter | Type | Required | Schema-valid values | Source | Status |
|---|---|---|---|---|---|
| `operation_type` | string | No | `income` or `outcome`; default `outcome`. Requested `income`. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `limit` | integer | No | From `1` to `20` inclusive; default `5`. Requested `5`. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `start_date` | string (date) or null | No | Date `YYYY-MM-DD`; may be omitted. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `end_date` | string (date) or null | No | Date `YYYY-MM-DD`; may be omitted. | OpenAPI: `categories/top`, `parameters` | ✅ |
| `business_type` | string or null | No | `B2B` or `B2C`; may be omitted. | OpenAPI: `categories/top`, `parameters` | ✅ |

✅ The [actual response with `operation_type=income` and `limit=5`](http://localhost:8000/api/metrics/categories/top?operation_type=income&limit=5) was an array with two items. Neither the schema nor the response includes a percentage-of-group-total field.

| Field in each category | Type | Required | Valid values and observed evidence | Source | Status |
|---|---|---|---|---|---|
| `category` | string | Yes | `suppliers`, `sales`, `operational`, `administrative`, `others`; received `sales` and `others`. | `TopCategoryItem` + response | ✅ |
| `operation_type` | string | Yes | `income` or `outcome`; received `income` in both items. | `TopCategoryItem` + response | ✅ |
| `total_amount` | number | Yes | No limits declared; received `1132097.38` (`sales`) and `126049.49` (`others`). | `TopCategoryItem` + response | ✅ |

### Dates and validation errors

✅ According to [OpenAPI](http://localhost:8000/openapi.json), `start_date` and `end_date` are optional for metrics, summary, alerts, and ranking; both are required for `/api/metrics/comparison`. For `/api/metrics`, the [March 1 query](http://localhost:8000/api/metrics?start_date=2026-03-01&end_date=2026-03-01) returned movements from that day: both endpoints are inclusive for this endpoint.

✅ A [reversed range](http://localhost:8000/api/metrics?start_date=2026-03-02&end_date=2026-03-01) and an [impossible date](http://localhost:8000/api/metrics?start_date=2026-02-30) returned HTTP 422. In the first case `detail` was text; in the second, a list of errors. These response shapes are based on actual responses: OpenAPI describes 422 without specifying its body.

✅ The impossible-date response's `detail` was observed to contain `loc` (`["query", "start_date"]`), `msg` (message), `type` (`date_from_datetime_parsing`), `input` (`2026-02-30`), and `ctx` (error context). This is an example, not an OpenAPI schema for all errors.

### Business totals and percentages

✅ For B2B without dates, summing `income` in the [income summary](http://localhost:8000/api/metrics/summary?business_type=B2B&operation_type=income) yielded `615540.72`; the [ranking limited to one category](http://localhost:8000/api/metrics/categories/top?business_type=B2B&operation_type=income&limit=1) returned `557903.97`. A partial ranking is not the group total.

❓ The meaning of `[]` is not yet confirmed by OpenAPI or a contractual test. Approved Product decision (see P0): the UI should treat a successful empty summary response with `operation_type=income` as zero for the requested filters. **The contractual verification of this empty-summary behavior remains unresolved.** Do not present it as guaranteed live behavior until documented and tested. An HTTP error remains “Total unavailable.”

### Alert-specific revalidation — 2026-12-08

✅ Live OpenAPI continues to describe `MetricsAlert` as the four required fields `period: string`, `outcome_total: number`, `baseline_average: number`, and `increase_ratio: number`; `threshold` has minimum `0`, no declared maximum, and default `0.3`. It does not document the baseline formula or whether references before the filter's start date are included.

✅ Without a date filter, `/api/metrics/alerts?threshold=0.3` returned alerts for March, June, and August 2026. For June it returned `baseline_average: 60085.17`; the unfiltered monthly summary shows these six preceding periods: December `103378.98`, January `51690.68`, February `24863.08`, March `88076.90`, April `51665.68`, and May `40835.71`. Their average is `60085.17` rounded to two decimal places.

✅ With `start_date=2026-03-01&end_date=2026-06-30`, the June alert returned `baseline_average: 60192.76`, equal to the average of March, April, and May. With `start_date=2026-01-01&end_date=2026-06-30`, it returned `51426.41`, the average of the five periods January–May. This confirms that the calculation uses preceding periods present in the already-filtered summary: the number depends on the range start, and there is no evidence that exactly three periods are required or that history before the range is queried. The interface requirement remains three immediately preceding complete periods, and the range must filter visible alerts; the live implementation does not generally satisfy it. ❌

✅ Live responses from `/api/metrics/facets`, `/api/metrics?start_date=2026-03-01&end_date=2026-03-01`, `/api/metrics/alerts?threshold=0.3`, `/api/metrics/summary?group_by=month`, `/api/metrics/categories/top?operation_type=income&limit=5`, and `/api/metrics/comparison?start_date=2026-03-01&end_date=2026-03-31` returned HTTP 200. Facets retained a global category list (without grouping by business); the one-day movement response included two rows; the income ranking returned two rows, not five; and the comparison returned `current_period`, `previous_period`, `delta_abs`, and `delta_pct`.

## Decisions

| Question | Decision | Confirmed by (me / PM) |
|---|---|---|
| Where do the per-business catalog and each table's rows come from? | Extend facets to identify available categories separately for B2B and B2C. The income ranking for each business and range determines the top-5 rows, their order, and amounts; it does not replace the catalog. | PM (3B) |
| Are dates outside the historical range rejected? | No. On the home dashboard and comparison view, the bounds are guidance. Send a valid range without clipping it and show matching data or the appropriate empty state if the query succeeds without results. | PM (1) |
| What does “top 5” mean when fewer rows are returned? | Up to five per business. With one to four rows, show them without padding or a warning. With zero, show the empty message only in the affected panel. A failure shows an error, not an empty state. | PM (5) |
| What interval should the threshold control accept? | Keep the interval `0.01`–`1.0`, both endpoints inclusive, and validate it in the control without changing the backend. | Me |
| What triggers an alert? | Use the average of the three immediately preceding complete periods, including periods before “From.” Filter visible alerts by date; emit a row if the increase reaches or exceeds the threshold. With insufficient history or a zero average, do not emit a percentage alert. | PM (2A) |
| How should bars and percentages be calculated? | Sum `income` across all summary periods for the same business and range, without a category filter. Use that total for the bar and as the denominator for each category percentage, never the ranking subtotal. | PM (4A) |
| How should zero be distinguished from unknown? | Confirmed zero: show `$0` in the bar and “Not applicable” for the percentage. A failed summary or an empty summary whose meaning is unconfirmed: “Total unavailable,” no bar, and “Unavailable” for the percentage. | PM |

### Latest confirmed decisions — implementation requirements, 2026-12-08

These are approved desired behaviors. Approval does not change the live API contract or prove that the behavior has been implemented.

| Topic | Latest confirmed decision | Status/evidence |
|---|---|---|
| Home KPIs and charts | Keep home KPIs and charts sourced from `/api/metrics`. Apply the selected dates to that endpoint and to `/api/metrics/alerts`. | Approved behavior; the live `/api/metrics` endpoint accepts optional date bounds, and live alerts accepts them. UI implementation is not verified here. |
| Summary use | Use `/api/metrics/summary` only to obtain B2B/B2C income totals for the comparison. Do not use it as the source for home KPIs/charts. | Approved behavior; empty-summary contractual verification remains unresolved. |
| Monetary display | Format every monetary display, including ranking rows, as USD with locale `en-US` and zero decimal places. | Approved presentation requirement; distinct from raw API values. |
| Percentage display | Format percentages with locale `en-US` and two decimal places. Preserve API ratios and convert to percentages only for presentation. | Approved presentation requirement. |
| Business-specific facets | `categories_by_business_type` is required API metadata for the B2B/B2C catalogs. It must not add rows to ranking tables; only ranking responses determine table rows. No use of the catalog by a UI control is specified. | Approved target contract, not live schema. Live facets currently expose only global `categories`. |
| Independent date ranges | The home dashboard and B2B/B2C comparison keep independent ranges; each page retains its latest range for the app session. | Approved UI requirement; implementation pending. |
| Dashboard heading | Show the period represented by the received results, not necessarily the dates entered. Global dates/facets remain a separate reference. | Approved UI requirement; consistent with the current `computePeriodLabel` calculation. |
| Threshold application | Apply the value on Enter or blur; do not query on each keystroke. Validate `0.01`–`1.0`, inclusive, and keep the last valid applied value identifiable. | Approved UI requirement; live API declares minimum `0`, no maximum, and default `0.3` (see above). |
| Alert grouping | Use monthly grouping for the first release; do not add a day/week/month selector. | Approved UI requirement; `group_by=month` is the live default. |
| Visible partial months | Show only complete calendar months contained in the selected range; exclude months touched only partially by the range. | Approved Product rule; API/UI implementation pending. |
| Alert baseline | For each visible month, use the three immediately preceding complete calendar months; emit no alert if any are missing or the average is zero. History may begin before `start_date`. Equality with the threshold triggers an alert (`>=`). | Approved Product rule; observed live behavior does not generally satisfy it (see discrepancy above). |
| Empty income summary | Interpret a successful `[]` response from summary with `operation_type=income` as zero for the requested filters. An HTTP error still means total unavailable, not zero. | Approved Product decision, but equivalence is not yet supported by a live contract/test; contractual verification remains unresolved. |

### P1 decision — facets by business line — 2026-12-08

✅ Product approves the target contract to extend `MetricsFacets` with `categories_by_business_type`, required in a form equivalent to:

```ts
{
  categories_by_business_type: {
    B2B: Category[];
    B2C: Category[];
  };
}
```

The `B2B` and `B2C` properties must be present even when their arrays are empty; each list represents that business line's category catalog. This is an approved target contract, **not** the current live schema: the live evidence above confirms that only global `categories` currently exists, with no business-specific split. The API must update OpenAPI, and its response must be verified before frontend types are updated as a confirmed contract.

This catalog is required API metadata; it does not add ranking table rows. No use of this metadata by a UI control is specified.

#### Design alternative without changing the backend

The live endpoints `GET /api/metrics/b2b` and `GET /api/metrics/b2c` could be queried without filters, and the client could deduplicate `category` from each list to assemble two catalogs. This is an alternative to evaluate, not an already approved equivalent solution: it requires frontend changes, may transfer many movements, and represents only categories present in returned movements. It does not literally make the options come from the facets endpoint. Before preferring it, Product must confirm acceptance of that semantics; if no code is changed, the discrepancy remains and a real separate catalog cannot be shown.

## Phase 0 — Initial dashboard inventory

### Current frontend state observed

✅ `App.tsx` makes a single request to `GET /api/metrics`, without date parameters. It does not currently request facets or summary.

✅ The four KPIs (`Total Income`, `Total Outcome`, `Profit`, `Profit Margin`) are calculated from the same response with `computeKPIs`.

✅ The two current charts (`Income vs. Outcome` and `Profit Margin %`) are built from that same response with `computeMonthlyData`.

✅ The heading period is also derived from the returned movements (`computePeriodLabel`). Therefore, when filtering, the recommendation is for the heading to represent the period covered by the filtered results, while the “Available range” reference comes from global facets.

✅ `App.tsx` currently has a global error state for fetching movements; there are not yet independent query states per section.

### Proposed scope of the home date filter

Apply the same `start_date` / `end_date` to the one current `/api/metrics` call. Since all KPIs and charts are derived from that response, they share the same filter without duplicate requests. The `/api/metrics/alerts` request must receive those same bounds.

The filter should affect the heading period, four KPIs, income/outcome chart, margin chart, and the alert table to be added. The facets request is a global reference and should not be filtered.

### Items considered before closing Phase 0

- ✅ Decided in P0: the heading period reflects the period actually present in the received results, not necessarily the literal range entered.
- ✅ Decided in P0: B2B/B2C date filtering is independent of the home dashboard, and each page retains its latest range for the session.
- ✅ Decided in P0: apply the threshold on Enter or blur, without querying on every keystroke.
- ❓ The backend must confirm/correct its behavior before the label “Average of the three previous periods” is used for alerts.
- ❓ The backend must extend facets with separate B2B and B2C categories before the comparison can be said to use that catalog.
- ❓ Confirm what signal distinguishes a zero income total from an empty summary whose meaning is not guaranteed. **Product has approved the desired zero interpretation, but contractual verification remains unresolved.**

The original brief remains unchanged. This inventory records observed code state and implementation proposals; items marked ❓ require further confirmation or verification.

## Historical plan (S0–S5) — completed; not the current P0–P6 plan

The S0–S5 sequence below is the completed historical documentation/specification plan. It is retained for the record and is distinct from the current approved implementation-planning phases P0–P6. Completion of S0–S5 did not implement product behavior or resolve the empty-summary contractual question.

### Scope constraints recorded for the historical plan

- This work modifies documentation only within `frontend/specs/`.
- Do not create or modify React components, `fetch` calls/HTTP clients, or backend behavior.
- Do not change `pm-brief.md`; it is the immutable original request.
- Contracts describe only names and shapes supported by `/docs` and the live `/openapi.json` schema. Do not infer field names or present future requirements as current contracts.
- Response interfaces must match the current OpenAPI schema and must not use `any`. If the updated endpoint is unavailable, record the field as pending and do not invent a contractual type.

### Historical phases and acceptance criteria

| Phase | Historical documentation work | Completion criteria |
|---|---|---|
| S0 — Freeze scope | Record these constraints and preserve the brief unchanged. | It is explicit that no frontend/backend implementation is being done and only specs are edited. |
| S1 — API evidence | When the API is available, inspect `/docs` and compare each endpoint, parameter, and response with `/openapi.json`; record evidence/status in this file. | Endpoint/field names are traceable to API documentation, not inferred. Desired extensions unsupported by the API remain marked ❌/❓ and are not presented as live. |
| S2 — Types | Review `api-types.ts` and `param-types.ts` against OpenAPI; adjust only the type documents. | All response interfaces match OpenAPI, with no `any`. `DateRangeFilter` declares `start_date?` and `end_date?` as `string`, with JSDoc `YYYY-MM-DD`. `AlertsParams` and `TopCategoriesParams` extend or include `DateRangeFilter`. |
| S3 — Component behavior | Review `components.md` as a specification, without creating code components. | Each component is named by function, props and types are documented, and conditions/rendering are described. The empty alert table, single-date behavior, and empty top-5 in both B2B and B2C panels are explicit. |
| S4 — Consolidate README | Align `README.md` with the brief, verification, and types; keep it as the documentation guide for the three features. | Each feature includes endpoints, types, parameters, and at least two edge cases. Unresolved contradictions are identified, not hidden. |
| S5 — Validate specs | Review diff/consistency and run `npx tsc --noEmit` in `frontend/`. | TypeScript compiles; no React components, fetch calls, or backend changes were added. If validation requires a live endpoint and it does not respond, record the blocker rather than replacing evidence with assumptions. |

### Historical execution order

First complete API traceability (S1), since it determines the types (S2); then complete the documented interface behavior (S3), consolidate the README (S4), and validate everything at the end (S5). PM/API unknowns remain questions or discrepancies and do not block documentation of what has been verified.

### Historical plan status — 2026-12-08 (completed)

- ✅ S0: documentation-only scope and immutable brief recorded.
- ✅ S1: `/docs`, live OpenAPI, and response samples reviewed; current findings added above.
- ✅ S2: TypeScript contracts compared with OpenAPI; `MetricsComparison` added; no `any` used.
- ✅ S3: behavior, props, and empty/error cases remain specified in `components.md`; no UI implemented.
- ✅ S4: README retains endpoints, types, parameters, and edge cases for the three features, and identifies live discrepancies.
- ✅ S5: `npx tsc --noEmit` and `git diff --check -- frontend/specs` completed without errors.

Product implementation remained out of scope under the agreed restriction: React, HTTP clients, and backend were not modified. The alert discrepancy and business-specific facets catalog remain Product/API requirements, not applied changes. The empty-summary behavior remains an approved future interpretation whose contractual verification is unresolved.
