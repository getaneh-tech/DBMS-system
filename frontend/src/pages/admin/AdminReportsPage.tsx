import { useState } from 'react';
import { LuDownload } from 'react-icons/lu';
import { APP_URLS } from '@/config/appUrls';
import { useGetPlatformAnalyticsQuery } from '@/api/platformApi';

export function AdminReportsPage() {
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const { data, isLoading, isError } = useGetPlatformAnalyticsQuery(
    startDate || endDate
      ? { start_date: startDate || undefined, end_date: endDate || undefined }
      : undefined,
  );
  const analytics = data?.data;

  const exportParams = new URLSearchParams();
  if (startDate) exportParams.set('start_date', startDate);
  if (endDate) exportParams.set('end_date', endDate);
  const exportUrl = exportParams.toString()
    ? `${APP_URLS.apiBaseUrl}/platform/analytics/export/?${exportParams.toString()}`
    : `${APP_URLS.apiBaseUrl}/platform/analytics/export/`;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Platform Reports &amp; Exports</h1>
          <p className="text-sm text-slate-500">
            Authoritative platform-wide metrics distinguishing paid GMV, pending payments, refunds, and commissions.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            aria-label="Start date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          />
          <input
            type="date"
            aria-label="End date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          />
          <a
            href={exportUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <LuDownload className="h-3.5 w-3.5" /> Export CSV
          </a>
        </div>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Loading platform analytics...</p>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load platform analytics.
        </div>
      )}

      {analytics && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Paid Marketplace GMV</div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {analytics.currency} {analytics.marketplace.paid_gmv}
            </div>
            <div className="mt-1 text-xs text-slate-500">
              {analytics.marketplace.paid_orders} paid / {analytics.marketplace.total_orders} total
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Commissions Earned</div>
            <div className="mt-1 text-xl font-bold text-blue-700">
              {analytics.currency} {analytics.marketplace.commission_earned_total ?? '0.00'}
            </div>
            <div className="mt-1 text-xs text-slate-500">
              Pending: {analytics.marketplace.pending_payments_total ?? '0.00'} • Refunded:{' '}
              {analytics.marketplace.refunded_amount_total ?? '0.00'}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Businesses &amp; Subscriptions</div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {analytics.businesses.approved} Approved
            </div>
            <div className="mt-1 text-xs text-slate-500">
              {analytics.businesses.pending_verification} pending •{' '}
              {analytics.subscriptions?.active_subscriptions ?? 0} active subs
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">Users &amp; Governance</div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {analytics.users.total} Users
            </div>
            <div className="mt-1 text-xs text-slate-500">
              {analytics.governance.open_disputes} open disputes •{' '}
              {analytics.governance.security_alerts_total} alerts
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
