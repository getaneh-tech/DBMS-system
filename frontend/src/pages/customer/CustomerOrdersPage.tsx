import { Link } from 'react-router-dom';
import { LuPackage, LuChevronRight } from 'react-icons/lu';
import { useGetMyOrdersQuery } from '@/api/transactionsApi';

const STATUS_BADGE: Record<string, string> = {
  pending_payment: 'bg-amber-50 text-amber-700 border-amber-200',
  paid: 'bg-blue-50 text-blue-700 border-blue-200',
  processing: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  cancelled: 'bg-rose-50 text-rose-700 border-rose-200',
};

export function CustomerOrdersPage() {
  const { data, isLoading, isError } = useGetMyOrdersQuery();
  const orders = data?.data ?? [];

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Orders</h1>
          <p className="text-sm text-slate-500">
            Track your marketplace purchases, vendor shipments, and payment status.
          </p>
        </div>
        <Link
          to="/shop"
          className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Continue Shopping
        </Link>
      </div>

      {isLoading && <div className="py-10 text-sm text-slate-500">Loading your orders...</div>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load orders. Please refresh and try again.
        </div>
      )}

      {!isLoading && !isError && orders.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center">
          <LuPackage className="mx-auto h-10 w-10 text-slate-300" />
          <h2 className="mt-3 text-base font-semibold text-slate-900">No orders yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Once you place an order, it will appear here with live vendor tracking.
          </p>
          <Link
            to="/shop"
            className="mt-4 inline-flex rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Explore Products
          </Link>
        </div>
      )}

      <div className="space-y-4">
        {orders.map((order) => (
          <Link
            key={order.id}
            to={`/orders/${order.id}`}
            className="block rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-300"
          >
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2.5">
                  <span className="font-mono text-sm font-bold text-slate-900">
                    {order.order_number}
                  </span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${
                      STATUS_BADGE[order.status] ?? 'bg-slate-100 text-slate-700 border-slate-200'
                    }`}
                  >
                    {order.status.replace('_', ' ')}
                  </span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                    Payment: {order.payment_status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  Placed {new Date(order.created_at).toLocaleString()} •{' '}
                  {order.seller_orders.length} vendor order(s)
                </p>
              </div>
              <div className="flex items-center gap-3">
                <div className="text-right">
                  <div className="text-sm font-bold text-slate-900">
                    {order.currency} {order.total_amount}
                  </div>
                  <div className="text-xs text-slate-500">
                    Delivery: {order.currency} {order.delivery_fee_total}
                  </div>
                </div>
                <LuChevronRight className="h-5 w-5 text-slate-400" />
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
