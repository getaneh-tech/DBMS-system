import { combineReducers, configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { baseApi } from '@/api/baseApi';
import authReducer from '@/store/authSlice';
import { BusinessPOSPage } from '@/pages/business/BusinessPOSPage';
import { BusinessSuppliersPage } from '@/pages/business/BusinessSuppliersPage';
import { BusinessExpensesPage } from '@/pages/business/BusinessExpensesPage';
import { BusinessReportsPage } from '@/pages/business/BusinessReportsPage';

vi.mock('@/api/marketplaceApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/marketplaceApi')>('@/api/marketplaceApi');
  return {
    ...actual,
    useListTenantProductsQuery: () => ({
      data: {
        success: true,
        message: 'ok',
        data: {
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'p-1',
              name: 'Ethiopian Honey 500g',
              sku: 'HNY-500',
              effective_price: '400.00',
              stock_quantity: 10,
            },
          ],
        },
      },
    }),
  };
});

vi.mock('@/api/operationsApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/operationsApi')>('@/api/operationsApi');
  return {
    ...actual,
    useGetPOSSessionsQuery: () => ({
      data: { success: true, message: 'ok', data: [] },
    }),
    useGetPOSSalesQuery: () => ({
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'sale-1',
            receipt_number: 'POS-20261224-AAA111',
            cashier_email: 'cashier@example.et',
            tender_method: 'cash',
            total_amount: '460.00',
            created_at: '2026-12-24T12:00:00Z',
          },
        ],
      },
    }),
    useGetSuppliersQuery: () => ({
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'sup-1',
            name: 'Tigray Honey Co',
            contact_person: 'Abebe',
            phone_number: '+251911778899',
            payment_terms: 'Net 30',
          },
        ],
      },
    }),
    useGetPurchaseOrdersQuery: () => ({
      data: { success: true, message: 'ok', data: [] },
    }),
    useGetExpenseCategoriesQuery: () => ({
      data: { success: true, message: 'ok', data: [] },
    }),
    useGetExpensesQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'exp-1',
            title: 'Shop Rent',
            amount: '5000.00',
            currency: 'ETB',
            expense_date: '2026-12-24',
            category_name: 'Rent',
            payee: 'Landlord',
          },
        ],
      },
    }),
    useGetBusinessFinancialReportQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          currency: 'ETB',
          disclaimer: 'Operational management summary.',
          period: { start_date: null, end_date: null },
          summary: {
            pos_sales_count: 1,
            online_paid_orders_count: 1,
            online_pending_orders_count: 0,
            online_cancelled_orders_count: 0,
            pos_net_sales_revenue: '400.00',
            pos_discounts: '0.00',
            pos_tax_collected: '60.00',
            pos_total_collected: '460.00',
            online_paid_revenue: '1000.00',
            online_pending_payment_revenue: '0.00',
            total_recognized_sales_revenue: '1400.00',
            operating_expenses_total: '5000.00',
            operating_surplus_before_cogs: '-3600.00',
            inventory_purchases_ordered_total: '1000.00',
            inventory_purchases_received_value: '1000.00',
            supplier_payments_total: '1000.00',
            unpaid_purchase_order_commitments: '0.00',
            inventory_units_on_hand: 8,
            inventory_units_reserved: 0,
            low_stock_items: 0,
            cogs: null,
            gross_profit: null,
            net_profit: null,
            cogs_status: 'unavailable',
            cogs_note: 'COGS unavailable until per-sale cost valuation is enabled.',
          },
          expenses_by_category: [{ category: 'Rent', total: '5000.00' }],
          top_selling_products: [
            {
              product_id: 'p-1',
              product_name: 'Ethiopian Honey 500g',
              quantity_sold: 2,
              revenue: '800.00',
            },
          ],
        },
      },
    }),
  };
});

const rootReducer = combineReducers({
  auth: authReducer,
  [baseApi.reducerPath]: baseApi.reducer,
});

function renderBusinessPage(ui: React.ReactElement, tenantPermissions: string[]) {
  const store = configureStore({
    reducer: rootReducer,
    preloadedState: {
      auth: {
        user: {
          id: 'u-1',
          email: 'owner@example.et',
          first_name: 'Owner',
          last_name: 'User',
          full_name: 'Owner User',
          phone_number: '+251911000111',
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
        platformPermissions: [],
        tenantPermissions,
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

describe('Phase 5 Business Operations UI', () => {
  it('renders POS product lookup and recent sales receipt', () => {
    renderBusinessPage(<BusinessPOSPage />, ['pos.view', 'pos.sell', 'pos.manage_sessions']);
    expect(screen.getByText('Point of Sale (POS)')).toBeInTheDocument();
    expect(screen.getByText('Ethiopian Honey 500g')).toBeInTheDocument();
    expect(screen.getByText('POS-20261224-AAA111')).toBeInTheDocument();
  });

  it('renders suppliers directory and hides Add Supplier when lacking suppliers.manage', () => {
    renderBusinessPage(<BusinessSuppliersPage />, ['suppliers.view', 'purchases.view']);
    expect(screen.getByText('Tigray Honey Co')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Add Supplier/i })).not.toBeInTheDocument();
  });

  it('renders expenses table and record form for authorized users', () => {
    renderBusinessPage(<BusinessExpensesPage />, ['expenses.view', 'expenses.manage']);
    expect(screen.getByText('Shop Rent')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Save Expense/i })).toBeInTheDocument();
  });

  it('renders financial report summary and top-selling products', () => {
    renderBusinessPage(<BusinessReportsPage />, ['reports.view']);
    expect(screen.getByText('ETB 1400.00')).toBeInTheDocument();
    expect(screen.getByText(/Unpaid PO Commitments: ETB 0\.00/)).toBeInTheDocument();
    expect(screen.getByText('Ethiopian Honey 500g')).toBeInTheDocument();
  });
});
