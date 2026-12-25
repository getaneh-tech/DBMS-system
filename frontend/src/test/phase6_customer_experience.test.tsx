import { combineReducers, configureStore } from '@reduxjs/toolkit';
import { render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { baseApi } from '@/api/baseApi';
import authReducer from '@/store/authSlice';
import { WishlistPage } from '@/pages/customer/WishlistPage';
import { CustomerReturnsPage } from '@/pages/customer/CustomerReturnsPage';
import { CustomerComplaintsPage } from '@/pages/customer/CustomerComplaintsPage';
import { CustomerNotificationsPage } from '@/pages/customer/CustomerNotificationsPage';

vi.mock('@/api/engagementApi', async () => {
  const actual = await vi.importActual<typeof import('@/api/engagementApi')>(
    '@/api/engagementApi',
  );
  return {
    ...actual,
    useGetMyFavoritesQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'fav-1',
            product: 'prod-1',
            product_name: 'Ethiopian Leather Bag',
            product_slug: 'leather-bag',
            effective_price: '1500.00',
            currency: 'ETB',
            is_available: true,
            business_name: 'Addis Leather',
            created_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetMyReturnsQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'ret-1',
            reference_number: 'RET-20261224-ABC123',
            customer_email: 'selam@example.et',
            tenant: 't-1',
            seller_order: 'so-1',
            seller_order_number: 'ORD-1-1',
            business_name: 'Addis Leather',
            order_item: 'oi-1',
            product_name: 'Ethiopian Leather Bag',
            quantity: 1,
            reason: 'damaged',
            description: 'Scratched',
            status: 'refund_pending',
            seller_notes: '',
            inventory_restored: true,
            refund: {
              id: 'rfd-1',
              reference_number: 'RFD-20261224-XYZ789',
              return_request: 'ret-1',
              return_reference: 'RET-20261224-ABC123',
              order: 'ord-1',
              payment: null,
              customer_email: 'selam@example.et',
              amount: '1500.00',
              currency: 'ETB',
              status: 'pending',
              provider_reference: '',
              notes: '',
              processed_at: null,
              created_at: '2026-12-24T10:00:00Z',
            },
            reviewed_at: null,
            received_at: null,
            created_at: '2026-12-24T10:00:00Z',
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetMyComplaintsQuery: () => ({
      isLoading: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'cmp-1',
            reference_number: 'CMP-20261224-DEF456',
            customer_email: 'selam@example.et',
            tenant: 't-1',
            tenant_name: 'Addis Leather',
            seller_order: null,
            seller_order_number: null,
            category: 'delivery_issue',
            subject: 'Late Courier',
            description: 'Delayed 2 days',
            status: 'open',
            seller_response: '',
            resolution_notes: '',
            resolved_at: null,
            created_at: '2026-12-24T10:00:00Z',
            updated_at: '2026-12-24T10:00:00Z',
          },
        ],
      },
    }),
    useGetMyNotificationsQuery: () => ({
      isLoading: false,
      isError: false,
      data: {
        success: true,
        message: 'ok',
        data: [
          {
            id: 'n-1',
            notification_type: 'return_updated',
            title: 'Return RET-20261224-ABC123 approved',
            body: 'Your return request was approved.',
            reference_type: 'return_request',
            reference_id: 'ret-1',
            is_read: false,
            created_at: '2026-12-24T10:00:00Z',
          },
        ],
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
    useGetMyOrdersQuery: () => ({ data: { success: true, message: 'ok', data: [] } }),
  };
});

const rootReducer = combineReducers({
  auth: authReducer,
  [baseApi.reducerPath]: baseApi.reducer,
});

function renderCustomerPage(ui: React.ReactElement) {
  const store = configureStore({
    reducer: rootReducer,
    preloadedState: {
      auth: {
        user: {
          id: 'u-1',
          email: 'selam@example.et',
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
        platformPermissions: [],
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

describe('Phase 6 Customer Experience UI', () => {
  it('renders saved favorites list with product price and Remove action', () => {
    renderCustomerPage(<WishlistPage />);
    expect(screen.getByText('Ethiopian Leather Bag')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Remove/i })).toBeInTheDocument();
  });

  it('renders customer return requests and pending refund details', () => {
    renderCustomerPage(<CustomerReturnsPage />);
    expect(screen.getByText('RET-20261224-ABC123')).toBeInTheDocument();
    expect(screen.getByText(/RFD-20261224-XYZ789/)).toBeInTheDocument();
  });

  it('renders customer complaints list and submission form', () => {
    renderCustomerPage(<CustomerComplaintsPage />);
    expect(screen.getByText('CMP-20261224-DEF456')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Submit Complaint/i })).toBeInTheDocument();
  });

  it('renders customer notifications and Mark Read action', () => {
    renderCustomerPage(<CustomerNotificationsPage />);
    expect(screen.getByText('Return RET-20261224-ABC123 approved')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Mark Read' })).toBeInTheDocument();
  });
});
