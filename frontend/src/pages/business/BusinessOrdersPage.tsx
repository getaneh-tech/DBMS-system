import { useState } from 'react';
import { LuPackageCheck, LuPlus, LuTruck } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import {
  useCreateBusinessDeliveryOptionMutation,
  useGetBusinessDeliveryOptionsQuery,
  useGetBusinessOrdersQuery,
  useTransitionBusinessOrderMutation,
  useUpdateBusinessShipmentMutation,
} from '@/api/transactionsApi';
import type { FulfillmentType, SellerOrder, SellerOrderStatus, ShipmentStatus } from '@/types/transactions';

const NEXT_ACTIONS: Partial<Record<SellerOrderStatus, { label: string; next: SellerOrderStatus }[]>> = {
  pending_payment: [
    { label: 'Confirm Order', next: 'confirmed' },
    { label: 'Reject Order', next: 'rejected' },
  ],
  confirmed: [
    { label: 'Start Processing', next: 'processing' },
    { label: 'Cancel', next: 'cancelled' },
  ],
  processing: [
    { label: 'Ready for Dispatch', next: 'ready_for_dispatch' },
    { label: 'Mark Shipped', next: 'shipped' },
  ],
  ready_for_dispatch: [
    { label: 'Mark Shipped', next: 'shipped' },
    { label: 'Mark Delivered', next: 'delivered' },
  ],
  shipped: [{ label: 'Mark Delivered', next: 'delivered' }],
};

