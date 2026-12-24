import { formatCurrency, formatPercent } from '@/lib/financial-utils'
import { type MonthlyDataPoint } from '@/lib/financial-types'

interface Props {
  caption: string
  data: MonthlyDataPoint[]
  showIncomeOutcome?: boolean
}

export function ChartDataTable({
  caption,
  data,
  showIncomeOutcome = true,
}: Props) {
  return (
    <table className="sr-only">
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">Month</th>
          {showIncomeOutcome ? (
            <>
              <th scope="col">Income</th>
              <th scope="col">Outcome</th>
            </>
          ) : null}
          <th scope="col">Profit margin</th>
        </tr>
      </thead>
      <tbody>
        {data.map((point) => (
          <tr key={point.month}>
            <th scope="row">{point.month}</th>
            {showIncomeOutcome ? (
              <>
                <td>{formatCurrency(point.income)}</td>
                <td>{formatCurrency(point.outcome)}</td>
              </>
            ) : null}
            <td>{formatPercent(point.profitPercent)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}