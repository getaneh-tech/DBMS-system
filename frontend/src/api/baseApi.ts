import {
  createApi,
  fetchBaseQuery,
  type BaseQueryFn,
  type FetchArgs,
  type FetchBaseQueryError,
} from '@reduxjs/toolkit/query/react';
import { APP_URLS } from '@/config/appUrls';
import { getCsrfToken, setCsrfTokenCache } from '@/utils/csrf';
import type { ApiSuccessResponse } from '@/types/api';
import type { CsrfPayload } from '@/types/auth';

interface StateWithTenant {
  auth: {
    activeTenantId: string | null;
  };
}

const rawBaseQuery = fetchBaseQuery({
  baseUrl: APP_URLS.apiBaseUrl,
  credentials: 'include',
  prepareHeaders: (headers, { getState }) => {
    const csrfToken = getCsrfToken();
    if (csrfToken) {
      headers.set('X-CSRFToken', csrfToken);
    }
    const state = getState() as StateWithTenant;
    if (state.auth?.activeTenantId) {
      headers.set('X-Tenant-ID', state.auth.activeTenantId);
    }
    return headers;
  },
});

const csrfAwareBaseQuery: BaseQueryFn<string | FetchArgs, unknown, FetchBaseQueryError> = async (
  args,
  api,
  extraOptions,
) => {
  const method =
    typeof args === 'string' ? 'GET' : (args.method ?? 'GET').toUpperCase();

  // Ensure a CSRF token is fetched and cached before any state-changing request.
  if (method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS' && !getCsrfToken()) {
    const csrfResult = await rawBaseQuery({ url: '/auth/csrf/', method: 'GET' }, api, extraOptions);
    const payload = csrfResult.data as ApiSuccessResponse<CsrfPayload> | undefined;
    if (payload?.data?.csrf_token) {
      setCsrfTokenCache(payload.data.csrf_token);
    }
  }

  const result = await rawBaseQuery(args, api, extraOptions);
  const url = typeof args === 'string' ? args : args.url;
  if (url === '/auth/csrf/' && result.data) {
    const payload = result.data as ApiSuccessResponse<CsrfPayload>;
    if (payload?.data?.csrf_token) {
      setCsrfTokenCache(payload.data.csrf_token);
    }
  }
  return result;
};

export const baseApi = createApi({
  reducerPath: 'api',
  baseQuery: csrfAwareBaseQuery,
  tagTypes: [
    'Session',
    'Memberships',
    'Permissions',
    'Users',
    'Tenants',
    'AuditLogs',
    'BusinessCategories',
    'BusinessProfile',
    'BusinessDocuments',
    'BusinessHistory',
    'Branches',
    'AdminBusinesses',
    'Employees',
    'Invitations',
    'TenantRoles',
    'ProductCategories',
    'TenantProducts',
    'MarketplaceProducts',
    'AdminProducts',
    'CustomerProfile',
    'CustomerAddresses',
    'Cart',
    'CustomerOrders',
    'BusinessOrders',
    'PlatformOrders',
    'InventoryBalances',
    'InventoryMovements',
    'DeliveryOptions',
    'Payments',
    'Notifications',
    'Suppliers',
    'PurchaseOrders',
    'ExpenseCategories',
    'Expenses',
    'POSSessions',
    'POSSales',
    'FinancialReport',
    'PlatformAnalytics',
    'PlatformSettings',
    'PlatformDisputes',
    'PlatformRoles',
    'Favorites',
    'ProductReviews',
    'Complaints',
    'Returns',
    'Refunds',
    'CommissionRules',
    'CommissionRecords',
    'SubscriptionPlans',
    'BusinessSubscriptions',
  ],
  endpoints: () => ({}),
});