export function BusinessOrdersPage() {
  const [statusFilter, setStatusFilter] = useState<string>('');
  const { data, isLoading, isError } = useGetBusinessOrdersQuery(statusFilter || undefined);
  const { data: optionsResp } = useGetBusinessDeliveryOptionsQuery();
  const [transitionOrder, { isLoading: transitioning }] = useTransitionBusinessOrderMutation();
  const [updateShipment, { isLoading: updatingShipment }] = useUpdateBusinessShipmentMutation();
  const [createOption, { isLoading: creatingOption }] = useCreateBusinessDeliveryOptionMutation();

  const [selectedOrder, setSelectedOrder] = useState<SellerOrder | null>(null);
  const [trackingNumber, setTrackingNumber] = useState('');
  const [driverName, setDriverName] = useState('');
  const [shipmentStatus, setShipmentStatus] = useState<ShipmentStatus>('assigned');
  const [optName, setOptName] = useState('');
  const [optType, setOptType] = useState<FulfillmentType>('seller_delivery');
  const [optFee, setOptFee] = useState('50.00');
  const [feedback, setFeedback] = useState<string | null>(null);

  const orders = data?.data ?? [];
  const deliveryOptions = optionsResp?.data ?? [];

  const handleTransition = async (sellerOrderId: string, nextStatus: SellerOrderStatus) => {
    setFeedback(null);
    try {
      await transitionOrder({ sellerOrderId, status: nextStatus }).unwrap();
      setFeedback(`Order status updated to ${nextStatus.replace(/_/g, ' ')}.`);
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to transition order status.');
    }
  };

  const handleAssignShipment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedOrder) return;
    setFeedback(null);
    try {
      await updateShipment({
        sellerOrderId: selectedOrder.id,
        status: shipmentStatus,
        tracking_number: trackingNumber,
        driver_name: driverName,
        notes: 'Updated from Business Workspace',
      }).unwrap();
      setFeedback(`Shipment updated for ${selectedOrder.order_number}.`);
      setSelectedOrder(null);
      setTrackingNumber('');
      setDriverName('');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Failed to update shipment.');
    }
  };

  const handleCreateOption = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!optName.trim()) return;
    setFeedback(null);
    try {
      await createOption({
        name: optName.trim(),
        fulfillment_type: optType,
        fee: optFee,
        estimated_days_min: 1,
        estimated_days_max: 3,
      }).unwrap();
      setOptName('');
      setFeedback('Delivery option created.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Failed to create delivery option.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Sales &amp; Orders</h1>
          <p className="text-sm text-slate-500">
            Manage incoming customer sub-orders, fulfillment transitions, and delivery options.
          </p>
        </div>
        <select
          aria-label="Filter by order status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700"
        >
          <option value="">All Statuses</option>
          <option value="pending_payment">Pending Payment</option>
          <option value="confirmed">Confirmed</option>
          <option value="processing">Processing</option>
          <option value="ready_for_dispatch">Ready for Dispatch</option>
          <option value="shipped">Shipped</option>
          <option value="delivered">Delivered</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {isLoading && <div className="text-sm text-slate-500">Loading business orders...</div>}
      {isError && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Failed to load orders for this business tenant.
        </div>
      )}

      {!isLoading && !isError && orders.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center">
          <LuPackageCheck className="mx-auto h-9 w-9 text-slate-300" />
          <p className="mt-2 text-sm font-medium text-slate-700">No orders found</p>
          <p className="text-xs text-slate-500">
            Incoming marketplace orders for your business will appear here.
          </p>
        </div>
      )}

      <div className="space-y-4">
        {orders.map((order) => {
          const actions = NEXT_ACTIONS[order.status] ?? [];
          return (
            <div key={order.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-slate-900">
                      {order.order_number}
                    </span>
                    <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold capitalize text-blue-700">
                      {order.status.replace(/_/g, ' ')}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                      Payment: {order.parent_payment_status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Customer: {order.shipping_snapshot.recipient_name} ({order.shipping_snapshot.city}) •{' '}
                    {new Date(order.created_at).toLocaleString()}
                  </p>
                </div>
                <div className="text-right">
                  <div className="text-sm font-bold text-slate-900">ETB {order.total_amount}</div>
                  <div className="text-xs text-slate-500">Delivery ETB {order.delivery_fee}</div>
                </div>
              </div>

              <ul className="divide-y divide-slate-100 py-2 text-sm">
                {order.items.map((item) => (
                  <li key={item.id} className="flex justify-between py-1.5">
                    <span>
                      {item.product_name} × {item.quantity}
                    </span>
                    <span className="font-medium">ETB {item.line_subtotal}</span>
                  </li>
                ))}
              </ul>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-3 pt-2">
                <div className="text-xs text-slate-500">
                  Shipment:{' '}
                  <span className="font-semibold capitalize">
                    {order.shipment?.status.replace(/_/g, ' ') ?? 'pending'}
                  </span>
                  {order.shipment?.tracking_number && ` • #${order.shipment.tracking_number}`}
                </div>

                <div className="flex flex-wrap gap-2">
                  <Can permission="orders.manage" scope="tenant">
                    {actions.map((act) => (
                      <button
                        key={act.next}
                        type="button"
                        disabled={transitioning}
                        onClick={() => handleTransition(order.id, act.next)}
                        className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                          act.next === 'rejected' || act.next === 'cancelled'
                            ? 'border border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100'
                            : 'bg-blue-600 text-white hover:bg-blue-700'
                        }`}
                      >
                        {act.label}
                      </button>
                    ))}
                  </Can>

                  <Can permission="deliveries.manage" scope="tenant">
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedOrder(order);
                        setTrackingNumber(order.shipment?.tracking_number ?? '');
                        setDriverName(order.shipment?.driver_name ?? '');
                        setShipmentStatus(order.shipment?.status ?? 'assigned');
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      <LuTruck className="h-3.5 w-3.5" /> Update Delivery
                    </button>
                  </Can>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Shipment Assignment Modal */}
      {selectedOrder && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-4">
          <form
            onSubmit={handleAssignShipment}
            className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <h2 className="text-base font-bold text-slate-900">
              Update Shipment — {selectedOrder.order_number}
            </h2>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Shipment Status</label>
              <select
                value={shipmentStatus}
                onChange={(e) => setShipmentStatus(e.target.value as ShipmentStatus)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="assigned">Assigned</option>
                <option value="picked_up">Picked Up</option>
                <option value="in_transit">In Transit</option>
                <option value="out_for_delivery">Out for Delivery</option>
                <option value="delivered">Delivered</option>
                <option value="failed">Failed</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Tracking Number</label>
              <input
                type="text"
                value={trackingNumber}
                onChange={(e) => setTrackingNumber(e.target.value)}
                placeholder="TRK-1001"
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Driver / Courier Name</label>
              <input
                type="text"
                value={driverName}
                onChange={(e) => setDriverName(e.target.value)}
                placeholder="Abebe Bikila"
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setSelectedOrder(null)}
                className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={updatingShipment}
                className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                {updatingShipment ? 'Saving...' : 'Save Shipment'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Delivery Options Configuration */}
      <Can permission="deliveries.manage" scope="tenant">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Delivery Options</h2>
          <p className="text-xs text-slate-500">
            Configure pickup or seller-managed delivery rates offered at checkout.
          </p>

          <form onSubmit={handleCreateOption} className="mt-4 grid gap-3 sm:grid-cols-4">
            <input
              type="text"
              required
              value={optName}
              onChange={(e) => setOptName(e.target.value)}
              placeholder="Option name (e.g. Same-Day Addis)"
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
            />
            <select
              value={optType}
              onChange={(e) => setOptType(e.target.value as FulfillmentType)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            >
              <option value="seller_delivery">Seller Delivery</option>
              <option value="pickup">Customer Pickup</option>
            </select>
            <div className="flex gap-2">
              <input
                type="number"
                step="0.01"
                min="0"
                value={optFee}
                onChange={(e) => setOptFee(e.target.value)}
                className="w-24 rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                disabled={creatingOption}
                className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                <LuPlus className="h-3.5 w-3.5" /> Add
              </button>
            </div>
          </form>

          {deliveryOptions.length > 0 && (
            <ul className="mt-4 divide-y divide-slate-100 text-sm">
              {deliveryOptions.map((opt) => (
                <li key={opt.id} className="flex items-center justify-between py-2">
                  <div>
                    <span className="font-medium text-slate-800">{opt.name}</span>
                    <span className="ml-2 text-xs text-slate-500">
                      ({opt.fulfillment_type.replace(/_/g, ' ')})
                    </span>
                  </div>
                  <span className="font-semibold text-slate-900">ETB {opt.fee}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </Can>
    </div>
  );
}
