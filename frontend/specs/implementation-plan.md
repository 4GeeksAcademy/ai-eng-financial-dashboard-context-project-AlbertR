# Implementation Plan — Filters, Alerts, and Comparison

> **Status:** Documentation plan; does not authorize product changes.
> **Date:** 2026-12-08.
> **Brief:** `pm-brief.md` is the original source and remains immutable.
> **Evidence:** ✅ confirmed by live OpenAPI/responses as documented in `verification.md`; ❌ verified discrepancy; ❓ pending decision or behavior. Contract proposals in this document are not live contracts.

> **Summary for maintainers/reviewers:** The specs README contains an executive summary of API gaps, the preferred solution, backend-free alternatives, and their limitations. This document retains the detailed acceptance criteria for future work.

## Recommended order

Address decisions and API blockers first (**P0–P2**), because the interfaces depend on the backend's ability to meet the baseline and facet requirements. Then synchronize types (**P3**) and work on the frontend views (**P4–P5**). Finish with integrated validation (**P6**).

**Work completed in this stage:** Reviewed the specs and existing handlers, services, models, and tests. This documentation plan has been prepared; frontend/backend implementations and `pm-brief.md` have not been modified. The current scope is documentation only.

## Initial evidence and blockers

- ✅ `GET /api/metrics/facets` returns date limits and global categories.
- ❌ Current facets do not separate B2B/B2C categories; the comparison requires that separation.
- ✅ `GET /api/metrics/summary` filters by date, operation type, and business type, and returns per-period series. It is reserved here for B2B/B2C comparison income totals; dashboard KPIs and charts use `/api/metrics`.
- ❓ The meaning of a successful `[]` response as zero income is not documented or verified by a contractual test; do not assume this is a live contract until verified.
- ❌ The live alert service averages all prior periods present in the filtered summary and alerts only when the ratio is strictly greater than the threshold. It does not guarantee exactly the three preceding complete months independently of the selected range; the brief requires exactly three and equality to activate.
- ✅ The API supports `group_by=day|week|month` and defaults to `month`; the brief does not request a control for changing the grouping.
- ✅ The workspace already contains in-progress changes outside this document. Preserve them; do not reset/checkout or include them as part of this plan.

## P0 — Finalize behavior decisions

Recommendations for proceeding without changing the brief. Product-approved decisions are recorded below; approval does not make a behavior part of the live API contract unless it is separately verified.

| Topic | Initial recommendation | Status |
|---|---|---|
| Comparison page date range | Keep state independent from the dashboard and retain each page's most recent range for the duration of the app session. | **Confirmed by Product.** |
| Dashboard heading | Show the period of the results actually received; keep the global facet date range as a separate reference. | **Confirmed by Product.** |
| Threshold | Initial value `0.3`; validate `0.01`–`1.0`; apply on Enter or blur, not on every keystroke. Keep results labeled with the last valid applied value. | **Confirmed by Product.** |
| Alert grouping | For the first release, use monthly grouping (`group_by=month`) without adding a grouping control. | **Confirmed by Product.** |
| Partial month in the alert range | Evaluate only complete calendar months contained in the selected range; exclude from the table any month only partially covered. | **Confirmed by Product.** |
| Incomplete historical baseline | Do not issue an alert until the three immediately preceding complete calendar months are available; the baseline may precede `start_date`. | **Confirmed by Product.** |
| Empty summary | Treat a successful empty income summary response (`[]`) as zero income for those filters; treat an HTTP failure as total unavailable. | **Approved by Product; backend contractual test/confirmation is still required before presenting this as live behavior.** |
| Formatting | Format all monetary UI values as USD using `en-US` with zero decimal places; format percentages using `en-US` with two decimal places. Keep API ratios as ratios and convert only for display. | **Confirmed by Product.** |

### P0 acceptance

- Confirmed decisions are recorded in `verification.md` without editing the brief. ✅
- Alert time boundaries and partial-period behavior are fixed.
- The UI never confuses an error, an empty response, confirmed zero, and an unavailable total; treating `[]` as zero requires a backend test before it is considered a live contract.

