import { combineReducers, configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { baseApi } from '@/api/baseApi';
import authReducer from '@/store/authSlice';
import { CheckoutPage } from '@/pages/customer/CheckoutPage';
import { CustomerOrdersPage } from '@/pages/customer/CustomerOrdersPage';
import { BusinessOrdersPage } from '@/pages/business/BusinessOrdersPage';
import { AdminPaymentsPage } from '@/pages/admin/AdminPaymentsPage';

vi.mock('@/api/marketplaceApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/marketplaceApi')>('@/api/marketplaceApi');
  return {
    ...actual,
    useGetCartQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          id: 'cart-1',
          currency: 'ETB',
          total_items: 2,
          subtotal: '1500.00',
          has_unavailable_items: false,
          vendor_groups: [
            {
              tenant_id: 't-1',
              business_id: 'b-1',
              business_name: 'Addis Tech',
              subtotal: '1500.00',
              items: [
                {
                  id: 'ci-1',
                  product_id: 'p-1',
                  product_name: 'USB-C Hub',
                  product_slug: 'usb-c-hub',
                  unit_price: '750.00',
                  quantity: 2,
                  line_subtotal: '1500.00',
                  stock_quantity: 10,
                  is_available: true,
                },
              ],
            },
          ],
        },
      },
    }),
    useListCustomerAddressesQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: {
          count: 1,
          next: null,
          previous: null,
          results: [
            {
              id: 'addr-1',
              label: 'Home',
              recipient_name: 'Selam Tadesse',
              phone_number: '+251911000111',
              region: 'Addis Ababa',
              city: 'Addis Ababa',
              subcity: 'Bole',
              address_line: 'Bole Atlas',
              delivery_notes: '',
              is_default: true,
            },
          ],
        },
      },
    }),
  };
});

vi.mock('@/api/transactionsApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/transactionsApi')>(
    '@/api/transactionsApi',
  );
  return {
    ...actual,
    useGetPublicDeliveryOptionsQuery: () => ({
      data: { success: true, message: 'ok', data: [] },
    }),
    useGetMyOrdersQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'ord-1',
            order_number: 'ORD-20261224-ABC123',
            customer: 'u-1',
            customer_email: 'selam@example.com',
            status: 'processing',
            payment_status: 'paid',
            currency: 'ETB',
            subtotal_amount: '1500.00',
            delivery_fee_total: '50.00',
            total_amount: '1550.00',
            shipping_snapshot: {
              recipient_name: 'Selam',
              phone_number: '+251911000111',
              city: 'Addis Ababa',
              address_line: 'Bole',
            },
            notes: '',
            seller_orders: [],
            created_at: '2026-12-24T10:00:00Z',
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetBusinessOrdersQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'so-1',
            order: 'ord-1',
            parent_order_number: 'ORD-20261224-ABC123',
            parent_payment_status: 'pending',
            order_number: 'ORD-20261224-ABC123-1',
            tenant: 't-1',
            business: 'b-1',
            business_name: 'Addis Tech',
            branch: null,
            customer_email: 'selam@example.com',
            shipping_snapshot: {
              recipient_name: 'Selam',
              phone_number: '+251911000111',
              city: 'Addis Ababa',
              address_line: 'Bole',
            },
            status: 'pending_payment',
            fulfillment_type: 'seller_delivery',
            subtotal_amount: '1500.00',
            delivery_fee: '50.00',
            total_amount: '1550.00',
            cancellation_reason: '',
            cancelled_at: null,
            items: [
              {
                id: 'oi-1',
                product: 'p-1',
                product_name: 'USB-C Hub',
                product_sku: 'HUB-1',
                unit_price: '750.00',
                quantity: 2,
                line_subtotal: '1500.00',
              },
            ],
            status_history: [],
            shipment: null,
            created_at: '2026-12-24T10:00:00Z',
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetBusinessDeliveryOptionsQuery: () => ({
      data: { success: true, message: 'ok', data: [] },
    }),
    useGetPlatformPaymentsQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'pay-1',
            order: 'ord-1',
            order_number: 'ORD-20261224-ABC123',
            customer: 'u-1',
            customer_email: 'selam@example.com',
            provider: 'cash_on_delivery',
            amount: '1550.00',
            currency: 'ETB',
            status: 'pending',
            provider_reference: 'COD-12345678',
            instructions: 'Pay on delivery',
            failure_reason: '',
            paid_at: null,
            created_at: '2026-12-24T10:00:00Z',
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
  };
});

const rootReducer = combineReducers({
  auth: authReducer,
  [baseApi.reducerPath]: baseApi.reducer,
});

function makeAuthStore(platformPermissions: string[] = [], tenantPermissions: string[] = []) {
  return configureStore({
    reducer: rootReducer,
    preloadedState: {
      auth: {
        user: {
          id: 'u-1',
          email: 'selam@example.com',
          first_name: 'Selam',
          last_name: 'Tadesse',
          full_name: 'Selam Tadesse',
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
        platformPermissions,
        tenantPermissions,
        activeTenantId: 't-1',
        isInitialized: true,
        isAuthenticated: true,
      },
    },
    middleware: (getDefault) => getDefault().concat(baseApi.middleware),
  });
}

function renderWithStore(
  ui: React.ReactElement,
  platformPermissions: string[] = [],
  tenantPermissions: string[] = [],
) {
  const store = makeAuthStore(platformPermissions, tenantPermissions);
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

describe('Phase 4 Transactions UI', () => {
  it('renders checkout summary with saved address and vendor group', () => {
    renderWithStore(<CheckoutPage />, ['orders.create']);
    expect(screen.getByText('Checkout')).toBeInTheDocument();
    expect(screen.getByText(/Selam Tadesse/)).toBeInTheDocument();
    expect(screen.getByText('Addis Tech')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Place Order/i })).toBeEnabled();
  });

  it('renders customer orders list', () => {
    renderWithStore(<CustomerOrdersPage />, ['orders.view_own']);
    expect(screen.getByText('ORD-20261224-ABC123')).toBeInTheDocument();
    expect(screen.getByText('ETB 1550.00')).toBeInTheDocument();
  });

  it('renders business orders and respects orders.manage permission visibility', () => {
    const { rerender } = renderWithStore(<BusinessOrdersPage />, [], ['orders.view']);
    expect(screen.getByText('ORD-20261224-ABC123-1')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Confirm Order' })).not.toBeInTheDocument();

    rerender(
      <Provider store={makeAuthStore([], ['orders.view', 'orders.manage'])}>
        <MemoryRouter>
          <BusinessOrdersPage />
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByRole('button', { name: 'Confirm Order' })).toBeInTheDocument();
  });

  it('renders platform payments oversight with Confirm Settlement button for authorized admins', () => {
    renderWithStore(<AdminPaymentsPage />, ['payments.view', 'payments.manage'], []);
    expect(screen.getByText('COD-12345678')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Confirm Settlement' })).toBeInTheDocument();
  });
});
