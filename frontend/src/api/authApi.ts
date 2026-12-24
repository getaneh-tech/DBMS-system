import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse, PaginatedData } from '@/types/api';
import type {
  AuthSessionPayload,
  BusinessMembership,
  CsrfPayload,
  PermissionsPayload,
  User,
} from '@/types/auth';
import type { LoginFormValues, RegisterFormValues } from '@/schemas/auth';

export const authApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    fetchCsrf: builder.query<ApiSuccessResponse<CsrfPayload>, void>({
      query: () => '/auth/csrf/',
    }),
    getCurrentSession: builder.query<ApiSuccessResponse<AuthSessionPayload>, void>({
      query: () => '/auth/me/',
      providesTags: ['Session'],
    }),
    login: builder.mutation<ApiSuccessResponse<AuthSessionPayload>, LoginFormValues>({
      query: (body) => ({
        url: '/auth/login/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Session', 'Memberships', 'Permissions'],
    }),
    register: builder.mutation<ApiSuccessResponse<AuthSessionPayload>, RegisterFormValues>({
      query: (body) => ({
        url: '/auth/register/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Session', 'Memberships', 'Permissions'],
    }),
    googleSignIn: builder.mutation<ApiSuccessResponse<AuthSessionPayload>, { id_token: string }>({
      query: (body) => ({
        url: '/auth/google/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Session', 'Memberships', 'Permissions'],
    }),
    logout: builder.mutation<ApiSuccessResponse<Record<string, never>>, void>({
      query: () => ({
        url: '/auth/logout/',
        method: 'POST',
      }),
      invalidatesTags: ['Session', 'Memberships', 'Permissions'],
    }),
    requestPasswordReset: builder.mutation<
      ApiSuccessResponse<Record<string, never>>,
      { email: string }
    >({
      query: (body) => ({
        url: '/auth/password/reset/',
        method: 'POST',
        body,
      }),
    }),
    confirmPasswordReset: builder.mutation<
      ApiSuccessResponse<Record<string, never>>,
      { token: string; new_password: string; new_password_confirm: string }
    >({
      query: (body) => ({
        url: '/auth/password/reset/confirm/',
        method: 'POST',
        body,
      }),
    }),
    verifyEmail: builder.mutation<ApiSuccessResponse<{ user: User }>, { token: string }>({
      query: (body) => ({
        url: '/auth/email/verify/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Session'],
    }),
    getMyMemberships: builder.query<ApiSuccessResponse<PaginatedData<BusinessMembership>>, void>({
      query: () => '/tenants/memberships/',
      providesTags: ['Memberships'],
    }),
    getMyPermissions: builder.query<ApiSuccessResponse<PermissionsPayload>, void>({
      query: () => '/permissions/me/',
      providesTags: ['Permissions'],
    }),
  }),
});

export const {
  useFetchCsrfQuery,
  useGetCurrentSessionQuery,
  useLoginMutation,
  useRegisterMutation,
  useGoogleSignInMutation,
  useLogoutMutation,
  useRequestPasswordResetMutation,
  useConfirmPasswordResetMutation,
  useVerifyEmailMutation,
  useGetMyMembershipsQuery,
  useGetMyPermissionsQuery,
} = authApi;