## P1 — Specify API changes

### P1.a Business-specific facets

**Target contract approved by Product; not yet live:** Add `categories_by_business_type` to `MetricsFacets`. The object must have required `B2B` and `B2C` properties, both arrays of `Category`, including when either array is empty. Derive the catalogs from the entire dataset, independent of the visible date range or any ranking query. Target-contract example, not a live response:

```json
{
  "categories_by_business_type": {
    "B2B": ["sales", "suppliers"],
    "B2C": ["sales", "others"]
  }
}
```

When implemented, register the field, its two required properties, and their types in OpenAPI. Do not infer catalogs from the top-five response. The name and shape are approved as a P1 requirement, but are not part of the live contract until the API is updated and verified.

#### Implementation options (documentation only; not execution)

1. **Preferred solution — extend facets:** Return the target field above from `GET /api/metrics/facets`. This requires a backend change and is the only option that literally satisfies the requirement for the catalog to come from the facets endpoint.
2. **Backend-free alternative — derive the catalog from existing endpoints:** The client could query `GET /api/metrics/b2b` and `GET /api/metrics/b2c` without dates and extract categories from the returned movements; business-line endpoints already exist in the API. This avoids backend changes, but **does require frontend changes** to make the queries and deduplicate categories. It is not equivalent to an explicit facets catalog: the payload may be large and reveals only categories present in movements, not categories available without movements. Confirm with Product that this behavior satisfies the requirement before choosing it.
3. **No code changes:** There is no new functional solution that meets the requirement; the documented gap can only be retained, and the feature depending on business-specific catalogs must remain blocked. Reusing the global `categories` array does not identify which items belong to B2B or B2C.

Option 1 remains the recommendation if the facets endpoint must literally be the source. Option 2 may avoid a backend change if Product accepts its limitations; neither option will be implemented in this documentation-only stage.

### P1.b Alert baseline

Specify that, for monthly alerts, the backend:

1. Returns only complete calendar months contained in the requested range. Exclude a month if `start_date` falls after its first day or `end_date` falls before its last day. An omitted boundary does not constrain that side.
2. For each visible month, calculates that month's `outcome_total` and looks up the **exactly three immediately preceding complete calendar months**, even if they begin before `start_date`.
3. Issues no alert if the three required historical months are not available or if `baseline_average` is zero. Check availability against historical coverage; do not infer it solely from the absence of a summary row.
4. Calculates `baseline_average` as the arithmetic mean of the outcomes for those three months, and `increase_ratio = (outcome_total - baseline_average) / baseline_average`; an alert activates when `increase_ratio >= threshold`.
5. Retains the current response fields (`period`, `outcome_total`, `baseline_average`, `increase_ratio`). `increase_ratio` remains a ratio, not a percentage.

The current API accepts the optional filters `start_date`, `end_date`, `business_type`, `threshold`, and `group_by`. The first release fixes `group_by=month`; there is no proposal to remove the live day/week capability or change its schema. If the documented contract is expanded to explain these rules, the API must clarify that the range limits visible periods, not the history used for the baseline.

The current endpoint and query parameters may be retained. OpenAPI must describe the rule, including date-range handling and preceding history.

### P1.c Business income totals

Use the existing `GET /api/metrics/summary` for B2B/B2C comparison income totals, with `business_type`, `operation_type=income`, `group_by=month`, and the same dates as the ranking. P0 records Product's decision that a successful `[]` response represents zero income for those filters; the contract must document this and a test must establish the semantics. Sum the `income` field to obtain the total. An HTTP failure means “Total unavailable”; do not convert it to zero. This summary is not the source for dashboard KPIs or charts, which use `/api/metrics`.

### P1 acceptance

- Product has approved the shape of `categories_by_business_type`. ✅
- The `[]` response from summary with income filters has explicit semantics in OpenAPI and an endpoint test.
- OpenAPI describes monthly grouping, exclusion of partially covered months, the exact baseline, and threshold inclusivity; it does not present these future requirements as live behavior before implementation.
- The business total is independent of the top-five ranking and supported by evidence/test.
- No new field is reported as confirmed until it appears in live OpenAPI.

