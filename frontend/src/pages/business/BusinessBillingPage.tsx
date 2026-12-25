import { useGetMyTenantSubscriptionQuery, useGetSubscriptionPlansQuery } from '@/api/platformApi';

export function BusinessBillingPage() {
  const { data: subResp, isLoading } = useGetMyTenantSubscriptionQuery();
  const { data: plansResp } = useGetSubscriptionPlansQuery();

  const subscription = subResp?.data ?? null;
  const plans = (plansResp?.data ?? []).filter((p) => p.is_active);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Billing &amp; Subscription</h1>
        <p className="text-sm text-slate-500">
          Your active platform subscription plan, limits, and available SaaS tiers.
        </p>
      </div>

      {isLoading ? (
        <p className="text-sm text-slate-500">Loading subscription details...</p>
      ) : subscription ? (
        <div className="rounded-xl border border-blue-200 bg-blue-50/40 p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">{subscription.plan_name}</h2>
              <p className="text-xs text-slate-600">
                Status: <span className="font-semibold capitalize">{subscription.status}</span> •
                Monthly Price: ETB {subscription.monthly_price}
              </p>
            </div>
            <div className="text-xs text-slate-700">
              Entitlements: {subscription.max_products} products • {subscription.max_branches}{' '}
              branches • {subscription.max_employees} employees
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600">
          No subscription plan assigned to this business yet. Contact a platform administrator to
          activate a plan.
        </div>
      )}

      <section className="space-y-3">
        <h2 className="text-base font-bold text-slate-900">Available Plans</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          {plans.map((p) => (
            <div key={p.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="text-base font-bold text-slate-900">{p.name}</div>
              <div className="mt-1 text-xl font-extrabold text-blue-700">
                {p.currency} {p.monthly_price}/mo
              </div>
              <p className="mt-2 text-xs text-slate-500">{p.description || 'Standard SaaS tier'}</p>
              <ul className="mt-3 space-y-1 text-xs text-slate-600">
                <li>Up to {p.max_products} products</li>
                <li>Up to {p.max_branches} branches</li>
                <li>Up to {p.max_employees} employees</li>
              </ul>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
