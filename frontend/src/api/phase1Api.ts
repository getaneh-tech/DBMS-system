import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse, PaginatedData } from '@/types/api';
import type { Tenant, User } from '@/types/auth';

export interface AuditLogItem {
  id: string;
  actor: string | null;
  actor_email: string;
  tenant: string | null;
  action: string;
  resource_type: string;
  resource_id: string;
  outcome: 'success' | 'failure' | 'denied';
  ip_address: string | null;
  user_agent: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export const phase1Api = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    listUsers: builder.query<ApiSuccessResponse<PaginatedData<User>>, { page_size?: number } | void>({
      query: (params) => ({
        url: '/users/',
        params: params ? { page_size: params.page_size ?? 10 } : { page_size: 10 },
      }),
      providesTags: ['Users'],
    }),
    listTenants: builder.query<ApiSuccessResponse<PaginatedData<Tenant>>, { page_size?: number } | void>({
      query: (params) => ({
        url: '/tenants/',
        params: params ? { page_size: params.page_size ?? 10 } : { page_size: 10 },
      }),
      providesTags: ['Tenants'],
    }),
    listAuditLogs: builder.query<ApiSuccessResponse<PaginatedData<AuditLogItem>>, { page_size?: number } | void>({
      query: (params) => ({
        url: '/audit/',
        params: params ? { page_size: params.page_size ?? 10 } : { page_size: 10 },
      }),
      providesTags: ['AuditLogs'],
    }),
  }),
});

export const { useListUsersQuery, useListTenantsQuery, useListAuditLogsQuery } = phase1Api;
