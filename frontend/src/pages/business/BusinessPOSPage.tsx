import { useMemo, useState } from 'react';
import { LuCalculator, LuPlus, LuReceipt, LuTrash2 } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import { useListTenantProductsQuery } from '@/api/marketplaceApi';
import {
  useClosePOSSessionMutation,
  useCreatePOSSaleMutation,
  useGetPOSSalesQuery,
  useGetPOSSessionsQuery,
  useOpenPOSSessionMutation,
} from '@/api/operationsApi';
import type { POSSale, POSTenderMethod } from '@/types/operations';

interface PosCartLine {
  product_id: string;
  name: string;
  price: number;
  quantity: number;
}

export function BusinessPOSPage() {
  const { data: productsResp } = useListTenantProductsQuery({});
  const { data: sessionsResp } = useGetPOSSessionsQuery();
  const { data: salesResp } = useGetPOSSalesQuery();
  const [openSession, { isLoading: opening }] = useOpenPOSSessionMutation();
  const [closeSession, { isLoading: closing }] = useClosePOSSessionMutation();
  const [createSale, { isLoading: selling }] = useCreatePOSSaleMutation();

  const products = useMemo(() => productsResp?.data?.results ?? [], [productsResp]);
  const sessions = sessionsResp?.data ?? [];
  const sales = salesResp?.data ?? [];
  const activeSession = sessions.find((s) => s.status === 'open') ?? null;

  const [search, setSearch] = useState('');
  const [cart, setCart] = useState<PosCartLine[]>([]);
  const [customerName, setCustomerName] = useState('');
  const [tenderMethod, setTenderMethod] = useState<POSTenderMethod>('cash');
  const [discountAmount, setDiscountAmount] = useState('0.00');
  const [taxRate, setTaxRate] = useState('15');
  const [openingCash, setOpeningCash] = useState('0.00');
  const [closingCash, setClosingCash] = useState('0.00');
  const [lastReceipt, setLastReceipt] = useState<POSSale | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const filteredProducts = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return products.slice(0, 12);
    return products
      .filter(
        (p) =>
          p.name.toLowerCase().includes(q) ||
          (p.sku && p.sku.toLowerCase().includes(q)),
      )
      .slice(0, 12);
  }, [products, search]);

  const subtotal = useMemo(
    () => cart.reduce((acc, line) => acc + line.price * line.quantity, 0),
    [cart],
  );

  const addToCart = (product: { id: string; name: string; effective_price: string }) => {
    const unitPrice = Number(product.effective_price);
    setCart((prev) => {
      const existing = prev.find((i) => i.product_id === product.id);
      if (existing) {
        return prev.map((i) =>
          i.product_id === product.id ? { ...i, quantity: i.quantity + 1 } : i,
        );
      }
      return [...prev, { product_id: product.id, name: product.name, price: unitPrice, quantity: 1 }];
    });
  };

  const handleOpenSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    try {
      await openSession({ opening_cash: openingCash }).unwrap();
      setFeedback('POS cash session opened.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to open POS session.');
    }
  };

  const handleCloseSession = async () => {
    if (!activeSession) return;
    setFeedback(null);
    try {
      await closeSession({
        sessionId: activeSession.id,
        closing_cash_declared: closingCash,
      }).unwrap();
      setFeedback('POS cash session closed.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to close POS session.');
    }
  };

  const handleCompleteSale = async (e: React.FormEvent) => {
    e.preventDefault();
    if (cart.length === 0) return;
    setFeedback(null);
    try {
      const res = await createSale({
        session_id: activeSession?.id ?? null,
        customer_name: customerName.trim(),
        tender_method: tenderMethod,
        discount_amount: discountAmount || '0.00',
        tax_rate_percent: taxRate || '0.00',
        items: cart.map((c) => ({ product_id: c.product_id, quantity: c.quantity })),
      }).unwrap();
      setLastReceipt(res.data);
      setCart([]);
      setCustomerName('');
      setDiscountAmount('0.00');
      setFeedback(`Sale completed — Receipt ${res.data.receipt_number}`);
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to complete POS sale.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Point of Sale (POS)</h1>
          <p className="text-sm text-slate-500">
            In-store checkout synchronized with your authoritative business inventory.
          </p>
        </div>

        <Can permission="pos.manage_sessions" scope="tenant">
          {activeSession ? (
            <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs">
              <span className="font-semibold text-emerald-800">
                Session Open (Expected Cash: ETB {activeSession.expected_cash})
              </span>
              <input
                type="number"
                step="0.01"
                value={closingCash}
                onChange={(e) => setClosingCash(e.target.value)}
                aria-label="Closing cash declared"
                className="w-24 rounded border border-emerald-300 bg-white px-2 py-1 text-xs"
              />
              <button
                type="button"
                disabled={closing}
                onClick={handleCloseSession}
                className="rounded bg-emerald-700 px-2.5 py-1 font-semibold text-white hover:bg-emerald-800"
              >
                Close Shift
              </button>
            </div>
          ) : (
            <form onSubmit={handleOpenSession} className="flex items-center gap-2">
              <input
                type="number"
                step="0.01"
                value={openingCash}
                onChange={(e) => setOpeningCash(e.target.value)}
                aria-label="Opening cash float"
                className="w-28 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
              />
              <button
                type="submit"
                disabled={opening}
                className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
              >
                Open Cash Session
              </button>
            </form>
          )}
        </Can>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Product Lookup */}
        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-base font-bold text-slate-900">Product Lookup</h2>
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by product name or SKU..."
              className="w-64 rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            />
          </div>

          {filteredProducts.length === 0 ? (
            <p className="text-sm text-slate-500">No matching products found.</p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-3">
              {filteredProducts.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => addToCart(p)}
                  className="flex flex-col justify-between rounded-lg border border-slate-200 p-3 text-left transition hover:border-blue-400 hover:bg-blue-50/40"
                >
                  <div>
                    <div className="font-semibold text-slate-900">{p.name}</div>
                    <div className="text-xs text-slate-500">
                      {p.sku ? `SKU: ${p.sku} • ` : ''}Stock: {p.stock_quantity}
                    </div>
                  </div>
                  <div className="mt-2 flex items-center justify-between text-sm font-bold text-blue-700">
                    <span>ETB {p.effective_price}</span>
                    <LuPlus className="h-4 w-4" />
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        {/* POS Register Cart */}
        <aside className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
            <LuCalculator className="h-4 w-4 text-blue-600" />
            Current Sale
          </h2>
          <form onSubmit={handleCompleteSale} className="space-y-4">
            {cart.length === 0 ? (
              <p className="rounded-lg border border-dashed border-slate-200 p-4 text-center text-xs text-slate-500">
                Select products from the catalog to start a sale.
              </p>
            ) : (
              <ul className="divide-y divide-slate-100 text-sm">
                {cart.map((line) => (
                  <li key={line.product_id} className="flex items-center justify-between py-2">
                    <div>
                      <div className="font-medium text-slate-900">{line.name}</div>
                      <div className="text-xs text-slate-500">ETB {line.price.toFixed(2)}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <input
                        type="number"
                        min={1}
                        value={line.quantity}
                        onChange={(e) => {
                          const qty = Math.max(1, Number(e.target.value) || 1);
                          setCart((prev) =>
                            prev.map((i) =>
                              i.product_id === line.product_id ? { ...i, quantity: qty } : i,
                            ),
                          );
                        }}
                        className="w-14 rounded border border-slate-200 px-2 py-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() =>
                          setCart((prev) => prev.filter((i) => i.product_id !== line.product_id))
                        }
                        className="text-rose-600 hover:text-rose-800"
                      >
                        <LuTrash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div>
                <label className="mb-1 block text-slate-600">Discount (ETB)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={discountAmount}
                  onChange={(e) => setDiscountAmount(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-600">Tax (%)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={taxRate}
                  onChange={(e) => setTaxRate(e.target.value)}
                  className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div>
                <label className="mb-1 block text-slate-600">Tender Method</label>
                <select
                  value={tenderMethod}
                  onChange={(e) => setTenderMethod(e.target.value as POSTenderMethod)}
                  className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5"
                >
                  <option value="cash">Cash</option>
                  <option value="card">Card</option>
                  <option value="mobile_money">Mobile Money</option>
                  <option value="bank_transfer">Bank Transfer</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-slate-600">Walk-in Customer</label>
                <input
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="Optional"
                  className="w-full rounded-lg border border-slate-200 px-2.5 py-1.5"
                />
              </div>
            </div>

            <div className="border-t border-slate-100 pt-3 text-sm font-bold text-slate-900">
              <div className="flex justify-between">
                <span>Items Subtotal</span>
                <span>ETB {subtotal.toFixed(2)}</span>
              </div>
            </div>

            <Can permission="pos.sell" scope="tenant">
              <button
                type="submit"
                disabled={selling || cart.length === 0}
                className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {selling ? 'Processing...' : 'Complete POS Sale'}
              </button>
            </Can>
          </form>
        </aside>
      </div>

      {lastReceipt && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-sm">
          <div className="flex items-center gap-2 font-bold text-emerald-900">
            <LuReceipt className="h-4 w-4" />
            Receipt {lastReceipt.receipt_number}
          </div>
          <p className="mt-1 text-xs text-emerald-800">
            Subtotal: ETB {lastReceipt.subtotal_amount} • Discount: ETB {lastReceipt.discount_amount} •
            Tax: ETB {lastReceipt.tax_amount} • Total: ETB {lastReceipt.total_amount} (
            {lastReceipt.tender_method})
          </p>
        </div>
      )}

      {/* Sales History */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-bold text-slate-900">Recent POS Sales</h2>
        {sales.length === 0 ? (
          <p className="text-xs text-slate-500">No POS sales recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Receipt #</th>
                  <th className="px-3 py-2">Cashier</th>
                  <th className="px-3 py-2">Method</th>
                  <th className="px-3 py-2">Total</th>
                  <th className="px-3 py-2">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {sales.slice(0, 20).map((s) => (
                  <tr key={s.id}>
                    <td className="px-3 py-2 font-mono text-xs font-bold">{s.receipt_number}</td>
                    <td className="px-3 py-2 text-xs text-slate-600">{s.cashier_email}</td>
                    <td className="px-3 py-2 text-xs capitalize">{s.tender_method.replace('_', ' ')}</td>
                    <td className="px-3 py-2 font-semibold">ETB {s.total_amount}</td>
                    <td className="px-3 py-2 text-xs text-slate-500">
                      {new Date(s.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
