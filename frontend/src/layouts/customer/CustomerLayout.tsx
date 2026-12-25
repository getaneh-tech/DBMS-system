import { useState, type FormEvent } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LuBell,
  LuHeart,
  LuLogOut,
  LuMenu,
  LuSearch,
  LuShoppingCart,
  LuStore,
  LuUser,
} from 'react-icons/lu';
import { useLogoutMutation } from '@/api/authApi';
import { useGetCartQuery } from '@/api/marketplaceApi';
import { ThemeToggle } from '@/components/common/ThemeToggle';
import { APP_URLS } from '@/config/appUrls';
import { useAppDispatch } from '@/hooks/storeHooks';
import { useAuth } from '@/hooks/useAuth';
import { clearSession } from '@/store/authSlice';

const NAV_LINKS = [
  { label: 'Home', to: '/' },
  { label: 'Shop', to: '/shop' },
  { label: 'Deals', to: '/deals' },
  { label: 'New Arrivals', to: '/new-arrivals' },
  { label: 'Best Sellers', to: '/best-sellers' },
  { label: 'Track Order', to: '/track-order' },
  { label: 'Returns', to: '/returns' },
  { label: 'Complaints', to: '/complaints' },
  { label: 'Contact Us', to: '/contact' },
];

export function CustomerLayout() {
  const [searchInput, setSearchInput] = useState('');
  const { isAuthenticated, user } = useAuth();
  const { data: cartRes } = useGetCartQuery();
  const dispatch = useAppDispatch();
  const navigate = useNavigate();
  const [logout] = useLogoutMutation();

  const cartCount = cartRes?.data.total_items ?? 0;

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    const q = searchInput.trim();
    navigate(q ? `/?search=${encodeURIComponent(q)}` : '/');
  };

  const handleLogout = async () => {
    try {
      await logout().unwrap();
    } finally {
      dispatch(clearSession());
      navigate('/login');
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      {/* Main white top header matching Public Marketplace reference UI */}
      <header className="sticky top-0 z-20 border-b border-border bg-card">
        <div className="mx-auto flex h-[72px] max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <Link to="/" className="flex shrink-0 items-center gap-2">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
              <LuStore className="h-5 w-5" aria-hidden="true" />
            </span>
            <span className="text-xl font-extrabold tracking-tight text-primary">DBMS</span>
          </Link>

          <form onSubmit={handleSearch} className="hidden max-w-xl flex-1 md:block">
            <div className="relative">
              <input
                type="search"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search for products..."
                aria-label="Search marketplace products"
                className="h-10 w-full rounded-lg border border-input bg-background pl-4 pr-10 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
              <button
                type="submit"
                aria-label="Submit search"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-primary"
              >
                <LuSearch className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </form>

          <div className="flex items-center gap-3 sm:gap-5">
            <ThemeToggle />

            {isAuthenticated ? (
              <div className="flex items-center gap-3">
                <Link
                  to="/account"
                  className="hidden flex-col items-center text-[11px] font-medium text-foreground hover:text-primary sm:flex"
                >
                  <LuUser className="h-5 w-5 text-primary" aria-hidden="true" />
                  <span className="max-w-[80px] truncate">{user?.first_name || 'Account'}</span>
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  aria-label="Sign out"
                  className="inline-flex flex-col items-center text-[11px] font-medium text-muted-foreground hover:text-foreground"
                >
                  <LuLogOut className="h-5 w-5" aria-hidden="true" />
                  <span className="hidden sm:inline">Sign out</span>
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="inline-flex flex-col items-center text-[11px] font-medium text-foreground hover:text-primary"
              >
                <LuUser className="h-5 w-5" aria-hidden="true" />
                <span>Account</span>
              </Link>
            )}

            <Link
              to="/notifications"
              className="hidden flex-col items-center text-[11px] font-medium text-foreground hover:text-primary sm:inline-flex"
            >
              <LuBell className="h-5 w-5" aria-hidden="true" />
              <span>Alerts</span>
            </Link>

            <Link
              to="/wishlist"
              className="hidden flex-col items-center text-[11px] font-medium text-foreground hover:text-primary sm:inline-flex"
            >
              <LuHeart className="h-5 w-5" aria-hidden="true" />
              <span>Wishlist</span>
            </Link>

            <Link
              to="/cart"
              className="relative inline-flex flex-col items-center text-[11px] font-medium text-foreground hover:text-primary"
            >
              <LuShoppingCart className="h-5 w-5" aria-hidden="true" />
              <span className="absolute -right-1.5 -top-1.5 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-primary px-1 text-[10px] font-bold text-primary-foreground">
                {cartCount}
              </span>
              <span>Cart</span>
            </Link>
          </div>
        </div>

        {/* Secondary navigation bar with Browse Categories pill */}
        <div className="border-t border-border bg-card">
          <div className="mx-auto flex max-w-7xl items-center gap-4 overflow-x-auto px-4 sm:px-6">
            <Link
              to="/shop"
              className="flex h-11 w-56 shrink-0 items-center gap-2.5 rounded-t-lg bg-primary px-4 text-sm font-semibold text-primary-foreground"
            >
              <LuMenu className="h-4 w-4" aria-hidden="true" />
              <span>Browse Categories</span>
            </Link>

            <nav
              className="flex items-center gap-5 whitespace-nowrap"
              aria-label="Marketplace primary navigation"
            >
              {NAV_LINKS.map((link) => (
                <NavLink
                  key={link.to}
                  to={link.to}
                  end={link.to === '/'}
                  className={({ isActive }) =>
                    `inline-flex h-11 items-center border-b-2 text-sm font-medium transition-colors ${
                      isActive
                        ? 'border-primary text-primary'
                        : 'border-transparent text-foreground/80 hover:text-primary'
                    }`
                  }
                >
                  {link.label}
                </NavLink>
              ))}
            </nav>
            <a
              href={`${APP_URLS.business}/register-business`}
              className="ml-auto hidden shrink-0 text-xs font-semibold text-primary hover:underline lg:inline-flex"
            >
              Sell on DBMS
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        <Outlet />
      </main>

      <footer className="border-t border-border bg-card py-6 text-center text-xs text-muted-foreground">
        Digital Business Management System (DBMS) — Public Marketplace · Ethiopia
      </footer>
    </div>
  );
}
