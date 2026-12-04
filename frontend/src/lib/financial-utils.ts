import {
  type FinancialMovement,
  type KPIMetrics,
  type MonthlyDataPoint,
} from "./financial-types";

function toYearMonthKey(value: Date): string {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, "0")}`;
}

function formatMonthYearLabel(yearMonthKey: string): string {
  const [yearText, monthText] = yearMonthKey.split("-");
  const year = Number(yearText);
  const month = Number(monthText) - 1;
  return new Date(year, month, 1).toLocaleDateString("en-US", {
    month: "short",
    year: "numeric",
  });
}

export function computeKPIs(movements: FinancialMovement[]): KPIMetrics {
  const totalIncome = movements
    .filter((m) => m.operation_type === "income")
    .reduce((sum, m) => sum + m.amount, 0);

  const totalOutcome = movements
    .filter((m) => m.operation_type === "outcome")
    .reduce((sum, m) => sum + m.amount, 0);

  const profit = totalIncome - totalOutcome;
  const profitPercent = totalIncome > 0 ? (profit / totalIncome) * 100 : 0;

  return { totalIncome, totalOutcome, profit, profitPercent };
}

export function computeMonthlyData(
  movements: FinancialMovement[],
): MonthlyDataPoint[] {
  const monthlyMap: Record<string, { income: number; outcome: number }> = {};

  for (const m of movements) {
    const yearMonthKey = toYearMonthKey(new Date(m.create_date));
    if (!monthlyMap[yearMonthKey]) {
      monthlyMap[yearMonthKey] = { income: 0, outcome: 0 };
    }

    if (m.operation_type === "income") {
      monthlyMap[yearMonthKey].income += m.amount;
    } else {
      monthlyMap[yearMonthKey].outcome += m.amount;
    }
  }

  return Object.keys(monthlyMap)
    .sort()
    .map((yearMonthKey) => {
      const { income, outcome } = monthlyMap[yearMonthKey];
      const profit = income - outcome;
      const profitPercent = income > 0 ? (profit / income) * 100 : 0;
      return {
        month: formatMonthYearLabel(yearMonthKey),
        income,
        outcome,
        profitPercent,
      };
    });
}

export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatPercent(value: number): string {
  return `${value.toFixed(1)}%`;
}

/**
 * Compute a human-readable period label from an array of movements.
 * Examples: "Dec 2025 - Nov 2026" or "2025 — Full Year" if all months are present.
 */
export function computePeriodLabel(movements: FinancialMovement[]): string {
  if (movements.length === 0) return "No data";

  const dates = movements.map((m) => new Date(m.create_date));
  const minDate = new Date(Math.min(...dates.map((d) => d.getTime())));
  const maxDate = new Date(Math.max(...dates.map((d) => d.getTime())));

  const startYear = minDate.getFullYear();
  const endYear = maxDate.getFullYear();

  const startMonth = minDate.getMonth();
  const endMonth = maxDate.getMonth();

  // If same year and covers January to December → "YYYY — Full Year"
  const coversAllMonths =
    startYear === endYear &&
    startMonth === 0 &&
    endMonth === 11 &&
    movements.length >= 360;

  if (coversAllMonths) {
    return `${startYear} — Full Year`;
  }

  // Otherwise "Mon YYYY - Mon YYYY"
  const fmtOptions: Intl.DateTimeFormatOptions = {
    month: "short",
    year: "numeric",
  };
  const startLabel = minDate.toLocaleDateString("en-US", fmtOptions);
  const endLabel = maxDate.toLocaleDateString("en-US", fmtOptions);

  if (startLabel === endLabel) return startLabel;

  return `${startLabel} - ${endLabel}`;
}
