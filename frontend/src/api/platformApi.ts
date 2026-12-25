import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse, PaginatedData } from '@/types/api';
import type { User } from '@/types/auth';
import type {
  BusinessSubscription,
  CommissionRecord,
  CommissionRule,
  DisputeStatus,
  PermissionItem,
  PlatformAnalytics,
  PlatformDispute,
  PlatformSetting,
  RoleItem,
  SubscriptionPlan,
  SubscriptionStatus,
} from '@/types/platform';

export const platformApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    // Platform Analytics
    getPlatformAnalytics: builder.query<
      ApiSuccessResponse<PlatformAnalytics>,
      { start_date?: string; end_date?: string } | void
    >({
      query: (params) => {
        const qs = new URLSearchParams();
        if (params?.start_date) qs.set('start_date', params.start_date);
        if (params?.end_date) qs.set('end_date', params.end_date);
        const queryStr = qs.toString();
        return queryStr ? `/platform/analytics/?${queryStr}` : '/platform/analytics/';
      },
      providesTags: ['PlatformAnalytics'],
    }),

    // Platform Settings
    getPlatformSettings: builder.query<ApiSuccessResponse<PlatformSetting>, void>({
      query: () => '/platform/settings/',
      providesTags: ['PlatformSettings'],
    }),

    updatePlatformSettings: builder.mutation<
      ApiSuccessResponse<PlatformSetting>,
      Partial<Omit<PlatformSetting, 'id' | 'updated_by_email' | 'updated_at'>>
    >({
      query: (body) => ({
        url: '/platform/settings/',
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['PlatformSettings', 'AuditLogs'],
    }),

    // Platform Disputes
    getPlatformDisputes: builder.query<ApiSuccessResponse<PlatformDispute[]>, string | void>({
      query: (statusFilter) =>
        statusFilter
          ? `/platform/disputes/?status=${encodeURIComponent(statusFilter)}`
          : '/platform/disputes/',
      providesTags: ['PlatformDisputes'],
    }),

    resolvePlatformDispute: builder.mutation<
      ApiSuccessResponse<PlatformDispute>,
      { disputeId: string; status: Exclude<DisputeStatus, 'open'>; resolution_notes?: string }
    >({
      query: ({ disputeId, ...body }) => ({
        url: `/platform/disputes/${disputeId}/resolve/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['PlatformDisputes', 'PlatformAnalytics', 'AuditLogs'],
    }),

    // User Management (Suspend / Activate)
    suspendUser: builder.mutation<ApiSuccessResponse<User>, { userId: string; reason?: string }>({
      query: ({ userId, reason }) => ({
        url: `/users/${userId}/suspend/`,
        method: 'POST',
        body: { reason: reason ?? '' },
      }),
      invalidatesTags: ['Users', 'PlatformAnalytics', 'AuditLogs'],
    }),

    activateUser: builder.mutation<ApiSuccessResponse<User>, string>({
      query: (userId) => ({
        url: `/users/${userId}/activate/`,
        method: 'POST',
      }),
      invalidatesTags: ['Users', 'PlatformAnalytics', 'AuditLogs'],
    }),

    // Roles & Permissions
    listAllPermissions: builder.query<ApiSuccessResponse<PaginatedData<PermissionItem>>, void>({
      query: () => '/permissions/?page_size=100',
      providesTags: ['Permissions'],
    }),

    listPlatformRoles: builder.query<ApiSuccessResponse<PaginatedData<RoleItem>>, void>({
      query: () => '/permissions/roles/?page_size=50',
      providesTags: ['PlatformRoles'],
    }),

    createPlatformRole: builder.mutation<
      ApiSuccessResponse<RoleItem>,
      { name: string; slug: string; scope: 'platform' | 'tenant' | 'customer'; description?: string; permission_codes?: string[] }
    >({
      query: (body) => ({
        url: '/permissions/roles/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['PlatformRoles', 'AuditLogs'],
    }),

    assignRoleToUser: builder.mutation<
      ApiSuccessResponse<unknown>,
      { user_id: string; role_id: string; tenant_id?: string | null }
    >({
      query: (body) => ({
        url: '/permissions/assignments/roles/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Users', 'PlatformRoles', 'AuditLogs'],
    }),

    // Commissions
    getCommissionRules: builder.query<ApiSuccessResponse<CommissionRule[]>, void>({
      query: () => '/platform/commissions/rules/',
      providesTags: ['CommissionRules'],
    }),
    createCommissionRule: builder.mutation<
      ApiSuccessResponse<CommissionRule>,
      { name: string; category_id?: string | null; rate_percent: string; is_active?: boolean }
    >({
      query: (body) => ({
        url: '/platform/commissions/rules/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['CommissionRules', 'AuditLogs'],
    }),
    getCommissionRecords: builder.query<ApiSuccessResponse<CommissionRecord[]>, string | void>({
      query: (statusFilter) =>
        statusFilter
          ? `/platform/commissions/records/?status=${encodeURIComponent(statusFilter)}`
          : '/platform/commissions/records/',
      providesTags: ['CommissionRecords'],
    }),
    settleCommissionRecord: builder.mutation<ApiSuccessResponse<CommissionRecord>, string>({
      query: (recordId) => ({
        url: `/platform/commissions/records/${recordId}/settle/`,
        method: 'POST',
      }),
      invalidatesTags: ['CommissionRecords', 'PlatformAnalytics', 'AuditLogs'],
    }),

    // Subscriptions
    getSubscriptionPlans: builder.query<ApiSuccessResponse<SubscriptionPlan[]>, void>({
      query: () => '/platform/subscriptions/plans/',
      providesTags: ['SubscriptionPlans'],
    }),
    createSubscriptionPlan: builder.mutation<
      ApiSuccessResponse<SubscriptionPlan>,
      {
        name: string;
        code: string;
        description?: string;
        monthly_price: string;
        trial_days?: number;
        max_products?: number;
        max_branches?: number;
        max_employees?: number;
      }
    >({
      query: (body) => ({
        url: '/platform/subscriptions/plans/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['SubscriptionPlans'],
    }),
    getBusinessSubscriptions: builder.query<ApiSuccessResponse<BusinessSubscription[]>, void>({
      query: () => '/platform/subscriptions/',
      providesTags: ['BusinessSubscriptions'],
    }),
    assignBusinessSubscription: builder.mutation<
      ApiSuccessResponse<BusinessSubscription>,
      { tenant_id: string; plan_id: string; status: SubscriptionStatus }
    >({
      query: (body) => ({
        url: '/platform/subscriptions/assign/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['BusinessSubscriptions', 'PlatformAnalytics', 'AuditLogs'],
    }),
    getMyTenantSubscription: builder.query<ApiSuccessResponse<BusinessSubscription | null>, void>({
      query: () => '/platform/subscriptions/my/',
      providesTags: ['BusinessSubscriptions'],
    }),
  }),
});

export const {
  useGetPlatformAnalyticsQuery,
  useGetPlatformSettingsQuery,
  useUpdatePlatformSettingsMutation,
  useGetPlatformDisputesQuery,
  useResolvePlatformDisputeMutation,
  useSuspendUserMutation,
  useActivateUserMutation,
  useListAllPermissionsQuery,
  useListPlatformRolesQuery,
  useCreatePlatformRoleMutation,
  useAssignRoleToUserMutation,
  useGetCommissionRulesQuery,
  useCreateCommissionRuleMutation,
  useGetCommissionRecordsQuery,
  useSettleCommissionRecordMutation,
  useGetSubscriptionPlansQuery,
  useCreateSubscriptionPlanMutation,
  useGetBusinessSubscriptionsQuery,
  useAssignBusinessSubscriptionMutation,
  useGetMyTenantSubscriptionQuery,
} = platformApi;
