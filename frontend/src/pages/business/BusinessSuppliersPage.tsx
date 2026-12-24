import { useState } from 'react';
import { LuPackagePlus, LuPlus, LuTruck } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import { useListTenantProductsQuery } from '@/api/marketplaceApi';
import {
  useCreatePurchaseOrderMutation,
  useCreateSupplierMutation,
  useGetPurchaseOrdersQuery,
  useGetSuppliersQuery,
  useReceivePurchaseOrderMutation,
  useRecordSupplierPaymentMutation,
} from '@/api/operationsApi';

export function BusinessSuppliersPage() {
  const { data: suppliersResp } = useGetSuppliersQuery();
  const { data: posResp } = useGetPurchaseOrdersQuery();
  const { data: productsResp } = useListTenantProductsQuery({});

  const [createSupplier, { isLoading: creatingSupplier }] = useCreateSupplierMutation();
  const [createPO, { isLoading: creatingPO }] = useCreatePurchaseOrderMutation();
  const [receivePO, { isLoading: receiving }] = useReceivePurchaseOrderMutation();
  const [recordPay, { isLoading: paying }] = useRecordSupplierPaymentMutation();

  const suppliers = suppliersResp?.data ?? [];
  const purchaseOrders = posResp?.data ?? [];
  const products = productsResp?.data?.results ?? [];

  const [supName, setSupName] = useState('');
  const [supContact, setSupContact] = useState('');
  const [supPhone, setSupPhone] = useState('');
  const supTerms = 'Net 30';

  const [poSupplierId, setPoSupplierId] = useState('');
  const [poProductId, setPoProductId] = useState('');
  const [poQty, setPoQty] = useState('10');
  const [poCost, setPoCost] = useState('100.00');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleAddSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!supName.trim()) return;
    setFeedback(null);
    try {
      await createSupplier({
        name: supName.trim(),
        contact_person: supContact.trim(),
        phone_number: supPhone.trim(),
        payment_terms: supTerms.trim(),
      }).unwrap();
      setSupName('');
      setSupContact('');
      setSupPhone('');
      setFeedback('Supplier added.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Failed to create supplier.');
    }
  };

  const handleCreatePO = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!poSupplierId || !poProductId) return;
    setFeedback(null);
    try {
      await createPO({
        supplier_id: poSupplierId,
        items: [
          {
            product_id: poProductId,
            quantity_ordered: Number(poQty) || 1,
            unit_cost: poCost,
          },
        ],
      }).unwrap();
      setFeedback('Purchase order created.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Failed to create purchase order.');
    }
  };

  const handleReceiveRemaining = async (poId: string, items: Array<{ id: string; quantity_ordered: number; quantity_received: number }>) => {
    const pending = items
      .map((i) => ({
        purchase_order_item_id: i.id,
        quantity_received: i.quantity_ordered - i.quantity_received,
      }))
      .filter((x) => x.quantity_received > 0);
    if (pending.length === 0) return;
    setFeedback(null);
    try {
      await receivePO({ poId, items: pending, notes: 'Received in full' }).unwrap();
      setFeedback('Goods received and inventory updated.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to receive goods.');
    }
  };

  const handlePayBalance = async (poId: string, total: string, paid: string) => {
    const remaining = (Number(total) - Number(paid)).toFixed(2);
    if (Number(remaining) <= 0) return;
    setFeedback(null);
    try {
      await recordPay({ poId, amount: remaining }).unwrap();
      setFeedback('Supplier payment recorded.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to record supplier payment.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Suppliers &amp; Purchasing</h1>
        <p className="text-sm text-slate-500">
          Manage your supplier directory, purchase orders, goods receipts, and supplier balances.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {/* Supplier Directory & Form */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
          <LuTruck className="h-4 w-4 text-blue-600" />
          Supplier Directory ({suppliers.length})
        </h2>

        <Can permission="suppliers.manage" scope="tenant">
          <form onSubmit={handleAddSupplier} className="mb-4 grid gap-3 sm:grid-cols-5">
            <input
              type="text"
              required
              value={supName}
              onChange={(e) => setSupName(e.target.value)}
              placeholder="Supplier name"
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
            />
            <input
              type="text"
              value={supContact}
              onChange={(e) => setSupContact(e.target.value)}
              placeholder="Contact person"
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={supPhone}
              onChange={(e) => setSupPhone(e.target.value)}
              placeholder="+2519..."
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={creatingSupplier}
              className="inline-flex items-center justify-center gap-1 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <LuPlus className="h-3.5 w-3.5" /> Add Supplier
            </button>
          </form>
        </Can>

        {suppliers.length === 0 ? (
          <p className="text-xs text-slate-500">No suppliers registered yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100 text-sm">
            {suppliers.map((sup) => (
              <li key={sup.id} className="flex flex-wrap items-center justify-between py-2">
                <div>
                  <span className="font-semibold text-slate-900">{sup.name}</span>
                  {sup.contact_person && (
                    <span className="ml-2 text-xs text-slate-500">• {sup.contact_person}</span>
                  )}
                </div>
                <span className="text-xs text-slate-500">
                  {sup.phone_number || '—'} • {sup.payment_terms}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Create Purchase Order */}
      <Can permission="purchases.manage" scope="tenant">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
            <LuPackagePlus className="h-4 w-4 text-blue-600" />
            New Purchase Order
          </h2>
          <form onSubmit={handleCreatePO} className="grid gap-3 sm:grid-cols-5">
            <select
              required
              value={poSupplierId}
              onChange={(e) => setPoSupplierId(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            >
              <option value="">Select Supplier</option>
              {suppliers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
            <select
              required
              value={poProductId}
              onChange={(e) => setPoProductId(e.target.value)}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
            >
              <option value="">Select Product</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <div className="flex gap-2">
              <input
                type="number"
                min={1}
                value={poQty}
                onChange={(e) => setPoQty(e.target.value)}
                placeholder="Qty"
                className="w-20 rounded-lg border border-slate-200 px-2 py-2 text-sm"
              />
              <input
                type="number"
                step="0.01"
                min="0"
                value={poCost}
                onChange={(e) => setPoCost(e.target.value)}
                placeholder="Unit cost"
                className="w-24 rounded-lg border border-slate-200 px-2 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={creatingPO}
              className="rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              Create PO
            </button>
          </form>
        </section>
      </Can>

      {/* Purchase Orders Table */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-bold text-slate-900">Purchase Orders</h2>
        {purchaseOrders.length === 0 ? (
          <p className="text-xs text-slate-500">No purchase orders created yet.</p>
        ) : (
          <div className="space-y-3">
            {purchaseOrders.map((po) => (
              <div key={po.id} className="rounded-lg border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-sm font-bold text-slate-900">
                      {po.po_number}
                    </span>
                    <span className="ml-2 text-sm text-slate-600">— {po.supplier_name}</span>
                    <span className="ml-2 rounded-full bg-blue-50 px-2 py-0.5 text-xs font-semibold capitalize text-blue-700">
                      {po.status.replace('_', ' ')}
                    </span>
                    <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                      Payment: {po.payment_status} ({po.amount_paid}/{po.total_amount} {po.currency})
                    </span>
                  </div>
                  <div className="flex gap-2">
                    {po.status !== 'received' && po.status !== 'cancelled' && (
                      <Can permission="purchases.receive" scope="tenant">
                        <button
                          type="button"
                          disabled={receiving}
                          onClick={() => handleReceiveRemaining(po.id, po.items)}
                          className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                        >
                          Receive Goods
                        </button>
                      </Can>
                    )}
                    {po.payment_status !== 'paid' && (
                      <Can permission="purchases.manage" scope="tenant">
                        <button
                          type="button"
                          disabled={paying}
                          onClick={() => handlePayBalance(po.id, po.total_amount, po.amount_paid)}
                          className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                        >
                          Mark Paid
                        </button>
                      </Can>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
