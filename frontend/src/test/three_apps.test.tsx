import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { baseApi } from '@/api/baseApi';
import { AdminLayout } from '@/layouts/admin/AdminLayout';
import { BusinessLayout } from '@/layouts/business/BusinessLayout';
import { CustomerLayout } from '@/layouts/customer/CustomerLayout';
import { CustomerHomePage } from '@/pages/customer/CustomerHomePage';
import authReducer, { type AuthState } from '@/store/authSlice';
import themeReducer from '@/store/themeSlice';

function createStore(authOverride?: Partial<AuthState>) {
  return configureStore({
    reducer: {
      auth: authReducer,
      theme: themeReducer,
      [baseApi.reducerPath]: baseApi.reducer,
    },
    preloadedState: {
      auth: {
        user: null,
        memberships: [],
        platformPermissions: [],
        tenantPermissions: [],
        activeTenantId: null,
        isInitialized: true,
        isAuthenticated: false,
        ...authOverride,
      },
    },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(baseApi.middleware),
  });
}

describe('Three Distinct Application Interfaces', () => {
  it('renders Platform Admin solid-sidebar console with PBAC sections', () => {
    const store = createStore({
      isAuthenticated: true,
      platformPermissions: ['platform.dashboard.view', 'users.view', 'businesses.review', 'audit.view'],
    });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route path="/" element={<AdminLayout />}>
              <Route index element={<div>Admin Body</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByText(/admin panel v1\.0/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /overview/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /businesses/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /audit logs/i })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /browse categories/i })).not.toBeInTheDocument();
  });

  it('renders Business Workspace grouped white-sidebar shell', () => {
    const store = createStore({
      isAuthenticated: true,
      memberships: [
        {
          id: 'm1',
          status: 'active',
          created_at: '',
          updated_at: '',
          tenant: { id: 't1', name: 'Addis Mart', slug: 'addis-mart', status: 'active', created_at: '', updated_at: '' },
        },
      ],
      activeTenantId: 't1',
      tenantPermissions: ['business.dashboard.view', 'business.profile.view', 'employees.view', 'branches.view', 'tenants.manage', 'orders.view'],
    });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route path="/" element={<BusinessLayout />}>
              <Route index element={<div>Business Body</div>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByText('Addis Mart')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /^dashboard$/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /sales & orders/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /user & roles/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /branches/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /business profile/i })).toBeInTheDocument();
    expect(screen.queryByText(/admin panel/i)).not.toBeInTheDocument();
  });

  it('renders Public Marketplace storefront header, categories, and hero', () => {
    const store = createStore({ isAuthenticated: false });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route path="/" element={<CustomerLayout />}>
              <Route index element={<CustomerHomePage />} />
            </Route>
          </Routes>
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByRole('link', { name: /browse categories/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /discover\. shop\. enjoy\./i })).toBeInTheDocument();
    expect(screen.getByText(/marketplace products/i)).toBeInTheDocument();
    expect(screen.queryByText(/admin panel/i)).not.toBeInTheDocument();
  });
});
