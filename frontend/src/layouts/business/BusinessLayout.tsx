import { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LuBell,
  LuBriefcase,
  LuBuilding2,
  LuCalculator,
  LuChevronDown,
  LuCreditCard,
  LuCircleHelp,
  LuHouse,
  LuLogOut,
  LuMenu,
  LuPackage,
  LuChartPie,
  LuPlug,
  LuSearch,
  LuSettings,
  LuShoppingBag,
  LuSlidersVertical,
  LuTruck,
  LuUserCog,
  LuUsers,
  LuWarehouse,
  LuX,
} from 'react-icons/lu';
import { useLogoutMutation } from '@/api/authApi';
import { ThemeToggle } from '@/components/common/ThemeToggle';
import { Button } from '@/components/ui/Button';
import { useAppDispatch } from '@/hooks/storeHooks';
import { useAuth } from '@/hooks/useAuth';
import { usePermissions } from '@/hooks/usePermissions';
import { clearSession, setActiveTenantId } from '@/store/authSlice';

interface NavItem {
  label: string;
  to: string;
  icon: typeof LuHouse;
  permission: string;
}

const GENERAL_ITEMS: NavItem[] = [
  { label: 'Dashboard', to: '/', icon: LuHouse, permission: 'business.dashboard.view' },
  { label: 'POS Register', to: '/pos', icon: LuCalculator, permission: 'pos.view' },
  { label: 'Sales & Orders', to: '/orders', icon: LuShoppingBag, permission: 'orders.view' },
  { label: 'Inventory', to: '/inventory', icon: LuWarehouse, permission: 'inventory.view' },
  { label: 'Report & Analytics', to: '/reports', icon: LuChartPie, permission: 'reports.view' },
];

const MANAGEMENT_ITEMS: NavItem[] = [
  { label: 'Branches', to: '/branches', icon: LuBuilding2, permission: 'branches.view' },
  { label: 'Products', to: '/products', icon: LuPackage, permission: 'products.view' },
  { label: 'Suppliers', to: '/suppliers', icon: LuTruck, permission: 'suppliers.view' },
  { label: 'Expenses', to: '/expenses', icon: LuCreditCard, permission: 'expenses.view' },
  { label: 'Customers', to: '/customers', icon: LuUsers, permission: 'business.dashboard.view' },
  { label: 'User & Roles', to: '/team', icon: LuUserCog, permission: 'employees.view' },
];

const SETTINGS_ITEMS: NavItem[] = [
  { label: 'Business Profile', to: '/settings', icon: LuSettings, permission: 'business.profile.view' },
  { label: 'Billing & Subscription', to: '/billing', icon: LuCreditCard, permission: 'tenants.manage' },
  { label: 'Integrations', to: '/integrations', icon: LuPlug, permission: 'tenants.manage' },
  { label: 'System Settings', to: '/system', icon: LuSlidersVertical, permission: 'tenants.manage' },
  { label: 'Help & Support', to: '/support', icon: LuCircleHelp, permission: 'business.dashboard.view' },
];

export function BusinessLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user, memberships, activeTenantId } = useAuth();
  const { can } = usePermissions();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const [logout] = useLogoutMutation();

  const activeMembership =
    memberships.find((m) => m.tenant.id === activeTenantId) ?? memberships[0];

  const handleLogout = async () => {
    try {
      await logout().unwrap();
    } finally {
      dispatch(clearSession());
      navigate('/login');
    }
  };

  const renderGroup = (title: string, items: NavItem[]) => {
    const visible = items.filter((item) => can(item.permission, 'tenant'));
    if (visible.length === 0) return null;
    return (
      <div className="space-y-1">
        <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
          {title}
        </p>
        {visible.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-accent text-primary font-semibold'
                    : 'text-foreground/80 hover:bg-muted hover:text-foreground'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          );
        })}
      </div>
    );
  };

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-foreground/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Clean white sidebar matching Business Workspace reference UI */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 shrink-0 flex-col border-r border-border bg-card transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-border px-5">
          <Link to="/" className="flex min-w-0 items-center gap-2.5">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
              <LuBriefcase className="h-4 w-4" aria-hidden="true" />
            </span>
            <span className="truncate text-base font-bold tracking-tight text-foreground">
              {activeMembership?.tenant.name ?? 'DBMS Business'}
            </span>
          </Link>
          <button
            type="button"
            className="rounded-md p-1 text-muted-foreground hover:bg-muted lg:hidden"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation menu"
          >
            <LuX className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {memberships.length > 1 && (
          <div className="border-b border-border px-4 py-3">
            <label
              htmlFor="tenant-switcher"
              className="mb-1 block text-[11px] font-medium uppercase tracking-wide text-muted-foreground"
            >
              Active business
            </label>
            <select
              id="tenant-switcher"
              value={activeTenantId ?? ''}
              onChange={(e) => dispatch(setActiveTenantId(e.target.value || null))}
              className="h-9 w-full rounded-lg border border-input bg-card px-2.5 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {memberships.map((m) => (
                <option key={m.tenant.id} value={m.tenant.id}>
                  {m.tenant.name}
                </option>
              ))}
            </select>
          </div>
        )}

        <nav
          className="flex-1 space-y-5 overflow-y-auto px-3 py-4"
          aria-label="Business workspace navigation"
        >
          {renderGroup('General', GENERAL_ITEMS)}
          {renderGroup('Management', MANAGEMENT_ITEMS)}
          {renderGroup('Settings', SETTINGS_ITEMS)}
        </nav>

        <div className="border-t border-border p-4">
          <Button
            className="w-full"
            size="sm"
            onClick={() => navigate('/register-business')}
          >
            + Register Business
          </Button>
          <div className="mt-3 flex items-center justify-between text-[11px] text-muted-foreground">
            <span>© 2026 DBMS</span>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1 font-medium text-muted-foreground hover:text-foreground"
            >
              <LuLogOut className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Sign out</span>
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Clean white top bar matching Business Workspace reference UI */}
        <header className="flex h-16 items-center justify-between gap-4 border-b border-border bg-card px-4 sm:px-6">
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <button
              type="button"
              className="rounded-md p-2 text-foreground hover:bg-muted lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
            >
              <LuMenu className="h-5 w-5" aria-hidden="true" />
            </button>

            <div className="hidden h-9 w-full max-w-xs items-center justify-between rounded-lg border border-input bg-background px-3 text-sm text-muted-foreground sm:flex">
              <span className="flex items-center gap-2">
                <LuSearch className="h-4 w-4" aria-hidden="true" />
                <span>Search</span>
              </span>
              <kbd className="rounded border border-border bg-card px-1.5 py-0.5 text-[10px] font-medium">
                ⌘ K
              </kbd>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              aria-label="Notifications"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-card text-foreground hover:bg-accent"
            >
              <LuBell className="h-4 w-4" aria-hidden="true" />
            </button>
            <ThemeToggle />
            <div className="flex items-center gap-2.5 rounded-lg pl-1 pr-2">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                {(user?.full_name || user?.email || 'BO').slice(0, 2).toUpperCase()}
              </div>
              <div className="hidden text-left md:block">
                <p className="max-w-[140px] truncate text-xs font-semibold text-foreground">
                  {user?.full_name || user?.email}
                </p>
                <p className="text-[11px] capitalize text-muted-foreground">
                  {activeMembership?.status ?? 'Member'}
                </p>
              </div>
              <LuChevronDown className="hidden h-3.5 w-3.5 text-muted-foreground md:block" aria-hidden="true" />
            </div>
          </div>
        </header>

        <main className="flex-1 bg-background p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