## P2 — Backend and tests

**Precondition:** P0 and P1 approved, and an explicit decision made between the documented options. The preferred option requires backend code; the derived-catalog alternative avoids backend changes but requires frontend work. This phase is described as possible future work and is **not executed** under the current documentation-only scope.

#### Future tasks — backend (if the preferred option is selected)

1. **Facets:** Extend `MetricsFacets` and `build_metrics_facets` to expose `categories_by_business_type` with required `B2B` and `B2C` properties, derived independently from all movements. Retain global `categories` and the current fields for compatibility.
2. **Alerts:** Separate the visible range from the reference history. For each visible complete month, retrieve exactly the three immediately preceding complete calendar months, without truncating at `start_date`; calculate the arithmetic mean; exclude partially covered months; omit alerts when fewer than three historical periods are available or the mean is zero; activate when `increase_ratio >= threshold`. Do not change response fields unless a justified contract need arises.
3. **Empty summary:** Explicitly establish in OpenAPI documentation and an endpoint test that a successful empty summary with `operation_type=income` represents zero for those filters. An HTTP failure must not be converted to `[]` or zero.
4. **OpenAPI:** Describe the structure and required fields of the new facets, and document the alert rules (monthly grouping, date-based visibility, partial periods, preceding history, and threshold equality) and empty-summary semantics. Compare the generated schema and `/docs` with these specifications.

#### Future test matrix

| Area | Minimum cases to establish | Criterion |
|---|---|---|
| Facets | Different categories by business; one empty list and both lists empty; retain the global catalog. | Both keys always exist; each list matches that business's categories and does not depend on top-N. |
| Baseline | Fewer than three preceding months; exactly three; more than three available; `start_date` after the baseline history; business filter. | Use exactly the three immediately preceding calendar months, including months before the visible range; fewer than three must not produce an alert. |
| Monthly boundaries | Range covering a complete month; `start_date` mid-month; `end_date` mid-month; a single day; omitted boundaries. | Evaluate only complete months contained in the range; partial months do not appear as visible periods. |
| Threshold calculation | Increase below, exactly equal to, and above threshold; zero baseline. | Equality activates an alert (`>=`); zero baseline produces no percentage/alert. |
| Summary | Income present; successful empty response with filters; endpoint error. | Successful `[]` is documented as zero; an error remains an error/unavailable. |

Test services with deterministic synthetic data; do not depend on the amounts in `generate_mock_movements(seed=42)`. Endpoint tests must cover the contract and filters; service tests must cover calculation rules and temporal boundaries.

### P2 acceptance

- The complete backend suite passes.
- OpenAPI reflects the contract and actual names; `/api/metrics/facets` includes both required keys.
- Live responses confirm separate facets and the baseline in the agreed cases.
- A successful empty summary has zero semantics established by a test; no error is converted to zero.

## P3 — Frontend contracts and documentation

- Update `api-types.ts` only against live OpenAPI; do not use `any`.
- Keep `DateRangeFilter` with `start_date?` and `end_date?` as `string`, with JSDoc `YYYY-MM-DD`.
- Keep `AlertsParams` and `TopCategoriesParams` extending/including `DateRangeFilter`.
- Update examples, statuses, and evidence in `verification.md`, `README.md`, and `components.md`.
- Preserve the distinction between API types and UI types.

### P3 acceptance

- Every field and parameter is traceable to live `/docs` and `/openapi.json`.
- `npx tsc --noEmit` passes.
- The previous discrepancy is considered closed only after the corrected API is verified.

## P4 — Dashboard filters and frontend alerts

- Add `DateRangeFilterBar` to the dashboard with global facets and a reference range.
- Apply identical dates to dashboard metrics requested through `/api/metrics` and to alerts; omit empty values. Do not use `/api/metrics/summary` for dashboard KPIs or charts.
- Validate dates/range before querying; for an invalid range, preserve the last valid result.
- Add a threshold and `AnomalyAlertsTable` with separate loading, successful-empty, and error states; apply the threshold only on Enter or blur.
- The table has four columns; the empty state occupies one row with `colSpan=4`.
- Show “Average of the three preceding complete months” only after P2 has been verified.
- Format all monetary UI values as USD using `en-US` with zero decimal places; format percentages using `en-US` with two decimal places.

