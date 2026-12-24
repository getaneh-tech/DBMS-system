import { useState } from 'react';
import { LuBoxes, LuSlidersHorizontal } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import {
  useAdjustInventoryStockMutation,
  useGetInventoryBalancesQuery,
  useGetInventoryMovementsQuery,
} from '@/api/transactionsApi';
import type { StockBalance } from '@/types/transactions';

export function BusinessInventoryPage() {
  const { data: balancesResp, isLoading } = useGetInventoryBalancesQuery();
  const { data: movementsResp } = useGetInventoryMovementsQuery();
  const [adjustStock, { isLoading: adjusting }] = useAdjustInventoryStockMutation();

  const [target, setTarget] = useState<StockBalance | null>(null);
  const [delta, setDelta] = useState('10');
  const [reason, setReason] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const balances = balancesResp?.data ?? [];
  const movements = movementsResp?.data ?? [];

  const handleAdjust = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target) return;
    setFeedback(null);
    const parsedDelta = Number(delta);
    if (!Number.isInteger(parsedDelta) || parsedDelta === 0) {
      setFeedback('Quantity delta must be a non-zero integer.');
      return;
    }
    try {
      await adjustStock({
        product_id: target.product,
        branch_id: target.branch,
        quantity_delta: parsedDelta,
        movement_type: parsedDelta > 0 ? 'restock' : 'adjustment',
        reason: reason.trim() || 'Manual inventory adjustment',
      }).unwrap();
      setFeedback(`Stock updated for ${target.product_name}.`);
      setTarget(null);
      setReason('');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to adjust stock.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Inventory Management</h1>
        <p className="text-sm text-slate-500">
          Track on-hand, reserved, and available stock synchronized with marketplace orders.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      {isLoading ? (
        <div className="text-sm text-slate-500">Loading inventory balances...</div>
      ) : balances.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center">
          <LuBoxes className="mx-auto h-9 w-9 text-slate-300" />
          <p className="mt-2 text-sm font-medium text-slate-700">No tracked stock balances yet</p>
          <p className="text-xs text-slate-500">Create tracked products to manage stock levels here.</p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Branch</th>
                <th className="px-4 py-3">On Hand</th>
                <th className="px-4 py-3">Reserved</th>
                <th className="px-4 py-3">Available</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {balances.map((row) => (
                <tr key={row.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {row.product_name}
                    {row.product_sku && (
                      <span className="ml-2 text-xs text-slate-400">({row.product_sku})</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{row.branch_name ?? 'Default'}</td>
                  <td className="px-4 py-3">{row.quantity_on_hand}</td>
                  <td className="px-4 py-3 text-amber-700">{row.reserved_quantity}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        row.is_low_stock
                          ? 'bg-rose-50 text-rose-700'
                          : 'bg-emerald-50 text-emerald-700'
                      }`}
                    >
                      {row.available_quantity} {row.is_low_stock ? '• Low' : ''}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Can permission="inventory.adjust" scope="tenant">
                      <button
                        type="button"
                        onClick={() => {
                          setTarget(row);
                          setDelta('10');
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <LuSlidersHorizontal className="h-3.5 w-3.5" /> Adjust
                      </button>
                    </Can>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Stock Adjustment Modal */}
      {target && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-4">
          <form
            onSubmit={handleAdjust}
            className="w-full max-w-md space-y-4 rounded-xl bg-white p-6 shadow-xl"
          >
            <h2 className="text-base font-bold text-slate-900">
              Adjust Stock — {target.product_name}
            </h2>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">
                Quantity Delta (positive to restock, negative to deduct)
              </label>
              <input
                type="number"
                required
                value={delta}
                onChange={(e) => setDelta(e.target.value)}
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Reason</label>
              <input
                type="text"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Supplier restock / physical count correction"
                className="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setTarget(null)}
                className="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={adjusting}
                className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
              >
                {adjusting ? 'Saving...' : 'Apply Adjustment'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Recent Stock Movements */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-bold text-slate-900">Recent Stock Movements</h2>
        {movements.length === 0 ? (
          <p className="text-xs text-slate-500">No inventory movements recorded yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100 text-xs">
            {movements.slice(0, 15).map((mov) => (
              <li key={mov.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <div>
                  <span className="font-semibold text-slate-900">{mov.product_name}</span>{' '}
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 uppercase text-slate-600">
                    {mov.movement_type}
                  </span>{' '}
                  <span className="text-slate-500">{mov.reason}</span>
                </div>
                <div className="font-mono">
                  <span className={mov.quantity_delta >= 0 ? 'text-emerald-700' : 'text-rose-700'}>
                    {mov.quantity_delta >= 0 ? `+${mov.quantity_delta}` : mov.quantity_delta}
                  </span>{' '}
                  <span className="text-slate-500">(avail: {mov.balance_after})</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
