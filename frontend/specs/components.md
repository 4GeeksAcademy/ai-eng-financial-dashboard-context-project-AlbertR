# Component Specification

Sources: [PM brief](./pm-brief.md), [verification and decisions](./verification.md), [response types](./api-types.ts), [parameter types](./param-types.ts), and [UI types](./ui-types.ts) (`RequestStatus`). ❓ The UI text and behavior below are specifications, not verified implementation. Every control must have a visible label; validation and status messages must also be accessible to screen readers.

## Feature 1 — Home dashboard date filter

### 1. Purpose

Filter all home dashboard data by the selected period while keeping the available date bounds visible as a reference.

### 2. Components

`DateRangeFilterBar`, above the KPIs and charts, with two controls labeled “From” and “To” and the reference range beside them.

### 3. Component props

**DateRangeFilterBar**

| Name | Type | Required | Description |
|---|---|---|---|
| value | `DateRangeFilter` | Yes | Applied filter; an omitted bound leaves that side open. |
| onChange | `(range: DateRangeFilter) => void` | Yes | Notifies consumers of a valid range. On the home dashboard, the same dates update the existing metrics request and the alerts request. |
| facets | `FacetsResponse` | No | Shows “Available range: {min_date} to {max_date}” in `YYYY-MM-DD` format without automatically filling the controls. |
| facetsStatus | `RequestStatus` | Yes | Status of the reference-range request, independent of the movements request. |

### 4. States

| State | User-facing behavior |
|---|---|
| Loading | Show “Loading available range…” beside the controls while facets are being requested. After dates are applied, each pending section shows “Updating data…”. |
| Empty | With both fields blank, show all available history rather than an empty screen. If a successful request returns no movements, keep the controls and show “No movements in this range.” |
| Error | If facets fail, show “Could not load the available range”; dates remain editable. If a filtered request fails, show “Could not load data” in the affected section rather than a zero-results message. |
| Partial or invalid input | With only “From” set, send `start_date` and show data from that day onward. With only “To” set, send `end_date` and show data through that day. An impossible date shows “Enter a valid date”; a reversed range shows “To cannot be earlier than From.” Do not issue a request or replace the last valid result. If a facets bound is missing, show “Available range is incomplete” rather than inventing it. |

### 5. Applied decisions

- On both the home dashboard and comparison page, the facets range is informational: send valid dates as entered, even if they fall outside the available history. For partial overlap, show matching data. If there is no overlap, each section displays the state appropriate to its response; this is not a validation error.
- ✅ Dates are optional for metrics, summary, alerts, and ranking. Send each supplied date as `YYYY-MM-DD`; do not send empty strings. A one-day range was verified to include that day’s movements in `/api/metrics`.
- ✅ Facets provide global `min_date` and `max_date` values, not bounds recalculated for the active filter. A reversed range or impossible date returned 422 from metrics; the UI validates before requesting data.
- ✅ The home KPI and chart source remains `GET /api/metrics`; send the selected dates to that request and to alerts. `GET /api/metrics/summary` is reserved for the B2B/B2C comparison totals, not a replacement source for the home dashboard.

## Feature 2 — Spending alerts table

### 1. Purpose

Show periods with spending increases below the charts, using the active threshold and date range.

### 2. Components

`AnomalyAlertsTable`, with a numeric “Threshold” control and a four-column table.

| Column | `AlertEntry` field and type | Display format |
|---|---|---|
| Period | `period: string` | Preserve the received label, e.g. `2026-03`; do not convert it to a daily date. |
| Recorded spending | `outcome_total: number` | USD, `en-US`, zero decimal places. |
| Average of the previous three periods | `baseline_average: number` | USD, `en-US`, zero decimal places. Use this label only after the API satisfies the approved rule. |
| Increase | `increase_ratio: number` | Percentage with two decimal places: ratio `0.4685` displays as `46.85%` using `en-US`. |

### 3. Component props

**AnomalyAlertsTable**

| Name | Type | Required | Description |
|---|---|---|---|
| params | `AlertsParams` | Yes | Applied request parameters: uses the home dashboard dates and an initial threshold of `0.3`. |
| onThresholdChange | `(threshold: number) => void` | Yes | Requests alerts only after a valid value is confirmed with Enter or on blur; do not request on every keystroke. This does not change the dates. |
| alerts | `AlertsResponse` | No | Rows from the applied request; only a successfully received list can indicate that there are no anomalies. |
| status | `RequestStatus` | Yes | Distinguishes a pending or failed request from an empty response. |

### 4. States

| State | User-facing behavior |
|---|---|
| Loading | Keep the control and headers visible; show “Loading alerts…” in the table body. |
| Empty | If the response is `[]`, show one row spanning all four columns: “No anomalies detected at threshold X,” where X is the applied ratio, e.g. `0.3`. |
| Error | Show “Could not load alerts for this period” below the headers; do not show the no-anomalies message. |
| Partial or invalid input | For a blank, nonnumeric, below-`0.01`, or above-`1.0` threshold, show “Enter a threshold between 0.01 and 1.00.” Do not send a request; retain results identified with the last valid applied threshold. If a row field is missing or invalid, show “Unavailable” in that cell while keeping the other data visible. |

### 5. Applied decisions