### P4 acceptance

- Start date only, end date only, both dates, and no dates behave as approved.
- Facet failures do not block editing; an alert-section failure is not labeled “no anomalies.”
- An invalid threshold does not trigger a request; equality at the threshold is reflected according to the API response.

#### Future frontend test matrix

| Area | Minimum cases | Criterion |
|---|---|---|
| Date filter | No boundaries, start only, end only, full range, reversed range, invalid date, and valid range with no results. | Omit empty boundaries; do not query or lose the last valid result for invalid input; successful empty is not presented as an error. |
| Synchronization | Change range with dashboard metrics and alerts; facet failure; alert failure. | Dashboard metrics requests through `/api/metrics` and alerts receive identical boundaries; facet failure does not disable the filter; alert error is not presented as absence of anomalies. |
| Threshold | Initial value, `0.01` and `1.0` boundaries, empty/non-numeric/out-of-range input, Enter, and blur. | Only confirmed valid values trigger a query; typing does not query on every keystroke; retain and label the last applied threshold. |
| Table states | Loading, `[]` response, rows, error, and invalid row fields. | Headers persist; empty and error are distinct; the empty row spans four columns and partial data shows “Unavailable.” |
| Presentation | Example monetary values and ratios, including a threshold equality returned by the API. | Monetary values use USD/en-US with zero decimals; ratios display as percentages using en-US with two decimals; do not recalculate or alter the backend's alert selection. |

These tests are future work: adding or modifying them would change test files. Under the current documentation-only scope, only the cases are specified; no tests were edited or run.

## P5 — B2B/B2C frontend comparison

- Create comparison navigation/page and an independent date filter.
- Retain this page's own range during the session without sharing it with the main dashboard.
- Query rankings by business with `operation_type=income`, `limit=5`, and matching dates.
- Query summary by business with `operation_type=income` and matching dates for comparison totals only.
- Render only returned rows (0–5); show an empty state for a panel only after a successful response with no rows.
- Calculate percentages against that business's total income. Confirmed zero displays `$0` using USD/en-US formatting with zero decimals and “Not applicable”; failure/unavailable does not draw a bar. A successful summary `[]` is treated as zero per P0, subject to the P2 contract test.
- Facets provide catalog metadata only; they do not add rows beyond those returned by the ranking.

### P5 acceptance

- A failure or empty result in one panel does not erase valid data in the other.
- The bar and table use the same filters; the bar's total is never the top-five subtotal.
- Zero, empty, and error have distinct presentations.

#### Future frontend test matrix

| Area | Minimum cases | Criterion |
|---|---|---|
| Filter independence | Change the dashboard range and comparison range separately during the session. | Each page retains its own range, and updating one does not change the other. |
| Parameters | B2B/B2C separately, identical dates, `operation_type=income`, `limit=5` for ranking, and summary without a category. | Each panel queries the approved parameters; both totals use the same range as their rankings. |
| Partial results | Rankings with zero, one, four, and five rows; one business ranking fails while the other responds. | Only successful empty responses show an empty state; render exactly the rows received and keep the healthy panel visible. |
| Totals | Different positive totals, successful summary `[]` per P2 contract, HTTP failure, and independently loading totals. | The bar uses the full total, not the top-five subtotal; treat `[]` as zero only after fixing the contract; failure is unavailable, never zero. |
| Percentages and formatting | Positive total, confirmed zero, and unavailable total. | Calculate the percentage against the full total and show two decimal places; zero displays `$0` and “Not applicable”; unavailable does not draw a bar. |
| Catalog | Facets with different lists, an empty list, and failure; rankings that do not include catalog categories. | Catalog metadata does not add ranking rows; its failure/absence is not disguised as an empty ranking. |

These tests require future changes to frontend test files. This list does not imply that the interface or its tests are implemented; under the current scope, they are documented only.

