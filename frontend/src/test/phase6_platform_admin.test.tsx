import { combineReducers, configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { baseApi } from '@/api/baseApi';
import authReducer from '@/store/authSlice';
import { AdminUsersPage } from '@/pages/admin/AdminUsersPage';
import { AdminSettingsPage } from '@/pages/admin/AdminSettingsPage';
import { AdminDisputesPage } from '@/pages/admin/AdminDisputesPage';
import { AdminReportsPage } from '@/pages/admin/AdminReportsPage';

vi.mock('@/api/phase1Api', async () => {
  const actual = await vi.importActual<typeof import('@/api/phase1Api')>('@/api/phase1Api');
  return {
    ...actual,
    useListUsersQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'u-2',
              email: 'merchant@example.et',
              first_name: 'Dawit',
              last_name: 'Bekele',
              full_name: 'Dawit Bekele',
              phone_number: '+251911000222',
              account_status: 'active',
              is_email_verified: true,
              is_active: true,
              profile_image: null,
              profile_image_url: null,
              date_joined: '2026-12-01T00:00:00Z',
              last_login: null,
              created_at: '2026-12-01T00:00:00Z',
              updated_at: '2026-12-01T00:00:00Z',
            },
          ],
        },
      },
    }),
  };
});

vi.mock('@/api/platformApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/platformApi')>('@/api/platformApi');
  return {
    ...actual,
    useGetPlatformSettingsQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          id: 'set-1',
          platform_name: 'EthioDBMS',
          support_email: 'support@dbms.et',
          default_currency: 'ETB',
          default_country: 'ET',
          default_tax_rate_percent: '15.00',
          allow_customer_registrations: true,
          allow_business_registrations: true,
          maintenance_mode: false,
          updated_by_email: 'admin@dbms.et',
          updated_at: '2026-12-24T12:00:00Z',
        },
      },
    }),
    useGetPlatformDisputesQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'dsp-1',
            reference_number: 'DSP-20261224-ABC123',
            opened_by: 'u-3',
            opened_by_email: 'buyer@example.et',
            tenant: 't-1',
            tenant_name: 'Addis Mart',
            seller_order: null,
            seller_order_number: null,
            subject: 'Late delivery escalation',
            description: 'Order delayed 4 days.',
            status: 'open',
            resolution_notes: '',
            resolved_by_email: null,
            resolved_at: null,
            created_at: '2026-12-24T12:00:00Z',
            updated_at: '2026-12-24T12:00:00Z',
          },
        ],
      },
    }),
    useGetPlatformAnalyticsQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          currency: 'ETB',
          users: { total: 12, active: 11, suspended: 1 },
          businesses: {
            total_tenants: 4,
            active_tenants: 4,
            pending_verification: 1,
            approved: 3,
            suspended: 0,
          },
          marketplace: {
            published_products: 20,
            total_orders: 8,
            paid_orders: 6,
            paid_gmv: '9500.00',
            succeeded_payments_total: '9500.00',
          },
          governance: { open_disputes: 1, security_alerts_total: 2 },
        },
      },
    }),
  };
});

const rootReducer = combineReducers({
  auth: authReducer,
  [baseApi.reducerPath]: baseApi.reducer,
});

function renderAdminPage(ui: React.ReactElement, platformPermissions: string[]) {
  const store = configureStore({
    reducer: rootReducer,
    preloadedState: {
      auth: {
        user: {
          id: 'u-admin',
          email: 'admin@dbms.et',
          first_name: 'Platform',
          last_name: 'Admin',
          full_name: 'Platform Admin',
          phone_number: '+251911000001',
          account_status: 'active' as const,
          is_email_verified: true,
          is_active: true,
          profile_image: null,
          profile_image_url: null,
          date_joined: '2026-12-01T00:00:00Z',
          last_login: null,
          created_at: '2026-12-01T00:00:00Z',
          updated_at: '2026-12-01T00:00:00Z',
        },
        memberships: [],
        platformPermissions,
        tenantPermissions: [],
        activeTenantId: null,
        isInitialized: true,
        isAuthenticated: true,
      },
    },
    middleware: (getDefault) => getDefault().concat(baseApi.middleware),
  });

  return render(
    <Provider store={store}>
      <MemoryRouter initialEntries={['/']}>
        <Routes>
          <Route path="*" element={ui} />
        </Routes>
      </MemoryRouter>
    </Provider>,
  );
}

describe('Phase 6 Platform Administration UI', () => {
  it('renders users table and respects users.update permission', () => {
    renderAdminPage(<AdminUsersPage />, ['users.view']);
    expect(screen.getByText('merchant@example.et')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Suspend/i })).not.toBeInTheDocument();
  });

  it('renders platform settings with Save button for authorized admins', () => {
    renderAdminPage(<AdminSettingsPage />, ['platform.dashboard.view', 'platform.settings.manage']);
    expect(screen.getByDisplayValue('EthioDBMS')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Save Settings/i })).toBeInTheDocument();
  });

  it('renders disputes queue with Resolve/Dismiss actions', () => {
    renderAdminPage(<AdminDisputesPage />, ['platform.disputes.view', 'platform.disputes.manage']);
    expect(screen.getByText('DSP-20261224-ABC123')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Resolve' })).toBeInTheDocument();
  });

  it('renders platform analytics KPIs and CSV export link', () => {
    renderAdminPage(<AdminReportsPage />, ['platform.analytics.view']);
    expect(screen.getByText('ETB 9500.00')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Export CSV/i })).toBeInTheDocument();
  });
});
