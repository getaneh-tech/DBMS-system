import { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LuBuilding2,
  LuCalendarClock,
  LuChevronDown,
  LuCreditCard,
  LuFileChartColumn,
  LuFileText,
  LuGavel,
  LuLayoutGrid,
  LuLogOut,
  LuMenu,
  LuPackage,
  LuShieldCheck,
  LuSlidersHorizontal,
  LuTags,
  LuUsers,
  LuX,
} from 'react-icons/lu';
import { useLogoutMutation } from '@/api/authApi';
import { ThemeToggle } from '@/components/common/ThemeToggle';
import { useAppDispatch } from '@/hooks/storeHooks';
import { useAuth } from '@/hooks/useAuth';
import { usePermissions } from '@/hooks/usePermissions';
import { clearSession } from '@/store/authSlice';

interface NavItem {
  label: string;
  to: string;
  icon: typeof LuLayoutGrid;
  permission: string;
  hasDropdown?: boolean;
}

const MANAGEMENT_ITEMS: NavItem[] = [
  { label: 'Users', to: '/users', icon: LuUsers, permission: 'users.view', hasDropdown: true },
  { label: 'Businesses', to: '/businesses', icon: LuBuilding2, permission: 'businesses.review', hasDropdown: true },
  { label: 'Approvals', to: '/approvals', icon: LuCalendarClock, permission: 'businesses.review', hasDropdown: true },
  { label: 'Business Categories', to: '/categories', icon: LuTags, permission: 'business_categories.manage' },
  { label: 'Product Categories', to: '/product-categories', icon: LuTags, permission: 'product_categories.manage' },
  { label: 'Products', to: '/products', icon: LuPackage, permission: 'products.moderate' },
  { label: 'Orders', to: '/orders', icon: LuCalendarClock, permission: 'platform.orders.view' },
  { label: 'Disputes', to: '/disputes', icon: LuGavel, permission: 'platform.disputes.view', hasDropdown: true },
  { label: 'Payments', to: '/payments', icon: LuCreditCard, permission: 'payments.view', hasDropdown: true },
  { label: 'Commissions', to: '/commissions', icon: LuCreditCard, permission: 'platform.commissions.view' },
  { label: 'Subscriptions', to: '/subscriptions', icon: LuBuilding2, permission: 'platform.subscriptions.view' },
];

const SYSTEM_ITEMS: NavItem[] = [
  { label: 'Roles & Permissions', to: '/permissions', icon: LuShieldCheck, permission: 'roles.manage' },
  { label: 'System Rules', to: '/rules', icon: LuSlidersHorizontal, permission: 'platform.dashboard.view' },
  { label: 'Audit Logs', to: '/audit', icon: LuFileText, permission: 'audit.view' },
  { label: 'Reports / Exports', to: '/reports', icon: LuFileChartColumn, permission: 'platform.analytics.view' },
];

function getInitials(name: string | undefined, email: string | undefined): string {
  const source = (name || email || 'PA').trim();
  const parts = source.split(/\s+/);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export function AdminLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { user } = useAuth();
  const { can } = usePermissions();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const [logout] = useLogoutMutation();

  const visibleManagement = MANAGEMENT_ITEMS.filter((item) => can(item.permission, 'platform'));
  const visibleSystem = SYSTEM_ITEMS.filter((item) => can(item.permission, 'platform'));

  const handleLogout = async () => {
    try {
      await logout().unwrap();
    } finally {
      dispatch(clearSession());
      navigate('/login');
    }
  };

  const renderSidebarLink = (item: NavItem) => {
    const Icon = item.icon;
    return (
      <NavLink
        key={item.to}
        to={item.to}
        onClick={() => setSidebarOpen(false)}
        className={({ isActive }) =>
          `flex items-center justify-between rounded-lg px-3.5 py-2.5 text-sm font-medium transition-colors ${
            isActive
              ? 'bg-card text-primary shadow-sm'
              : 'text-primary-foreground/90 hover:bg-primary-foreground/15 hover:text-primary-foreground'
          }`
        }
      >
        <span className="flex items-center gap-3">
          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span className="truncate">{item.label}</span>
        </span>
        {item.hasDropdown && <LuChevronDown className="h-3.5 w-3.5 opacity-75" aria-hidden="true" />}
      </NavLink>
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

      {/* Solid royal blue sidebar matching Platform Admin reference UI */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 shrink-0 flex-col bg-primary text-primary-foreground transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-6 pb-5 pt-7">
          <Link to="/" className="flex flex-col">
            <span className="text-xl font-bold tracking-tight text-primary-foreground">DBMS</span>
            <span className="text-[11px] font-medium text-primary-foreground/75">
              Fast. Secure. Reliable.
            </span>
            <span className="mt-2 text-xs font-semibold text-primary-foreground/85">
              Admin Panel v1.0
            </span>
          </Link>
          <button
            type="button"
            className="rounded-md p-1 text-primary-foreground/80 hover:bg-primary-foreground/15 lg:hidden"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation menu"
          >
            <LuX className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <nav
          className="flex-1 space-y-5 overflow-y-auto px-4 pb-4"
          aria-label="Platform administrator navigation"
        >
          {can('platform.dashboard.view', 'platform') && (
            <NavLink
              to="/"
              end
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-semibold transition-colors ${
                  isActive
                    ? 'bg-card text-primary shadow-sm'
                    : 'text-primary-foreground/90 hover:bg-primary-foreground/15 hover:text-primary-foreground'
                }`
              }
            >
              <LuLayoutGrid className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>Overview</span>
            </NavLink>
          )}

          {visibleManagement.length > 0 && (
            <div className="space-y-1">
              <p className="px-3.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-primary-foreground/65">
                Management
              </p>
              {visibleManagement.map(renderSidebarLink)}
            </div>
          )}

          {visibleSystem.length > 0 && (
            <div className="space-y-1">
              <p className="px-3.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-primary-foreground/65">
                System
              </p>
              {visibleSystem.map(renderSidebarLink)}
            </div>
          )}
        </nav>

        <div className="border-t border-primary-foreground/15 px-4 py-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary-foreground/20 text-xs font-semibold text-primary-foreground">
                {getInitials(user?.full_name, user?.email)}
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-primary-foreground">
                  {user?.full_name || user?.email || 'Administrator'}
                </p>
                <p className="truncate text-[11px] text-primary-foreground/70">
                  Platform Console
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              aria-label="Sign out"
              title="Sign out"
              className="rounded-lg p-2 text-primary-foreground/80 transition-colors hover:bg-primary-foreground/15 hover:text-primary-foreground"
            >
              <LuLogOut className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-border bg-card px-4 lg:hidden">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-md p-2 text-foreground hover:bg-accent"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
            >
              <LuMenu className="h-5 w-5" aria-hidden="true" />
            </button>
            <span className="text-sm font-semibold text-primary">DBMS Admin</span>
          </div>
          <ThemeToggle />
        </header>

        <main className="flex-1 bg-background p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
