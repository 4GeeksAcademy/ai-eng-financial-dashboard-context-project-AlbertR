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

The types in the TypeScript files above are not duplicated in this README. Response fields trace to live OpenAPI schemas and sample responses; query parameters trace to live OpenAPI path definitions. Product requirements that the running API does not satisfy are marked as discrepancies in verification rather than assumed facts.

## Data contract and edge cases

✅ Date filters use `YYYY-MM-DD`. Both are optional on metrics, summary, alerts and top categories; both are required on `/api/metrics/comparison`. On `/api/metrics`, a same-day query includes that day's movements. A reversed range or invalid calendar date returns HTTP 422; the two observed error bodies differ.
✅ Facets reports global categories and the dataset's observed minimum/maximum dates; it does not provide categories per business line.
✅ Top-category results contain `total_amount` but no group percentage. Showing only returned rows for each business line is approved. Using summary income for the chart and percentage denominator is a proposal, not an approved decision; see [`verification.md`](./verification.md).
✅ The server's `threshold` minimum is `0`, default `0.3`, and it has no maximum in OpenAPI. The approved UI range is narrower: `0.01–1.0` inclusive.
❌ The June 2026 alert does not match the PM's three-period average. Its baseline matches the six earlier months in that query; this is an observation, not a guaranteed formula. The product decision is pending.
✅ Empty arrays are successful API responses, not errors. ❓ The required alert empty-state UI has not been implemented or verified.
✅ `delta_pct` in the comparison response is nullable. ❓ Handling of `null` in the future UI has not been implemented or verified.

For endpoint-specific evidence and the observed (mock-data) snapshot, see [`verification.md`](./verification.md). Mock payload values and date bounds can change; the OpenAPI schema and route behavior are the contract evidence.
