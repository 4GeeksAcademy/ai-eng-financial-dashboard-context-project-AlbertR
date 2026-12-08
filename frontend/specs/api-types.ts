/**
 * ✅ Response contracts verified against the live OpenAPI schema on 2026-12-08;
 * evidence and observed examples are recorded in verification.md.
 */

export type OperationType = "income" | "outcome";
export type BusinessType = "B2B" | "B2C";
export type Category =
	| "suppliers"
	| "sales"
	| "operational"
	| "administrative"
	| "others";
export type GroupBy = "day" | "week" | "month";

/** ✅ GET /api/metrics array item (OpenAPI schema FinancialMovement). */
export interface FinancialMovement {
	/** Movement date as a calendar date in YYYY-MM-DD format. */
	create_date: string;
	/** Recorded amount as a number; the schema declares no bounds. */
	amount: number;
	/** Direction of the movement: income or outcome. */
	operation_type: OperationType;
	/** Movement category, one of the string literals in {@link Category}. */
	category: Category;
	/** Business line that owns the movement: B2B or B2C. */
	business_type: BusinessType;
}

export type MetricsResponse = FinancialMovement[];

/** GET /api/metrics/facets response. */
export interface FacetsResponse {
	/**
	 * Available operation types: income or outcome.
	 * @see GET /api/metrics/facets
	 */
	operation_types: OperationType[];
	/**
	 * Available business lines: B2B or B2C.
	 * @see GET /api/metrics/facets
	 */
	business_types: BusinessType[];
	/**
	 * Global categories, not grouped by business line. Each value belongs to {@link Category}.
	 * @see GET /api/metrics/facets
	 */
	categories: Category[];
	/**
	 * Earliest date in the dataset, a calendar date in YYYY-MM-DD format.
	 * @see GET /api/metrics/facets
	 */
	min_date: string;
	/**
	 * Latest date in the dataset, a calendar date in YYYY-MM-DD format.
	 * @see GET /api/metrics/facets
	 */
	max_date: string;
}

/** GET /api/metrics/categories/top array item. */
export interface CategoryEntry {
	/**
	 * Ranked category; one of the literals in {@link Category}.
	 * @see GET /api/metrics/categories/top
	 */
	category: Category;
	/**
	 * Operation represented by the amount: income or outcome.
	 * @see GET /api/metrics/categories/top
	 */
	operation_type: OperationType;
	/**
	 * Total amount for this category, not the entire group. Number with no declared bounds.
	 * @see GET /api/metrics/categories/top
	 */
	total_amount: number;
}

export type TopCategoriesResponse = CategoryEntry[];

/** GET /api/metrics/summary array item (OpenAPI schema MetricsSummaryItem). */
export interface SummaryEntry {
	/**
	 * Period label for the requested group_by; no fixed pattern is declared.
	 * @see GET /api/metrics/summary
	 */
	period: string;
	/**
	 * Income total for the period. Number with no declared bounds.
	 * @see GET /api/metrics/summary
	 */
	income: number;
	/**
	 * Outcome total for the period. Number with no declared bounds.
	 * @see GET /api/metrics/summary
	 */
	outcome: number;
	/**
	 * Net result for the period as returned by the API. Number with no declared bounds.
	 * @see GET /api/metrics/summary
	 */
	net: number;
}

export type SummaryResponse = SummaryEntry[];

/** GET /api/metrics/comparison response (OpenAPI schema MetricsComparison). */
export interface MetricsComparison {
	/** Net value for the requested period. */
	current_period: number;
	/** Net value for the immediately preceding period of equal duration. */
	previous_period: number;
	/** Absolute difference between current_period and previous_period. */
	delta_abs: number;
	/** Percentage difference; null when the API cannot calculate it. */
	delta_pct: number | null;
}

/** GET /api/metrics/alerts array item. increase_ratio is a ratio, not percent. */
export interface AlertEntry {
	/**
	 * Period label; no fixed pattern is declared. Monthly example: 2026-03.
	 * @see GET /api/metrics/alerts
	 */
	period: string;
	/**
	 * Recorded spending for the period. Number with no declared bounds.
	 * @see GET /api/metrics/alerts
	 */
	outcome_total: number;
	/**
	 * Reference average returned by the API, not a guaranteed three-period mean.
	 * Number with no declared bounds.
	 * @see GET /api/metrics/alerts
	 */
	baseline_average: number;
	/**
	 * Increase relative to the reference average, expressed as a ratio (0.335 = 33.5%).
	 * Number with no declared bounds.
	 * @see GET /api/metrics/alerts
	 */
	increase_ratio: number;
}

export type AlertsResponse = AlertEntry[];

/** Observed HTTP 422 bodies: reversed date range (text) or invalid input (list). */
export interface HttpValidationError {
	/** Validation details: a message for a reversed range, or a list of input errors.
	 * @see GET /api/metrics
	 */
	detail: string | ValidationError[];
}

export interface ValidationError {
	/** Location of the invalid input, expressed as path segments.
	 * @see GET /api/metrics
	 */
	loc: Array<string | number>;
	/** Human-readable validation message; no fixed wording assumed.
	 * @see GET /api/metrics
	 */
	msg: string;
	/** Validation error code, such as date_from_datetime_parsing.
	 * @see GET /api/metrics
	 */
	type: string;
	/** Submitted invalid value, if supplied; its shape is not fixed here.
	 * @see GET /api/metrics
	 */
	input?: unknown;
	/** Additional error-specific key/value pairs, if supplied.
	 * @see GET /api/metrics
	 */
	ctx?: Record<string, unknown>;
}
