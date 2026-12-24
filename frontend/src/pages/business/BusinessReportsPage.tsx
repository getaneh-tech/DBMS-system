import { useState } from 'react';
import { useGetBusinessFinancialReportQuery } from '@/api/operationsApi';

export function BusinessReportsPage() {
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const { data, isLoading, isError } = useGetBusinessFinancialReportQuery(
    startDate || endDate
      ? { start_date: startDate || undefined, end_date: endDate || undefined }
      : undefined,
  );

  const report = data?.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Financial &amp; Operational Reports</h1>
          <p className="text-sm text-slate-500">
            Recognized sales revenue, operating expenses, inventory acquisitions, and top products.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            type="date"
            aria-label="Start date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          />
          <span className="text-xs text-slate-500">to</span>
          <input
            type="date"
            aria-label="End date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          />
        </div>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Generating financial report...</p>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load financial report.
        </div>
      )}

      {report && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Recognized Sales Revenue</div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                {report.currency} {report.summary.total_recognized_sales_revenue}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                POS Net: {report.summary.pos_net_sales_revenue} • Paid Online:{' '}
                {report.summary.online_paid_revenue}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Operating Expenses</div>
              <div className="mt-1 text-xl font-bold text-rose-700">
                {report.currency} {report.summary.operating_expenses_total}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {report.expenses_by_category.length} category breakdown(s)
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">
                Operating Surplus (Before COGS)
              </div>
              <div className="mt-1 text-xl font-bold text-emerald-700">
                {report.currency} {report.summary.operating_surplus_before_cogs}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                COGS / Gross Profit: Unavailable ({report.summary.cogs_status})
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">
                Inventory Purchases (Asset)
              </div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                Received: {report.currency} {report.summary.inventory_purchases_received_value}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                Ordered: {report.summary.inventory_purchases_ordered_total} • Paid:{' '}
                {report.summary.supplier_payments_total}
              </div>
              <div className="mt-0.5 text-xs text-slate-500">
                Unpaid PO Commitments: {report.currency}{' '}
                {report.summary.unpaid_purchase_order_commitments}
              </div>
            </div>
          </div>

          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            <strong>Accounting Note:</strong> {report.summary.cogs_note} Pending-payment online
            orders ({report.summary.online_pending_orders_count}): {report.currency}{' '}
            {report.summary.online_pending_payment_revenue}.
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-base font-bold text-slate-900">Top-Selling Products</h2>
              {report.top_selling_products.length === 0 ? (
                <p className="text-xs text-slate-500">No product sales in selected period.</p>
              ) : (
                <ul className="divide-y divide-slate-100 text-sm">
                  {report.top_selling_products.map((p) => (
                    <li key={p.product_id} className="flex justify-between py-2">
                      <span>
                        {p.product_name}{' '}
                        <span className="text-xs text-slate-500">({p.quantity_sold} sold)</span>
                      </span>
                      <span className="font-semibold">
                        {report.currency} {p.revenue}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-base font-bold text-slate-900">Expenses by Category</h2>
              {report.expenses_by_category.length === 0 ? (
                <p className="text-xs text-slate-500">No expenses in selected period.</p>
              ) : (
                <ul className="divide-y divide-slate-100 text-sm">
                  {report.expenses_by_category.map((c) => (
                    <li key={c.category} className="flex justify-between py-2">
                      <span>{c.category}</span>
                      <span className="font-semibold">
                        {report.currency} {c.total}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <p className="text-xs text-slate-500">{report.disclaimer}</p>
        </>
      )}
    </div>
  );
}
