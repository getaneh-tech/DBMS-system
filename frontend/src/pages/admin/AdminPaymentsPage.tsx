import { useState } from 'react';
import { Can } from '@/components/guards/Can';
import {
  useConfirmPlatformPaymentMutation,
  useGetPlatformPaymentsQuery,
} from '@/api/transactionsApi';

export function AdminPaymentsPage() {
  const { data, isLoading, isError } = useGetPlatformPaymentsQuery();
  const [confirmPayment, { isLoading: confirming }] = useConfirmPlatformPaymentMutation();
  const [feedback, setFeedback] = useState<string | null>(null);

  const payments = data?.data ?? [];

  const handleConfirm = async (paymentId: string) => {
    setFeedback(null);
    try {
      await confirmPayment(paymentId).unwrap();
      setFeedback('Payment confirmed and associated vendor orders updated.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to confirm payment.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Payment Transactions</h1>
        <p className="text-sm text-slate-500">
          Audit payment intents, provider references, and verify manual settlements.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {isLoading && <div className="text-sm text-slate-500">Loading payment transactions...</div>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load payment records.
        </div>
      )}

      {!isLoading && !isError && payments.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          No payment transactions recorded yet.
        </div>
      )}

      {payments.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Order #</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Provider</th>
                <th className="px-4 py-3">Reference</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {payments.map((pay) => (
                <tr key={pay.id}>
                  <td className="px-4 py-3 font-mono text-xs font-bold text-slate-900">
                    {pay.order_number}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{pay.customer_email}</td>
                  <td className="px-4 py-3 capitalize">{pay.provider.replace(/_/g, ' ')}</td>
                  <td className="px-4 py-3 font-mono text-xs text-slate-500">
                    {pay.provider_reference || '—'}
                  </td>
                  <td className="px-4 py-3 font-semibold">
                    {pay.currency} {pay.amount}
                  </td>
                  <td className="px-4 py-3 capitalize">{pay.status}</td>
                  <td className="px-4 py-3 text-right">
                    {pay.status === 'pending' && (
                      <Can permission="payments.manage" scope="platform">
                        <button
                          type="button"
                          disabled={confirming}
                          onClick={() => handleConfirm(pay.id)}
                          className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                        >
                          Confirm Settlement
                        </button>
                      </Can>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
