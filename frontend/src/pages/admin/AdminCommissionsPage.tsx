import { useState } from 'react';
import { LuPercent, LuPlus } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import {
  useCreateCommissionRuleMutation,
  useGetCommissionRecordsQuery,
  useGetCommissionRulesQuery,
  useSettleCommissionRecordMutation,
} from '@/api/platformApi';

export function AdminCommissionsPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const { data: rulesResp } = useGetCommissionRulesQuery();
  const { data: recordsResp, isLoading } = useGetCommissionRecordsQuery(statusFilter || undefined);
  const [createRule, { isLoading: creating }] = useCreateCommissionRuleMutation();
  const [settleRecord, { isLoading: settling }] = useSettleCommissionRecordMutation();

  const rules = rulesResp?.data ?? [];
  const records = recordsResp?.data ?? [];

  const [ruleName, setRuleName] = useState('');
  const [ratePercent, setRatePercent] = useState('5.00');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleCreateRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ruleName.trim()) return;
    setFeedback(null);
    try {
      await createRule({
        name: ruleName.trim(),
        rate_percent: ratePercent,
        is_active: true,
      }).unwrap();
      setRuleName('');
      setFeedback('Commission rule created and activated.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to create commission rule.');
    }
  };

  const handleSettle = async (recordId: string) => {
    setFeedback(null);
    try {
      await settleRecord(recordId).unwrap();
      setFeedback('Commission record marked as settled.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to settle commission.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Commission Management</h1>
        <p className="text-sm text-slate-500">
          Configure platform commission rates and audit earned, reversed, or settled commissions.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <Can permission="platform.commissions.manage" scope="platform">
        <form
          onSubmit={handleCreateRule}
          className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
        >
          <div className="flex-1 min-w-[200px]">
            <label className="mb-1 block text-xs font-medium text-slate-600">
              Default Rule Name
            </label>
            <input
              type="text"
              required
              value={ruleName}
              onChange={(e) => setRuleName(e.target.value)}
              placeholder="Standard Platform Fee"
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div className="w-36">
            <label className="mb-1 block text-xs font-medium text-slate-600">Rate (%)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              max="100"
              required
              value={ratePercent}
              onChange={(e) => setRatePercent(e.target.value)}
              className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={creating}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <LuPlus className="h-3.5 w-3.5" />
            {creating ? 'Saving...' : 'Create Active Rule'}
          </button>
        </form>
      </Can>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
          <LuPercent className="h-4 w-4 text-blue-600" />
          Commission Rules ({rules.length})
        </h2>
        {rules.length === 0 ? (
          <p className="text-xs text-slate-500">No commission rules configured yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100 text-sm">
            {rules.map((r) => (
              <li key={r.id} className="flex items-center justify-between py-2">
                <div>
                  <span className="font-semibold text-slate-900">{r.name}</span>
                  <span className="ml-2 text-xs text-slate-500">
                    ({r.category_name ?? 'Platform Default'})
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono font-semibold text-slate-900">
                    {r.rate_percent}%
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                      r.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {r.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-bold text-slate-900">Commission Ledger</h2>
          <select
            aria-label="Filter commission records"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Statuses</option>
            <option value="earned">Earned</option>
            <option value="settled">Settled</option>
            <option value="reversed">Reversed</option>
          </select>
        </div>

        {isLoading ? (
          <p className="text-sm text-slate-500">Loading commission records...</p>
        ) : records.length === 0 ? (
          <p className="text-xs text-slate-500">No commission records generated yet.</p>
        ) : (
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Order #</th>
                <th className="px-3 py-2">Business</th>
                <th className="px-3 py-2">Rate</th>
                <th className="px-3 py-2">Gross</th>
                <th className="px-3 py-2">Commission</th>
                <th className="px-3 py-2">Seller Net</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {records.map((rec) => (
                <tr key={rec.id}>
                  <td className="px-3 py-2 font-mono text-xs font-bold">
                    {rec.seller_order_number}
                  </td>
                  <td className="px-3 py-2 text-xs text-slate-700">{rec.tenant_name}</td>
                  <td className="px-3 py-2 text-xs">{rec.applied_rate_percent}%</td>
                  <td className="px-3 py-2 text-xs">
                    {rec.currency} {rec.gross_amount}
                  </td>
                  <td className="px-3 py-2 font-semibold text-blue-700">
                    {rec.currency} {rec.commission_amount}
                  </td>
                  <td className="px-3 py-2 text-xs">
                    {rec.currency} {rec.seller_net_amount}
                  </td>
                  <td className="px-3 py-2 text-xs capitalize">{rec.status}</td>
                  <td className="px-3 py-2 text-right">
                    {rec.status === 'earned' && (
                      <Can permission="platform.commissions.manage" scope="platform">
                        <button
                          type="button"
                          disabled={settling}
                          onClick={() => handleSettle(rec.id)}
                          className="rounded-lg bg-blue-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-blue-700"
                        >
                          Settle
                        </button>
                      </Can>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