- ✅ The API declares a minimum of `0`, no maximum, and a default of `0.3`. The UI decision is to accept only `0.01`–`1.0`, inclusive; the submitted value is a ratio, not a percentage. Apply the change on Enter or blur.
- The approved rule requires the mean of the three immediately preceding complete periods, even if they precede “From.” The date range limits visible alerts, not their history. The API must use that mean to calculate the increase and return a row when the ratio is **greater than or equal to** the threshold. With insufficient history or a zero mean, no percentage alert is emitted.
- ❌ In June 2026, `baseline_average` did not match the mean of the three preceding months. Changing only the heading or recalculating cells does not correct row selection; the API must be adjusted.

## Feature 3 — B2B and B2C income comparison

### 1. Purpose

Compare leading categories and total income for B2B and B2C over the same date range.

### 2. Components

`DateRangeFilterBar` appears at the top of the page. Below it, two `IncomeRankingPanel` panels are displayed side by side: B2B on the left and B2C on the right. Each table has “Category,” “Income,” and “% of business total” columns. A single `IncomeComparisonChart` below both panels shows two bars on the same scale: all B2B income in the range and all B2C income in the same range, not the sums of the top-five rows. This page’s filter is independent of the home dashboard and retains its last value for the session. The faceted category catalog is required/available metadata; no catalog control or other catalog UI is specified, and catalog entries must not add rows to either ranking table.

### 3. Component props

**DateRangeFilterBar** (same contract as in Feature 1)

| Name | Type | Required | Description |
|---|---|---|---|
| value | `DateRangeFilter` | Yes | Shared comparison dates. |
| onChange | `(range: DateRangeFilter) => void` | Yes | Updates both rankings and both totals with the same valid range without changing the home dashboard range. |
| facets | `FacetsResponse` | No | Global date bounds for visual reference. |
| facetsStatus | `RequestStatus` | Yes | Status of that reference request. |

**IncomeRankingPanel** (one instance per business)

| Name | Type | Required | Description |
|---|---|---|---|
| params | `TopCategoriesParams & { business_type: BusinessType; operation_type: "income"; limit: 5 }` | Yes | Identifies the panel’s business, limits the ranking to five income categories, and retains the shared dates. |
| entries | `TopCategoriesResponse` | No | One row per returned category, with no padding to five; display `category` and `total_amount` as USD/`en-US` with zero decimal places. Row membership, order, and amounts come only from the ranking response. |
| status | `RequestStatus` | Yes | Status of this business’s ranking, independent of the other panel. |
| groupIncome | `number` | No | Same total as the business’s chart bar: sum of `income` from summary with the same `business_type`, `operation_type: "income"`, and dates, with no category filter. Omit if the total is unavailable. |

**IncomeComparisonChart**

| Name | Type | Required | Description |
|---|---|---|---|
| range | `DateRangeFilter` | Yes | Shared range represented by the bars. |
| totals | `Partial<Record<BusinessType, number>>` | Yes | Total amounts by business: B2B is the first series and B2C the second. Each value is calculated by summing `income` from `SummaryResponse`, requested with `MetricsSummaryParams` (`business_type` for that business, `operation_type: "income"`, and the shared dates); the API does not return this total directly. A missing key does not mean zero. |
| statusByBusiness | `Record<BusinessType, RequestStatus>` | Yes | Reports each business total as pending, available, or failed independently. |

### 4. States

| State | User-facing behavior |
|---|---|
| Loading | Each pending panel keeps its title and shows “Loading B2B categories…” or “Loading B2C categories…”. The chart shows “Calculating total…” for a pending business. |
| Empty | If the B2B top-five response is empty, that panel shows “No B2B income categories in this range”; if the B2C response is empty, its panel shows “No B2C income categories in this range.” If both are empty, show both messages. The chart uses its own totals and does not infer zero from an empty ranking. |
| Error | If a ranking fails, only that panel shows “Could not load the B2B ranking” or “Could not load the B2C ranking.” If a total fails, the chart shows “Total unavailable” for that business while preserving the other available value. |
| Partial or invalid data | With one to four categories, show only those rows. If a total is missing, invalid, or its request fails, show “Total unavailable,” no bar, and “Unavailable” for the percentage. By approved product decision, a successful summary response of `[]` for income is treated as zero; this meaning must be fixed by a backend test before it is considered verified API behavior. Format zero as `$0` using USD/`en-US` with zero decimal places and show “Not applicable” for the percentage. An invalid range retains the previous comparison and displays the filter warning. |

### 5. Applied decisions

- **Catalog (3B):** the required API contract must provide available categories separately for B2B and B2C through facets. ❌ The current contract exposes only one global list and must be extended. Do not infer the catalog from ranking rows. The catalog is required/available metadata, but no UI control or other UI use is specified. It must not add rows to either ranking table. An alternative that has not been approved is for the client to derive distinct categories from `/api/metrics/b2b` and `/api/metrics/b2c`; this requires frontend changes and only represents categories present in movements. See [`implementation-plan.md`](./implementation-plan.md#p1--specify-api-changes) for options and limitations.
- **Tables:** “Top 5” means up to five rows from each business ranking, using its returned order and amounts for the selected dates, `operation_type=income`, and `limit=5`. A successful response with one to four rows is not padded with catalog categories and does not show a short-list warning. Only a successful response with no rows triggers the empty message.
- ✅ The ranking does not return percentages, and a partial sum is not the business’s total income. The approved decision is to use the summary total for the chart bar and to calculate `100 × total_amount / business total` for each row when the denominator is nonzero. Percentages use `en-US` with two decimal places.
- **Display format:** all displayed monetary amounts, including ranking amounts, use USD/`en-US` with zero decimal places. All displayed percentages use `en-US` with two decimal places.
