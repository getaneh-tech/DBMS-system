import { combineReducers, configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { baseApi } from '@/api/baseApi';
import authReducer from '@/store/authSlice';
import { AdminCommissionsPage } from '@/pages/admin/AdminCommissionsPage';
import { AdminSubscriptionsPage } from '@/pages/admin/AdminSubscriptionsPage';
import { BusinessBillingPage } from '@/pages/business/BusinessBillingPage';

vi.mock('@/api/phase1Api', async () => {
  const actual = await vi.importActual<typeof import('@/api/phase1Api')>('@/api/phase1Api');
  return {
    ...actual,
    useListTenantsQuery: () => ({
      data: {
        success: true,
        message: 'ok',
        data: { count: 1, next: null, previous: null, results: [{ id: 't-1', name: 'Addis Mart' }] },
      },
    }),
  };
});

vi.mock('@/api/platformApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/platformApi')>('@/api/platformApi');
  return {
    ...actual,
    useGetCommissionRulesQuery: () => ({
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'cr-1',
            name: 'Standard 10%',
            category: null,
            category_name: null,
            rate_percent: '10.00',
            is_active: true,
            effective_from: '2026-12-24T10:00:00Z',
            created_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetCommissionRecordsQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'crec-1',
            seller_order: 'so-1',
            seller_order_number: 'ORD-P7-1-1',
            tenant: 't-1',
            tenant_name: 'Addis Mart',
            commission_rule: 'cr-1',
            applied_rate_percent: '10.00',
            gross_amount: '2000.00',
            commission_amount: '200.00',
            seller_net_amount: '1800.00',
            currency: 'ETB',
            status: 'earned',
            reversed_reason: '',
            settled_at: null,
            created_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetSubscriptionPlansQuery: () => ({
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'plan-1',
            name: 'Growth',
            code: 'growth',
            description: 'For growing businesses',
            monthly_price: '999.00',
            currency: 'ETB',
            trial_days: 14,
            max_products: 250,
            max_branches: 3,
            max_employees: 15,
            is_active: true,
            created_at: '2026-12-24T10:00:00Z',
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetBusinessSubscriptionsQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'sub-1',
            tenant: 't-1',
            tenant_name: 'Addis Mart',
            plan: 'plan-1',
            plan_name: 'Growth',
            plan_code: 'growth',
            monthly_price: '999.00',
            max_products: 250,
            max_branches: 3,
            max_employees: 15,
            status: 'active',
            started_at: '2026-12-24T10:00:00Z',
            trial_ends_at: null,
            current_period_end: null,
            cancelled_at: null,
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetMyTenantSubscriptionQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          id: 'sub-1',
          tenant: 't-1',
          tenant_name: 'Addis Mart',
          plan: 'plan-1',
          plan_name: 'Growth',
          plan_code: 'growth',
          monthly_price: '999.00',
          max_products: 250,
          max_branches: 3,
          max_employees: 15,
          status: 'active',
          started_at: '2026-12-24T10:00:00Z',
          trial_ends_at: null,
          current_period_end: null,
          cancelled_at: null,
          updated_at: '2026-12-24T10:00:00Z',
        },
      },
    }),
  };
});

const rootReducer = combineReducers({
  auth: authReducer,
  [baseApi.reducerPath]: baseApi.reducer,
});

function renderWithPerms(ui: React.ReactElement, platformPermissions: string[] = []) {
  const store = configureStore({
    reducer: rootReducer,
    preloadedState: {
      auth: {
        user: {
          id: 'u-1',
          email: 'admin@dbms.et',
          first_name: 'Admin',
          last_name: 'User',
          full_name: 'Admin User',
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
        activeTenantId: 't-1',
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

describe('Phase 7 Platform Administration Completion UI', () => {
  it('renders commission rules and Settle action for authorized admins', () => {
    renderWithPerms(<AdminCommissionsPage />, [
      'platform.commissions.view',
      'platform.commissions.manage',
    ]);
    expect(screen.getByText('Standard 10%')).toBeInTheDocument();
    expect(screen.getByText('ORD-P7-1-1')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Settle' })).toBeInTheDocument();
  });

  it('renders subscription plans and tenant assignments', () => {
    renderWithPerms(<AdminSubscriptionsPage />, [
      'platform.subscriptions.view',
      'platform.subscriptions.manage',
    ]);
    expect(screen.getAllByText('Addis Mart').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole('button', { name: 'Create Plan' })).toBeInTheDocument();
  });

  it('renders Business Workspace Billing & Subscription view', () => {
    renderWithPerms(<BusinessBillingPage />, []);
    expect(screen.getByText('Billing & Subscription')).toBeInTheDocument();
    expect(screen.getAllByText('Growth').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText(/250 products/).length).toBeGreaterThanOrEqual(1);
  });
});
