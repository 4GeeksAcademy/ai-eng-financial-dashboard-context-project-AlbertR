// ✅ Parameter names, requiredness, defaults and constraints were verified
// against live OpenAPI on 2026-12-08; evidence is recorded in verification.md.
import type { BusinessType, Category, GroupBy, OperationType } from "./api-types";

export interface DateRangeFilter {
	/**
	 * Optional start of the requested range: a calendar date in YYYY-MM-DD format.
	 * @see GET /api/metrics
	 */
	start_date?: string;
	/**
	 * Optional end of the requested range: a calendar date in YYYY-MM-DD format.
	 * @see GET /api/metrics
	 */
	end_date?: string;
}

/** Query parameters for GET /api/metrics. */
export interface MetricsParams extends DateRangeFilter {
	/** Restrict movements to one of the literals in {@link Category}.
	 * @see GET /api/metrics
	 */
	category?: Category;
	/** Restrict movements to income or outcome.
	 * @see GET /api/metrics
	 */
	operation_type?: OperationType;
}

/** Query parameters for GET /api/metrics/summary. */
export interface MetricsSummaryParams extends DateRangeFilter {
	/** Summary period size: day, week or month (default: month). */
	group_by?: GroupBy;
	/** Restrict the summary to one category string from {@link Category}. */
	category?: Category;
	/** Include only movements of the specified type: income or outcome. */
	operation_type?: OperationType;
	/** Restrict the summary to one business line: B2B or B2C. */
	business_type?: BusinessType;
}

/** Query parameters for GET /api/metrics/categories/top. */
export interface TopCategoriesParams extends DateRangeFilter {
	/** Operation to rank: income or outcome (default: outcome).
	 * @see GET /api/metrics/categories/top
	 */
	operation_type?: OperationType;
	/** Maximum rows returned; integer from 1 through 20 inclusive (default: 5).
	 * @see GET /api/metrics/categories/top
	 */
	limit?: number;
	/** Restrict the ranking to B2B or B2C.
	 * @see GET /api/metrics/categories/top
	 */
	business_type?: BusinessType;
}

/** Query parameters for GET /api/metrics/alerts. */
export interface AlertsParams extends DateRangeFilter {
	/** Spike ratio, minimum 0 with no declared maximum (default: 0.3). UI range: 0.01–1.0.
	 * @see GET /api/metrics/alerts
	 */
	threshold?: number;
	/** Period grouping: day, week or month (default: month).
	 * @see GET /api/metrics/alerts
	 */
	group_by?: GroupBy;
	/** Restrict alerts to B2B or B2C.
	 * @see GET /api/metrics/alerts
	 */
	business_type?: BusinessType;
}

/** Query parameters for GET /api/metrics/comparison; dates are required. */
export interface MetricsComparisonParams {
	/** Required start of the comparison range, a calendar date in YYYY-MM-DD format. */
	start_date: string;
	/** Required end of the comparison range, a calendar date in YYYY-MM-DD format. */
	end_date: string;
	/** Restrict the comparison to one business line: B2B or B2C. */
	business_type?: BusinessType;
}

/** Query parameters for GET /api/metrics/b2b and GET /api/metrics/b2c. */
export interface BusinessLineMetricsParams extends DateRangeFilter {
	/** Restrict this business line's movements to one category string from {@link Category}. */
	category?: Category;
	/** Include only movements of the specified type: income or outcome. */
	operation_type?: OperationType;
}
