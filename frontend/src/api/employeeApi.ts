import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse, PaginatedData } from '@/types/api';
import type { BusinessInvitation, EmployeeItem, TenantRole } from '@/types/business';

export const employeeApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    listEmployees: builder.query<ApiSuccessResponse<PaginatedData<EmployeeItem>>, void>({
      query: () => '/employees/?page_size=100',
      providesTags: ['Employees'],
    }),
    updateEmployee: builder.mutation<
      ApiSuccessResponse<EmployeeItem>,
      {
        id: string;
        body: {
          job_title?: string;
          employee_code?: string;
          primary_branch?: string | null;
          branches?: string[];
          role?: string | null;
        };
      }
    >({
      query: ({ id, body }) => ({
        url: `/employees/${id}/`,
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['Employees'],
    }),
    updateEmployeeStatus: builder.mutation<
      ApiSuccessResponse<EmployeeItem>,
      { id: string; status: 'active' | 'suspended' | 'revoked' }
    >({
      query: ({ id, status }) => ({
        url: `/employees/${id}/status/`,
        method: 'POST',
        body: { status },
      }),
      invalidatesTags: ['Employees'],
    }),
    listInvitations: builder.query<ApiSuccessResponse<PaginatedData<BusinessInvitation>>, void>({
      query: () => '/employees/invitations/?page_size=100',
      providesTags: ['Invitations'],
    }),
    createInvitation: builder.mutation<
      ApiSuccessResponse<BusinessInvitation>,
      { email: string; role: string; branch?: string | null }
    >({
      query: (body) => ({
        url: '/employees/invitations/',
        method: 'POST',
        body: {
          email: body.email,
          role: body.role,
          branch: body.branch || null,
        },
      }),
      invalidatesTags: ['Invitations'],
    }),
    revokeInvitation: builder.mutation<ApiSuccessResponse<BusinessInvitation>, string>({
      query: (id) => ({
        url: `/employees/invitations/${id}/revoke/`,
        method: 'POST',
      }),
      invalidatesTags: ['Invitations'],
    }),
    acceptInvitation: builder.mutation<ApiSuccessResponse<EmployeeItem>, { token: string }>({
      query: (body) => ({
        url: '/employees/invitations/accept/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Session', 'Memberships', 'Permissions', 'Employees'],
    }),
    listTenantRoles: builder.query<ApiSuccessResponse<PaginatedData<TenantRole>>, void>({
      query: () => '/employees/roles/?page_size=100',
      providesTags: ['TenantRoles'],
    }),
  }),
});

export const {
  useListEmployeesQuery,
  useUpdateEmployeeMutation,
  useUpdateEmployeeStatusMutation,
  useListInvitationsQuery,
  useCreateInvitationMutation,
  useRevokeInvitationMutation,
  useAcceptInvitationMutation,
  useListTenantRolesQuery,
} = employeeApi;
