import { useState } from 'react';
import { LuLayers, LuPlus } from 'react-icons/lu';
import { Can } from '@/components/guards/Can';
import { useListTenantsQuery } from '@/api/phase1Api';
import {
  useAssignBusinessSubscriptionMutation,
  useCreateSubscriptionPlanMutation,
  useGetBusinessSubscriptionsQuery,
  useGetSubscriptionPlansQuery,
} from '@/api/platformApi';
import type { SubscriptionStatus } from '@/types/platform';

export function AdminSubscriptionsPage() {
  const { data: plansResp } = useGetSubscriptionPlansQuery();
  const { data: subsResp, isLoading } = useGetBusinessSubscriptionsQuery();
  const { data: tenantsResp } = useListTenantsQuery({ page_size: 50 });
  const [createPlan, { isLoading: creating }] = useCreateSubscriptionPlanMutation();
  const [assignSub, { isLoading: assigning }] = useAssignBusinessSubscriptionMutation();

  const plans = plansResp?.data ?? [];
  const subs = subsResp?.data ?? [];
  const tenants = tenantsResp?.data?.results ?? [];

  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [monthlyPrice, setMonthlyPrice] = useState('500.00');
  const [tenantId, setTenantId] = useState('');
  const [planId, setPlanId] = useState('');
  const [subStatus, setSubStatus] = useState<SubscriptionStatus>('active');
  const [feedback, setFeedback] = useState<string | null>(null);

  const handleCreatePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !code.trim()) return;
    setFeedback(null);
    try {
      await createPlan({
        name: name.trim(),
        code: code.trim().toLowerCase(),
        monthly_price: monthlyPrice,
      }).unwrap();
      setName('');
      setCode('');
      setFeedback('Subscription plan created.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to create subscription plan.');
    }
  };

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tenantId || !planId) return;
    setFeedback(null);
    try {
      await assignSub({ tenant_id: tenantId, plan_id: planId, status: subStatus }).unwrap();
      setFeedback('Business subscription updated.');
    } catch (err: unknown) {
      const apiErr = err as { data?: { message?: string } };
      setFeedback(apiErr?.data?.message || 'Unable to assign subscription.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Subscriptions &amp; Plans</h1>
        <p className="text-sm text-slate-500">
          Manage SaaS subscription plans, entitlements, and business tenant assignments.
        </p>
      </div>

      {feedback && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-800">
          {feedback}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Can permission="platform.subscriptions.manage" scope="platform">
          <form
            onSubmit={handleCreatePlan}
            className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <LuPlus className="h-4 w-4 text-blue-600" />
              Create Plan
            </h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Plan name (e.g. Growth)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <input
                type="text"
                required
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="growth"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
              <input
                type="number"
                step="0.01"
                min="0"
                required
                value={monthlyPrice}
                onChange={(e) => setMonthlyPrice(e.target.value)}
                placeholder="Price (ETB)"
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={creating}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {creating ? 'Creating...' : 'Create Plan'}
            </button>
          </form>

          <form
            onSubmit={handleAssign}
            className="space-y-3 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <LuLayers className="h-4 w-4 text-blue-600" />
              Assign Tenant Subscription
            </h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <select
                required
                value={tenantId}
                onChange={(e) => setTenantId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">Select Tenant</option>
                {tenants.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
              <select
                required
                value={planId}
                onChange={(e) => setPlanId(e.target.value)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="">Select Plan</option>
                {plans.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.monthly_price} {p.currency})
                  </option>
                ))}
              </select>
              <select
                value={subStatus}
                onChange={(e) => setSubStatus(e.target.value as SubscriptionStatus)}
                className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
              >
                <option value="active">Active</option>
                <option value="trial">Trial</option>
                <option value="past_due">Past Due</option>
                <option value="cancelled">Cancelled</option>
              </select>
            </div>
            <button
              type="submit"
              disabled={assigning}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              {assigning ? 'Assigning...' : 'Assign Plan'}
            </button>
          </form>
        </Can>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-base font-bold text-slate-900">
          Business Subscriptions ({subs.length})
        </h2>
        {isLoading ? (
          <p className="text-sm text-slate-500">Loading subscriptions...</p>
        ) : subs.length === 0 ? (
          <p className="text-xs text-slate-500">No business subscriptions assigned yet.</p>
        ) : (
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Business</th>
                <th className="px-3 py-2">Plan</th>
                <th className="px-3 py-2">Monthly Price</th>
                <th className="px-3 py-2">Limits (Prod/Br/Emp)</th>
                <th className="px-3 py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {subs.map((s) => (
                <tr key={s.id}>
                  <td className="px-3 py-2 font-medium text-slate-900">{s.tenant_name}</td>
                  <td className="px-3 py-2 text-xs">{s.plan_name}</td>
                  <td className="px-3 py-2 text-xs font-semibold">ETB {s.monthly_price}</td>
                  <td className="px-3 py-2 text-xs text-slate-600">
                    {s.max_products} / {s.max_branches} / {s.max_employees}
                  </td>
                  <td className="px-3 py-2 text-xs capitalize">{s.status.replace('_', ' ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
