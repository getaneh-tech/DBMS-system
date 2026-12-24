import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { baseApi } from '@/api/baseApi';
import { BusinessProductsPage } from '@/pages/business/BusinessProductsPage';
import { CartPage } from '@/pages/customer/CartPage';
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

function patchRequestForJsdom() {
  const OrigRequest = globalThis.Request;
  const PatchedRequest = class extends OrigRequest {
    constructor(input: RequestInfo | URL, init?: RequestInit) {
      const resolved =
        typeof input === 'string' && input.startsWith('/') ? `http://localhost${input}` : input;
      if (init && 'signal' in init) {
        const rest = { ...init };
        delete rest.signal;
        super(resolved, rest);
        return;
      }
      super(resolved, init);
    }
  };
  vi.stubGlobal('Request', PatchedRequest);
}

describe('Phase 3 Marketplace, Cart & Business Products UI', () => {
  it('renders empty state when marketplace has no published products', async () => {
    patchRequestForJsdom();
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes('/categories/')) {
        return new Response(
          JSON.stringify({
            success: true,
            message: 'ok',
            data: { count: 1, next: null, previous: null, page: 1, page_size: 100, total_pages: 1, results: [{ id: 'c1', name: 'Electronics', slug: 'electronics', parent: null, parent_name: '', description: '', image_url: null, sort_order: 1, is_active: true, is_visible: true, created_at: '', updated_at: '' }] },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response(
        JSON.stringify({
          success: true,
          message: 'ok',
          data: { count: 0, next: null, previous: null, page: 1, page_size: 20, total_pages: 0, results: [] },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const store = createStore();
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/']}>
          <CustomerHomePage />
        </MemoryRouter>
      </Provider>,
    );

    await waitFor(() => {
      expect(screen.getByText(/no products available yet/i)).toBeInTheDocument();
    });

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });

  it('renders multi-vendor shopping cart totals from API', async () => {
    patchRequestForJsdom();
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async () => {
      return new Response(
        JSON.stringify({
          success: true,
          message: 'ok',
          data: {
            id: 'cart-1',
            currency: 'ETB',
            total_items: 2,
            subtotal: '2500.00',
            has_unavailable_items: false,
            vendor_groups: [
              {
                business_id: 'b1',
                business_name: 'EthioGadgets',
                tenant_id: 't1',
                subtotal: '2500.00',
                items: [
                  {
                    id: 'item-1',
                    product_id: 'p1',
                    product_name: 'Bluetooth Speaker',
                    product_slug: 'bluetooth-speaker',
                    image_url: null,
                    unit_price: '1250.00',
                    regular_price: '1250.00',
                    currency: 'ETB',
                    quantity: 2,
                    line_subtotal: '2500.00',
                    stock_quantity: 5,
                    is_tracked: true,
                    is_available: true,
                    unavailable_reason: '',
                  },
                ],
              },
            ],
          },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const store = createStore();
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/cart']}>
          <Routes>
            <Route path="/cart" element={<CartPage />} />
          </Routes>
        </MemoryRouter>
      </Provider>,
    );

    await waitFor(() => {
      expect(screen.getByText('EthioGadgets')).toBeInTheDocument();
      expect(screen.getByText('Bluetooth Speaker')).toBeInTheDocument();
      expect(screen.getByText('Shopping Cart (2 items)')).toBeInTheDocument();
    });

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });

  it('hides Add Product button when user lacks products.create permission', async () => {
    patchRequestForJsdom();
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async () => {
      return new Response(
        JSON.stringify({
          success: true,
          message: 'ok',
          data: { count: 0, next: null, previous: null, page: 1, page_size: 50, total_pages: 0, results: [] },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const store = createStore({
      isAuthenticated: true,
      activeTenantId: 't1',
      tenantPermissions: ['products.view'],
    });

    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/products']}>
          <BusinessProductsPage />
        </MemoryRouter>
      </Provider>,
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /^products$/i })).toBeInTheDocument();
    });
    expect(screen.queryByRole('button', { name: /add product/i })).not.toBeInTheDocument();

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });
});
