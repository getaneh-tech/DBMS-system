import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { LuArrowLeft, LuCircleX, LuTruck } from 'react-icons/lu';
import {
  useCancelMyVendorOrderMutation,
  useGetMyOrderDetailQuery,
  useGetMyPaymentsQuery,
} from '@/api/transactionsApi';

export function CustomerOrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading, isError } = useGetMyOrderDetailQuery(id ?? '', { skip: !id });
  const { data: paymentsResp } = useGetMyPaymentsQuery();
  const [cancelVendorOrder, { isLoading: cancelling }] = useCancelMyVendorOrderMutation();
  const [feedback, setFeedback] = useState<string | null>(null);

  const order = data?.data;
  const orderPayments = (paymentsResp?.data ?? []).filter((p) => p.order === order?.id);

  const handleCancel = async (sellerOrderId: string) => {
    setFeedback(null);
    try {
      await cancelVendorOrder({
        sellerOrderId,
        reason: 'Cancelled by customer from order detail page',
      }).unwrap();
      setFeedback('Vendor order cancelled and reserved stock released.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to cancel this vendor order.');
    }
  };

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 text-sm text-slate-500">
        Loading order details...
      </div>
    );
  }

  if (isError || !order) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10">
        <p className="text-sm text-red-600">Order not found.</p>
        <Link to="/orders" className="mt-3 inline-block text-sm font-medium text-blue-600">
          Back to My Orders
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="flex items-center justify-between">
        <div>
          <Link
            to="/orders"
            className="mb-2 inline-flex items-center gap-1.5 text-xs font-medium text-blue-600 hover:underline"
          >
            <LuArrowLeft className="h-3.5 w-3.5" /> Back to My Orders
          </Link>
          <h1 className="font-mono text-2xl font-bold text-slate-900">{order.order_number}</h1>
          <p className="text-sm text-slate-500">
            Status: <span className="font-semibold capitalize">{order.status.replace('_', ' ')}</span>{' '}
            • Payment: <span className="font-semibold capitalize">{order.payment_status}</span>
          </p>
        </div>
        <div className="text-right">
          <div className="text-xl font-bold text-slate-900">
            {order.currency} {order.total_amount}
          </div>
          <div className="text-xs text-slate-500">
            Subtotal {order.subtotal_amount} + Delivery {order.delivery_fee_total}
          </div>
        </div>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {/* Shipping & Payment Info */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Delivery Destination
          </h2>
          <p className="mt-2 text-sm font-semibold text-slate-900">
            {order.shipping_snapshot.recipient_name} ({order.shipping_snapshot.phone_number})
          </p>
          <p className="text-sm text-slate-600">
            {order.shipping_snapshot.address_line}, {order.shipping_snapshot.city}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Payment Transactions
          </h2>
          {orderPayments.length === 0 ? (
            <p className="mt-2 text-sm text-slate-500">No payment records initiated yet.</p>
          ) : (
            <ul className="mt-2 space-y-2 text-sm">
              {orderPayments.map((pay) => (
                <li key={pay.id} className="rounded-lg bg-slate-50 p-2.5">
                  <div className="flex justify-between font-medium text-slate-900">
                    <span className="capitalize">{pay.provider.replace(/_/g, ' ')}</span>
                    <span className="uppercase">{pay.status}</span>
                  </div>
                  {pay.provider_reference && (
                    <div className="text-xs text-slate-500">Ref: {pay.provider_reference}</div>
                  )}
                  {pay.instructions && (
                    <div className="mt-1 text-xs text-slate-600">{pay.instructions}</div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Vendor Sub-orders */}
      <div className="space-y-4">
        <h2 className="text-base font-semibold text-slate-900">Vendor Shipments</h2>
        {order.seller_orders.map((sub) => {
          const canCancel = sub.status === 'pending_payment' || sub.status === 'confirmed';
          return (
            <div key={sub.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-slate-900">
                      {sub.order_number}
                    </span>
                    <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-blue-700">
                      {sub.status.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <p className="text-xs text-slate-500">Sold by {sub.business_name}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm font-bold text-slate-900">
                    {order.currency} {sub.total_amount}
                  </span>
                  {canCancel && (
                    <button
                      type="button"
                      disabled={cancelling}
                      onClick={() => handleCancel(sub.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
                    >
                      <LuCircleX className="h-3.5 w-3.5" /> Cancel
                    </button>
                  )}
                </div>
              </div>

              <ul className="divide-y divide-slate-100 py-2 text-sm">
                {sub.items.map((item) => (
                  <li key={item.id} className="flex justify-between py-2">
                    <div>
                      <span className="font-medium text-slate-800">{item.product_name}</span>
                      <span className="ml-2 text-xs text-slate-500">
                        {item.quantity} × {order.currency} {item.unit_price}
                      </span>
                    </div>
                    <span className="font-medium text-slate-900">
                      {order.currency} {item.line_subtotal}
                    </span>
                  </li>
                ))}
              </ul>

              {sub.shipment && (
                <div className="mt-3 rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
                  <div className="flex items-center gap-1.5 font-semibold text-slate-800">
                    <LuTruck className="h-4 w-4 text-blue-600" />
                    Shipment: {sub.shipment.status.replace(/_/g, ' ')}
                    {sub.shipment.tracking_number && ` • Tracking #${sub.shipment.tracking_number}`}
                  </div>
                  {sub.shipment.events.length > 0 && (
                    <ul className="mt-2 space-y-1 border-l-2 border-blue-200 pl-3">
                      {sub.shipment.events.map((ev) => (
                        <li key={ev.id}>
                          <span className="font-semibold capitalize">
                            {ev.status.replace(/_/g, ' ')}
                          </span>{' '}
                          — {ev.notes} ({new Date(ev.created_at).toLocaleString()})
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
