import { useState } from 'react';
import { useGetPlatformOrdersQuery } from '@/api/transactionsApi';

export function AdminOrdersPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const { data, isLoading, isError } = useGetPlatformOrdersQuery(statusFilter || undefined);
  const orders = data?.data ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Marketplace Orders Oversight</h1>
          <p className="text-sm text-slate-500">
            Cross-vendor order visibility and multi-seller sub-order status tracking.
          </p>
        </div>
        <select
          aria-label="Filter platform orders"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
        >
          <option value="">All Order Statuses</option>
          <option value="pending_payment">Pending Payment</option>
          <option value="processing">Processing</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>

      {isLoading && <div className="text-sm text-slate-500">Loading marketplace orders...</div>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load platform orders.
        </div>
      )}

      {!isLoading && !isError && orders.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          No marketplace orders recorded yet.
        </div>
      )}

      {orders.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Order #</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Vendor Sub-orders</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Payment</th>
                <th className="px-4 py-3 text-right">Total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {orders.map((order) => (
                <tr key={order.id}>
                  <td className="px-4 py-3 font-mono text-xs font-bold text-slate-900">
                    {order.order_number}
                  </td>
                  <td className="px-4 py-3 text-slate-700">{order.customer_email}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">
                    {order.seller_orders.map((s) => `${s.business_name} (${s.status})`).join(', ')}
                  </td>
                  <td className="px-4 py-3 capitalize">{order.status.replace(/_/g, ' ')}</td>
                  <td className="px-4 py-3 capitalize">{order.payment_status}</td>
                  <td className="px-4 py-3 text-right font-semibold">
                    {order.currency} {order.total_amount}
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
