import { useState } from 'react';
import {
  LuTriangleAlert,
  LuBuilding2,
  LuDownload,
  LuEllipsisVertical,
  LuPlus,
  LuSearch,
  LuTrendingUp,
  LuUsers,
} from 'react-icons/lu';
import { useListAuditLogsQuery, useListTenantsQuery, useListUsersQuery } from '@/api/phase1Api';
import { ThemeToggle } from '@/components/common/ThemeToggle';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { usePermissions } from '@/hooks/usePermissions';

interface AdminHomePageProps {
  sectionTitle?: string;
}

const OUTCOME_BADGE: Record<string, string> = {
  success: 'bg-success/10 text-success border-success/25',
  failure: 'bg-error/10 text-error border-error/25',
  denied: 'bg-warning/10 text-warning border-warning/25',
};

export function AdminHomePage({ sectionTitle = 'Overview' }: AdminHomePageProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const { can } = usePermissions();

  const canViewUsers = can('users.view', 'platform');
  const canViewTenants = can('tenants.view', 'platform');
  const canViewAudit = can('audit.view', 'platform');

  const { data: usersData } = useListUsersQuery({ page_size: 1 }, { skip: !canViewUsers });
  const { data: tenantsData } = useListTenantsQuery({ page_size: 1 }, { skip: !canViewTenants });
  const { data: auditData } = useListAuditLogsQuery({ page_size: 8 }, { skip: !canViewAudit });

  const totalUsers = canViewUsers ? (usersData?.data.count ?? 0) : null;
  const totalTenants = canViewTenants ? (tenantsData?.data.count ?? 0) : null;
  const auditLogs = auditData?.data.results ?? [];
  const filteredLogs = searchQuery.trim()
    ? auditLogs.filter(
        (log) =>
          log.actor_email.toLowerCase().includes(searchQuery.toLowerCase()) ||
          log.action.toLowerCase().includes(searchQuery.toLowerCase()) ||
          log.resource_type.toLowerCase().includes(searchQuery.toLowerCase()),
      )
    : auditLogs;

  const deniedEvents = canViewAudit
    ? auditLogs.filter((log) => log.outcome === 'denied' || log.outcome === 'failure').length
    : null;

  return (
    <div className="space-y-6">
      {/* Header matching Platform Admin reference UI */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-primary">{sectionTitle}</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Welcome back, here&apos;s what&apos;s happening across the DBMS platform today.
          </p>
        </div>

        <div className="flex flex-col items-stretch gap-2.5 sm:items-end">
          <div className="flex items-center gap-2">
            <div className="flex h-10 w-full items-center overflow-hidden rounded-full border border-input bg-card pl-3.5 pr-1 shadow-sm sm:w-80">
              <LuSearch className="mr-2 h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by User ID, Email, or Action..."
                className="w-full bg-transparent text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
                aria-label="Search platform records"
              />
              <Button size="sm" className="h-8 rounded-full px-4">
                Search
              </Button>
            </div>
            <div className="hidden lg:block">
              <ThemeToggle />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button variant="outline" size="sm" disabled title="Exports launch in Phase 7">
              <LuDownload className="h-4 w-4" aria-hidden="true" />
              <span>Export</span>
            </Button>
            <Button size="sm" disabled title="Platform reports launch in Phase 7">
              <LuPlus className="h-4 w-4" aria-hidden="true" />
              <span>New Report</span>
            </Button>
          </div>
        </div>
      </div>

      {/* 3-Column KPI row with colored icon badges */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card className="p-5">
          <div className="flex items-start justify-between">
            <p className="text-xs font-medium text-muted-foreground">Registered Users</p>
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-success/10 text-success">
              <LuUsers className="h-5 w-5" aria-hidden="true" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-bold tracking-tight text-foreground">
            {totalUsers !== null ? totalUsers.toLocaleString() : '—'}
          </p>
          <p className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
            <LuTrendingUp className="h-3.5 w-3.5 text-success" aria-hidden="true" />
            <span>{canViewUsers ? 'Live platform directory' : 'Requires users.view permission'}</span>
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-start justify-between">
            <p className="text-xs font-medium text-muted-foreground">Business Tenants</p>
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent text-primary">
              <LuBuilding2 className="h-5 w-5" aria-hidden="true" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-bold tracking-tight text-foreground">
            {totalTenants !== null ? totalTenants.toLocaleString() : '—'}
          </p>
          <p className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
            <LuTrendingUp className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
            <span>{canViewTenants ? 'Isolated tenant workspaces' : 'Requires tenants.view permission'}</span>
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-start justify-between">
            <p className="text-xs font-medium text-muted-foreground">Security Alerts (Recent)</p>
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-warning/15 text-warning">
              <LuTriangleAlert className="h-5 w-5" aria-hidden="true" />
            </span>
          </div>
          <p className="mt-3 text-3xl font-bold tracking-tight text-foreground">
            {deniedEvents !== null ? deniedEvents.toLocaleString() : '—'}
          </p>
          <p className="mt-2 text-xs text-muted-foreground">
            {canViewAudit ? (
              <>
                <span className="font-medium text-error">Audit monitored</span> · latest events
              </>
            ) : (
              'Requires audit.view permission'
            )}
          </p>
        </Card>
      </div>

      {/* 2-Column Main Panel: Platform Growth + Recent Activity */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Card className="p-5 xl:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-semibold text-foreground">Platform Growth</h2>
              <p className="text-xs text-muted-foreground">
                Marketplace analytics &amp; GMV series unlock with Phase 2–7 transaction modules.
              </p>
            </div>
            <select
              aria-label="Select growth timeframe"
              defaultValue="30d"
              className="h-9 rounded-lg border border-input bg-card px-3 text-xs font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="30d">Last 30 Days</option>
              <option value="90d">Last 90 Days</option>
              <option value="1y">Last 12 Months</option>
            </select>
          </div>

          <div className="mt-6 flex h-56 flex-col items-center justify-center rounded-lg border border-dashed border-border bg-muted/30 px-4 text-center">
            <LuTrendingUp className="h-8 w-8 text-primary/60" aria-hidden="true" />
            <p className="mt-2 text-sm font-medium text-foreground">
              Phase 1 Foundation Ready
            </p>
            <p className="mt-1 max-w-md text-xs text-muted-foreground">
              Chart canvas is reserved for real platform growth metrics once business onboarding and
              marketplace orders are implemented.
            </p>
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-foreground">Recent Activity</h2>
            <span className="text-xs font-medium text-primary">Audit Feed</span>
          </div>

          <div className="mt-4 space-y-3">
            {filteredLogs.length === 0 ? (
              <div className="rounded-lg border border-dashed border-border bg-muted/30 p-6 text-center text-xs text-muted-foreground">
                {canViewAudit
                  ? 'No audit events match your current filter.'
                  : 'Grant audit.view permission to monitor live security events.'}
              </div>
            ) : (
              filteredLogs.slice(0, 6).map((log) => (
                <div key={log.id} className="flex items-start gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent text-xs font-semibold text-primary">
                    {(log.actor_email || 'SY').slice(0, 2).toUpperCase()}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium text-foreground">
                      {log.actor_email || 'System'}
                    </p>
                    <p className="truncate text-xs text-muted-foreground">{log.action}</p>
                  </div>
                  <span className="shrink-0 text-[11px] text-muted-foreground">
                    {new Date(log.created_at).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </span>
                </div>
              ))
            )}
          </div>
        </Card>
      </div>

      {/* Bottom full-width rounded data table with soft blue header */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="bg-accent text-xs font-semibold text-accent-foreground">
              <tr>
                <th className="px-4 py-3.5">ID</th>
                <th className="px-4 py-3.5">Actor</th>
                <th className="px-4 py-3.5">Resource</th>
                <th className="px-4 py-3.5">Date</th>
                <th className="px-4 py-3.5">Action</th>
                <th className="px-4 py-3.5">Outcome</th>
                <th className="px-4 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border bg-card">
              {filteredLogs.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-sm text-muted-foreground">
                    {canViewAudit
                      ? 'No audit records found.'
                      : 'Sign in with audit.view permission to inspect audit records.'}
                  </td>
                </tr>
              ) : (
                filteredLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-muted/40">
                    <td className="px-4 py-3 font-mono text-xs text-muted-foreground">
                      {log.id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3 font-medium text-foreground">
                      {log.actor_email || 'System'}
                    </td>
                    <td className="px-4 py-3 text-muted-foreground">{log.resource_type}</td>
                    <td className="px-4 py-3 text-muted-foreground">
                      {new Date(log.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-primary">{log.action}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${
                          OUTCOME_BADGE[log.outcome] ?? 'bg-muted text-foreground'
                        }`}
                      >
                        {log.outcome}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        aria-label="Row actions"
                        className="rounded-md p-1 text-muted-foreground hover:bg-accent hover:text-foreground"
                      >
                        <LuEllipsisVertical className="h-4 w-4" aria-hidden="true" />
                      </button>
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
