import { useState } from 'react';
import {
  LuTriangleAlert,
  LuChartColumn,
  LuBuilding2,
  LuChevronRight,
  LuFilter,
  LuPlus,
  LuSearch,
  LuShieldCheck,
  LuShoppingBag,
  LuTrendingUp,
} from 'react-icons/lu';
import { useListAuditLogsQuery } from '@/api/phase1Api';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { useAuth } from '@/hooks/useAuth';
import { usePermissions } from '@/hooks/usePermissions';

interface BusinessHomePageProps {
  sectionTitle?: string;
}

const OUTCOME_BADGE: Record<string, string> = {
  success: 'bg-success/10 text-success border-success/25',
  failure: 'bg-error/10 text-error border-error/25',
  denied: 'bg-warning/10 text-warning border-warning/25',
};

export function BusinessHomePage({ sectionTitle = 'Dashboard' }: BusinessHomePageProps) {
  const [activitySearch, setActivitySearch] = useState('');
  const { user, memberships, activeTenantId } = useAuth();
  const { tenantPermissions, can } = usePermissions();

  const activeMembership =
    memberships.find((m) => m.tenant.id === activeTenantId) ?? memberships[0];
  const canViewAudit = can('audit.view', 'tenant');
  const { data: auditData } = useListAuditLogsQuery({ page_size: 8 }, { skip: !canViewAudit });

  const activities = (auditData?.data.results ?? []).filter((item) => {
    if (!activitySearch.trim()) return true;
    const q = activitySearch.toLowerCase();
    return (
      item.action.toLowerCase().includes(q) ||
      item.resource_type.toLowerCase().includes(q) ||
      item.actor_email.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-5">
      {/* Page header matching Business Workspace reference UI */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">{sectionTitle}</h1>
          <p className="text-xs text-muted-foreground">
            {activeMembership?.tenant.name ?? 'Business Workspace'} — Tenant-isolated operations shell
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Reporting period"
            defaultValue="current"
            className="h-9 rounded-lg border border-input bg-card px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            <option value="current">Current Month</option>
            <option value="quarter">This Quarter</option>
            <option value="year">This Year</option>
          </select>
          <Button size="sm" disabled title="Orders module launches in Phase 4">
            <LuPlus className="h-4 w-4" aria-hidden="true" />
            <span>New Order</span>
          </Button>
        </div>
      </div>

      {/* 4-column KPI row matching Business Workspace reference UI */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <LuBuilding2 className="h-4 w-4 text-primary" aria-hidden="true" />
              Tenant Status
            </span>
            <LuChevronRight className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-2xl font-bold capitalize text-foreground">
              {activeMembership?.tenant.status ?? 'None'}
            </span>
            <span className="rounded-md bg-success/10 px-2 py-0.5 text-[11px] font-medium text-success">
              Isolated
            </span>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            Verified via active membership
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <LuShoppingBag className="h-4 w-4 text-primary" aria-hidden="true" />
              Memberships
            </span>
            <LuChevronRight className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-2xl font-bold text-foreground">{memberships.length}</span>
            <span className="rounded-md bg-accent px-2 py-0.5 text-[11px] font-medium text-primary">
              Active
            </span>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            Authorized businesses linked
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <LuShieldCheck className="h-4 w-4 text-primary" aria-hidden="true" />
              Permissions
            </span>
            <LuChevronRight className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-2xl font-bold text-foreground">{tenantPermissions.length}</span>
            <span className="rounded-md bg-accent px-2 py-0.5 text-[11px] font-medium text-primary">
              PBAC
            </span>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            Scoped to current tenant
          </p>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <LuTriangleAlert className="h-4 w-4 text-warning" aria-hidden="true" />
              Email Status
            </span>
            <LuChevronRight className="h-4 w-4" aria-hidden="true" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            <span className="text-2xl font-bold text-foreground">
              {user?.is_email_verified ? 'Verified' : 'Pending'}
            </span>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            {user?.is_email_verified ? 'Account ready for operations' : 'Check email verification link'}
          </p>
        </Card>
      </div>

      {/* 3-panel analytics layout matching Business Workspace reference UI */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-foreground">Top Selling Products</h2>
            <span className="rounded-md border border-border px-2 py-0.5 text-[11px] text-muted-foreground">
              Phase 3+
            </span>
          </div>
          <div className="mt-6 flex h-44 flex-col items-center justify-center rounded-lg border border-dashed border-border bg-muted/30 px-3 text-center">
            <LuChartColumn className="h-7 w-7 text-primary/60" aria-hidden="true" />
            <p className="mt-2 text-xs font-medium text-foreground">Catalogue not yet enabled</p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Product sales rankings appear here after Phase 3–4 modules go live.
            </p>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-foreground">Sales &amp; Orders Analytics</h2>
            <span className="rounded-md border border-border px-2 py-0.5 text-[11px] text-muted-foreground">
              Phase 4+
            </span>
          </div>
          <div className="mt-6 flex h-44 flex-col items-center justify-center rounded-lg border border-dashed border-border bg-muted/30 px-3 text-center">
            <LuTrendingUp className="h-7 w-7 text-primary/60" aria-hidden="true" />
            <p className="mt-2 text-xs font-medium text-foreground">Order lifecycle awaiting Phase 4</p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Completed, processing, cancelled, and returned order bars will render here.
            </p>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-foreground">Channel Performance</h2>
            <span className="rounded-md border border-border px-2 py-0.5 text-[11px] text-muted-foreground">
              Phase 5+
            </span>
          </div>
          <div className="mt-6 flex h-44 flex-col items-center justify-center rounded-lg border border-dashed border-border bg-muted/30 px-3 text-center">
            <div className="h-14 w-28 rounded-t-full border-8 border-b-0 border-primary/25" />
            <p className="mt-3 text-xs font-medium text-foreground">Marketplace &amp; POS channels</p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Connected once online orders and POS sync launch.
            </p>
          </div>
        </Card>
      </div>

      {/* Bottom full-width Recent Activities card matching reference UI */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4">
          <h2 className="text-sm font-semibold text-foreground">Recent Activities</h2>
          <div className="flex items-center gap-2">
            <div className="relative">
              <LuSearch
                className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <input
                type="search"
                value={activitySearch}
                onChange={(e) => setActivitySearch(e.target.value)}
                placeholder="Search activities..."
                aria-label="Search tenant activities"
                className="h-8 rounded-lg border border-input bg-background pl-8 pr-3 text-xs text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
            </div>
            <Button variant="outline" size="sm" className="h-8 text-xs">
              <LuFilter className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Filter</span>
            </Button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] text-left text-sm">
            <thead className="bg-muted/50 text-xs font-semibold text-muted-foreground">
              <tr>
                <th className="px-5 py-3">Time</th>
                <th className="px-5 py-3">Activity</th>
                <th className="px-5 py-3">Category</th>
                <th className="px-5 py-3">User</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {activities.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-xs text-muted-foreground">
                    {canViewAudit
                      ? 'No tenant activity recorded yet.'
                      : 'Tenant activity feed requires audit.view permission.'}
                  </td>
                </tr>
              ) : (
                activities.map((item) => (
                  <tr key={item.id} className="hover:bg-muted/30">
                    <td className="px-5 py-3 text-xs text-muted-foreground">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3 font-medium text-foreground">{item.action}</td>
                    <td className="px-5 py-3 text-xs text-muted-foreground">{item.resource_type}</td>
                    <td className="px-5 py-3 text-xs text-muted-foreground">
                      {item.actor_email || 'System'}
                    </td>
                    <td className="px-5 py-3">
                      <span
                        className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${
                          OUTCOME_BADGE[item.outcome] ?? 'bg-muted text-foreground'
                        }`}
                      >
                        {item.outcome}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
