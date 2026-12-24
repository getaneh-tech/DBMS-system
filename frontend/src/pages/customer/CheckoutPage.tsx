import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LuCircleCheck, LuMapPin, LuShieldCheck, LuTruck } from 'react-icons/lu';
import {
  useGetCartQuery,
  useListCustomerAddressesQuery,
} from '@/api/marketplaceApi';
import {
  useCheckoutOrderMutation,
  useGetPublicDeliveryOptionsQuery,
  useInitiatePaymentMutation,
} from '@/api/transactionsApi';
import type { PaymentProvider } from '@/types/transactions';

function VendorDeliverySelector({
  tenantId,
  businessName,
  selectedOptionId,
  onSelect,
}: {
  tenantId: string;
  businessName: string;
  selectedOptionId: string;
  onSelect: (optionId: string) => void;
}) {
  const { data } = useGetPublicDeliveryOptionsQuery(tenantId);
  const options = data?.data ?? [];

  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
      <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-600">
        <LuTruck className="h-4 w-4 text-blue-600" />
        Delivery for {businessName}
      </div>
      {options.length === 0 ? (
        <p className="text-xs text-slate-500">
          Standard Seller Delivery (ETB 0.00) will be used for this vendor.
        </p>
      ) : (
        <div className="grid gap-2 sm:grid-cols-2">
          {options.map((opt) => (
            <label
              key={opt.id}
              className={`flex cursor-pointer items-start gap-2 rounded-md border p-2.5 text-xs transition ${
                selectedOptionId === opt.id
                  ? 'border-blue-600 bg-blue-50/70 text-blue-950'
                  : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300'
              }`}
            >
              <input
                type="radio"
                name={`delivery-${tenantId}`}
                value={opt.id}
                checked={selectedOptionId === opt.id}
                onChange={() => onSelect(opt.id)}
                className="mt-0.5"
              />
              <div className="flex-1">
                <div className="font-semibold">{opt.name}</div>
                <div className="text-slate-500">
                  {opt.fulfillment_type.replace('_', ' ')} • {opt.estimated_days_min}–
                  {opt.estimated_days_max} days
                </div>
                <div className="mt-0.5 font-semibold text-blue-700">ETB {opt.fee}</div>
              </div>
            </label>
          ))}
        </div>
      )}
    </div>
  );
}

