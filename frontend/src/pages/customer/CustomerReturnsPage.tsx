import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { LuRotateCcw } from 'react-icons/lu';
import { useCreateReturnRequestMutation, useGetMyReturnsQuery } from '@/api/engagementApi';
import { useGetMyOrdersQuery } from '@/api/transactionsApi';
import type { ReturnReason } from '@/types/engagement';

export function CustomerReturnsPage() {
  const { data: returnsResp, isLoading } = useGetMyReturnsQuery();
  const { data: ordersResp } = useGetMyOrdersQuery();
  const [createReturn, { isLoading: submitting }] = useCreateReturnRequestMutation();

  const returns = returnsResp?.data ?? [];
  const deliveredItems = useMemo(() => {
    const orders = ordersResp?.data ?? [];
    const items: Array<{ id: string; label: string; maxQty: number }> = [];
    for (const ord of orders) {
      for (const sub of ord.seller_orders) {
        if (sub.status === 'delivered') {
          for (const item of sub.items) {
            items.push({
              id: item.id,
              label: `${sub.order_number} — ${item.product_name} (qty: ${item.quantity})`,
              maxQty: item.quantity,
            });
          }
        }
      }
    }
    return items;
  }, [ordersResp]);

  const [orderItemId, setOrderItemId] = useState('');
  const [quantity, setQuantity] = useState('1');
  const [reason, setReason] = useState<ReturnReason>('damaged');
  const [description, setDescription] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orderItemId) return;
    setFeedback(null);
    try {
      await createReturn({
        order_item_id: orderItemId,
        quantity: Number(quantity) || 1,
        reason,
        description: description.trim(),
      }).unwrap();
      setDescription('');
      setFeedback('Return request submitted.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to submit return request.');
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Returns &amp; Refunds</h1>
          <p className="text-sm text-slate-500">
            Request returns for delivered items and track refund status.
          </p>
        </div>
        <Link to="/orders" className="text-sm font-medium text-blue-600 hover:underline">
          Back to My Orders
        </Link>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
          <LuRotateCcw className="h-4 w-4 text-blue-600" />
          Request a Return
        </h2>
        {deliveredItems.length === 0 ? (
          <p className="text-xs text-slate-500">
            Only items from delivered orders are eligible for return requests.
          </p>
        ) : (
          <form onSubmit={handleSubmit} className="grid gap-3 sm:grid-cols-4">
            <select
              required
              value={orderItemId}
              onChange={(e) => setOrderItemId(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
            >
              <option value="">Select Delivered Item</option>
              {deliveredItems.map((it) => (
                <option key={it.id} value={it.id}>
                  {it.label}
                </option>
              ))}
            </select>
            <select
              value={reason}
              onChange={(e) => setReason(e.target.value as ReturnReason)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            >
              <option value="damaged">Damaged on Arrival</option>
              <option value="wrong_item">Wrong Item</option>
              <option value="defective">Defective</option>
              <option value="not_as_described">Not as Described</option>
              <option value="changed_mind">Changed Mind</option>
            </select>
            <input
              type="number"
              min={1}
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Details (optional)"
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-3"
            />
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {submitting ? 'Submitting...' : 'Submit Return'}
            </button>
          </form>
        )}
      </section>

      <section className="space-y-3">
        <h2 className="text-base font-bold text-slate-900">My Return Requests</h2>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading return requests...</p>
        ) : returns.length === 0 ? (
          <p className="text-sm text-slate-500">No return requests submitted yet.</p>
        ) : (
          returns.map((ret) => (
            <div key={ret.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-xs font-bold text-slate-900">
                    {ret.reference_number}
                  </span>
                  <span className="ml-2 text-sm font-semibold text-slate-900">
                    {ret.product_name} × {ret.quantity}
                  </span>
                </div>
                <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-blue-700">
                  {ret.status.replace(/_/g, ' ')}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Order {ret.seller_order_number} • {ret.business_name} • Reason:{' '}
                {ret.reason.replace(/_/g, ' ')}
              </p>
              {ret.refund && (
                <div className="mt-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-700">
                  Refund {ret.refund.reference_number}: {ret.refund.currency} {ret.refund.amount}{' '}
                  (<span className="font-semibold capitalize">{ret.refund.status}</span>)
                </div>
              )}
            </div>
          ))
        )}
      </section>
    </div>
  );
}