## P6 — Integrated validation

**Future phase; not executed.** P6 begins only when the authorized implementations for applicable phases are ready. P2 must be verified before claiming that the API meets the facet, baseline, or empty-summary rules; P3 must reflect the live contract; P4/P5 must be implemented before validating the integrated interface. If a phase is not implemented, record that scope and do not report its acceptance as approved.

### Future validation sequence

1. **Confirm scope and workspace state:** identify which changes belong to this task, preserve unrelated changes, and do not automatically clean/reset files or artifacts. Keep `pm-brief.md` intact.
2. **Validate backend/API:** run the backend suite; compare OpenAPI and live endpoints with P1/P2, including B2B/B2C facets, complete months, a baseline of exactly three months, threshold equality, and successful empty-summary semantics. Record test results and live observations separately.
3. **Validate frontend unit tests:** run component and logic tests for independent filters, submitted parameters, loading, error, empty, partial, validation, confirmed threshold, monetary values, and percentages.
4. **Validate frontend/API integration:** check filter and state combinations with representative responses. Distinguish mocked tests from checks against the real API; a mocked test does not prove the live contract.
5. **Validate static checks and packaging:** run TypeScript, lint, and build using the scripts configured by the project. Record the exact command and result; do not assume a script name without verifying it before execution.
6. **Manual and accessibility review:** test visible and accessible labels, announcements for errors/states, tables, and empty states; confirm that errors are not represented as zero or as an empty list and that page filters do not leak across pages.
7. **Review the diff and document evidence:** inspect affected files, confirm the brief was not altered and pre-existing changes were not included, and update `verification.md` with the date, evidence source, result, and limitations.

### Integrated acceptance scenarios

| Flow | Integrated check | Acceptance |
|---|---|---|
| Dashboard with dates | Change each boundary, apply a full range, and test an invalid range; dashboard metrics requested through `/api/metrics` and alerts receive identical boundaries. | Empty boundaries are omitted; an invalid range does not replace valid results; heading and data correspond to the period received. |
| Alerts | Test complete and partial months, insufficient history, zero baseline, increases below/equal to/above threshold, and changing the threshold with Enter/blur. | Only permitted months appear; the baseline uses exactly the three immediately preceding complete months; equality activates; loading, empty, and error are distinguishable. |
| Comparison | Change the comparison range without changing the dashboard range; return B2B/B2C rankings and summaries independently. | Dates are shared within the comparison, but its state is independent of the dashboard; a failure does not erase the healthy panel. |
| Rankings and totals | Test 0–5 rows, a total greater than the top-five subtotal, contractual empty summary, and HTTP failure. | Only successful responses with no rows show empty state; bars and percentages use the full total; zero is asserted only with a confirmed response/contract; errors are unavailable. |
| Contract and presentation | Compare requests/responses with OpenAPI; review formatting and accessible navigation/reading of states. | Types and fields match the live contract; monetary values use USD/en-US with zero decimals; percentages use en-US with two decimals; future requirements are not presented as live facts. |

### P6 exit criteria

- Backend and frontend suites, TypeScript, lint, and build pass; known failures or exclusions are documented, and full completion is not reported if they block a criterion.
- Live API checks corroborate P1/P2 requirements; simulated and live results are labeled separately.
- Successful empty, zero, unavailable, and error states remain semantically distinct.
- Basic accessibility of controls, messages, and tables is reviewed; dashboard and comparison filters remain independent.
- `verification.md` records the date, command or endpoint, result, and scope for each check; the diff does not remove or rewrite pre-existing changes, and `pm-brief.md` remains unchanged.

This checklist is a future-work specification. Under the current documentation-only scope, no suites, build commands, or live checks are run, and no implementation or test files are modified.

## Scope limits and authorization

This plan does not change `pm-brief.md`. Documentation preparation may proceed without implementation authorization. The current scope is documentation only: do not edit backend, React, or HTTP clients. If the user explicitly changes this scope in the future, confirm which parts of P2, P4, or P5 are authorized before making code changes.