export function CheckoutPage() {
  const navigate = useNavigate();
  const { data: cartResp, isLoading: cartLoading } = useGetCartQuery();
  const { data: addrResp, isLoading: addrLoading } = useListCustomerAddressesQuery();
  const [checkoutOrder, { isLoading: checkingOut }] = useCheckoutOrderMutation();
  const [initiatePayment, { isLoading: initiatingPayment }] = useInitiatePaymentMutation();

  const cart = cartResp?.data;
  const addresses = useMemo(() => addrResp?.data?.results ?? [], [addrResp]);

  const defaultAddr = useMemo(
    () => addresses.find((a) => a.is_default)?.id ?? addresses[0]?.id ?? '',
    [addresses],
  );
  const [selectedAddressId, setSelectedAddressId] = useState<string>('');
  const [deliverySelections, setDeliverySelections] = useState<Record<string, string>>({});
  const [provider, setProvider] = useState<PaymentProvider>('cash_on_delivery');
  const [notes, setNotes] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [idempotencyKey] = useState(() =>
    typeof crypto !== 'undefined' && crypto.randomUUID
      ? crypto.randomUUID()
      : `chk-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
  );

  const effectiveAddressId = selectedAddressId || defaultAddr;

  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    if (!effectiveAddressId) {
      setErrorMsg('Please select or create a delivery address before checking out.');
      return;
    }

    try {
      const orderRes = await checkoutOrder({
        address_id: effectiveAddressId,
        idempotency_key: idempotencyKey,
        delivery_selections: deliverySelections,
        notes,
      }).unwrap();

      const createdOrder = orderRes.data;
      await initiatePayment({
        order_id: createdOrder.id,
        provider,
        idempotency_key: `pay-${idempotencyKey}`,
      }).unwrap();

      navigate(`/orders/${createdOrder.id}`);
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string; errors?: Record<string, unknown> } };
      setErrorMsg(
        apiErr?.data?.message || 'Unable to complete checkout. Please verify your cart and stock.',
      );
    }
  };

  if (cartLoading || addrLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 text-sm text-slate-500">
        Loading checkout summary...
      </div>
    );
  }

  if (!cart || cart.total_items === 0) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center">
        <h1 className="text-xl font-bold text-slate-900">Your cart is empty</h1>
        <p className="mt-2 text-sm text-slate-500">
          Add products from the marketplace before proceeding to checkout.
        </p>
        <Link
          to="/shop"
          className="mt-5 inline-flex rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
        >
          Browse Marketplace
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Checkout</h1>
          <p className="text-sm text-slate-500">
            Review your delivery address, vendor fulfillment, and payment method.
          </p>
        </div>
        <Link to="/cart" className="text-sm font-medium text-blue-600 hover:underline">
          Back to Cart
        </Link>
      </div>

      {errorMsg && (
        <div
          role="alert"
          className="mb-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {errorMsg}
        </div>
      )}

      <form onSubmit={handlePlaceOrder} className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Delivery Address */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
                <LuMapPin className="h-4 w-4 text-blue-600" />
                Delivery Address
              </h2>
              <Link to="/account" className="text-xs font-medium text-blue-600 hover:underline">
                Manage Addresses
              </Link>
            </div>

            {addresses.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-300 p-4 text-sm text-slate-600">
                No saved delivery addresses found.{' '}
                <Link to="/account" className="font-semibold text-blue-600 hover:underline">
                  Add an address in your Account
                </Link>{' '}
                to place an order.
              </div>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                {addresses.map((addr) => (
                  <label
                    key={addr.id}
                    className={`flex cursor-pointer items-start gap-2.5 rounded-lg border p-3 text-sm transition ${
                      effectiveAddressId === addr.id
                        ? 'border-blue-600 bg-blue-50/50'
                        : 'border-slate-200 hover:border-slate-300'
                    }`}
                  >
                    <input
                      type="radio"
                      name="address_id"
                      value={addr.id}
                      checked={effectiveAddressId === addr.id}
                      onChange={() => setSelectedAddressId(addr.id)}
                      className="mt-1"
                    />
                    <div>
                      <div className="font-semibold text-slate-900">
                        {addr.label} • {addr.recipient_name}
                      </div>
                      <div className="text-xs text-slate-600">
                        {addr.address_line}, {addr.city}
                      </div>
                      <div className="text-xs text-slate-500">{addr.phone_number}</div>
                    </div>
                  </label>
                ))}
              </div>
            )}
          </section>

          {/* Vendor Groups & Delivery Options */}
          <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900">
              Vendor Orders ({cart.vendor_groups.length})
            </h2>
            {cart.vendor_groups.map((group) => (
              <div key={group.tenant_id} className="space-y-3 rounded-lg border border-slate-100 p-4">
                <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                  <span className="font-semibold text-slate-900">{group.business_name}</span>
                  <span className="text-sm font-semibold text-slate-700">
                    Subtotal: ETB {group.subtotal}
                  </span>
                </div>
                <ul className="divide-y divide-slate-100 text-sm">
                  {group.items.map((item) => (
                    <li key={item.id} className="flex items-center justify-between py-2">
                      <div>
                        <span className="font-medium text-slate-800">{item.product_name}</span>
                        <span className="ml-2 text-xs text-slate-500">× {item.quantity}</span>
                      </div>
                      <span className="font-medium text-slate-900">ETB {item.line_subtotal}</span>
                    </li>
                  ))}
                </ul>
                <VendorDeliverySelector
                  tenantId={group.tenant_id}
                  businessName={group.business_name}
                  selectedOptionId={deliverySelections[group.tenant_id] ?? ''}
                  onSelect={(optId) =>
                    setDeliverySelections((prev) => ({ ...prev, [group.tenant_id]: optId }))
                  }
                />
              </div>
            ))}
          </section>

          {/* Payment Method */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-3 flex items-center gap-2 text-base font-semibold text-slate-900">
              <LuShieldCheck className="h-4 w-4 text-blue-600" />
              Payment Method
            </h2>
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                {
                  id: 'cash_on_delivery' as const,
                  title: 'Cash on Delivery',
                  desc: 'Pay in ETB upon delivery.',
                },
                {
                  id: 'bank_transfer' as const,
                  title: 'Bank Transfer',
                  desc: 'Transfer with order reference.',
                },
                {
                  id: 'provider_sandbox' as const,
                  title: 'Gateway Adapter',
                  desc: 'Verified webhook settlement.',
                },
              ].map((m) => (
                <label
                  key={m.id}
                  className={`flex cursor-pointer items-start gap-2 rounded-lg border p-3 text-sm ${
                    provider === m.id
                      ? 'border-blue-600 bg-blue-50/50'
                      : 'border-slate-200 hover:border-slate-300'
                  }`}
                >
                  <input
                    type="radio"
                    name="payment_provider"
                    checked={provider === m.id}
                    onChange={() => setProvider(m.id)}
                    className="mt-1"
                  />
                  <div>
                    <div className="font-semibold text-slate-900">{m.title}</div>
                    <div className="text-xs text-slate-500">{m.desc}</div>
                  </div>
                </label>
              ))}
            </div>

            <div className="mt-4">
              <label className="mb-1 block text-xs font-medium text-slate-600">
                Order Notes (Optional)
              </label>
              <textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Delivery instructions or landmark..."
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none"
              />
            </div>
          </section>
        </div>

        {/* Summary Card */}
        <aside className="h-fit rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Order Summary</h2>
          <div className="space-y-2 text-sm text-slate-600">
            <div className="flex justify-between">
              <span>Items ({cart.total_items})</span>
              <span>ETB {cart.subtotal}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery Fee</span>
              <span className="text-xs text-slate-500">Calculated by server</span>
            </div>
          </div>
          <div className="my-4 border-t border-slate-100 pt-3">
            <div className="flex justify-between text-base font-bold text-slate-900">
              <span>Items Subtotal</span>
              <span>ETB {cart.subtotal}</span>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Final totals including selected delivery fees are calculated authoritatively on the server.
            </p>
          </div>
          <button
            type="submit"
            disabled={checkingOut || initiatingPayment || !effectiveAddressId}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <LuCircleCheck className="h-4 w-4" />
            {checkingOut || initiatingPayment ? 'Placing Order...' : 'Place Order'}
          </button>
        </aside>
      </form>
    </div>
  );
}
