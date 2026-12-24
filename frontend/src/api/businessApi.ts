import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse, PaginatedData } from '@/types/api';
import type {
  AdminBusinessDetailPayload,
  Branch,
  BusinessCategory,
  BusinessDocument,
  BusinessProfile,
  BusinessVerificationHistoryItem,
  DocumentStatus,
  DocumentType,
  VerificationStatus,
} from '@/types/business';
import type {
  BranchFormValues,
  BusinessCategoryFormValues,
  BusinessProfileUpdateValues,
  BusinessRegisterFormValues,
} from '@/schemas/business';

export const businessApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    listBusinessCategories: builder.query<
      ApiSuccessResponse<PaginatedData<BusinessCategory>>,
      void
    >({
      query: () => '/businesses/categories/?page_size=100',
      providesTags: ['BusinessCategories'],
    }),
    createBusinessCategory: builder.mutation<
      ApiSuccessResponse<BusinessCategory>,
      BusinessCategoryFormValues
    >({
      query: (body) => ({
        url: '/businesses/categories/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['BusinessCategories'],
    }),
    updateBusinessCategory: builder.mutation<
      ApiSuccessResponse<BusinessCategory>,
      { id: string; body: Partial<BusinessCategoryFormValues> }
    >({
      query: ({ id, body }) => ({
        url: `/businesses/categories/${id}/`,
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['BusinessCategories'],
    }),
    registerBusiness: builder.mutation<
      ApiSuccessResponse<BusinessProfile>,
      BusinessRegisterFormValues
    >({
      query: (body) => ({
        url: '/businesses/register/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Session', 'Memberships', 'Permissions', 'BusinessProfile', 'Branches'],
    }),
    getCurrentBusinessProfile: builder.query<ApiSuccessResponse<BusinessProfile>, void>({
      query: () => '/businesses/current/',
      providesTags: ['BusinessProfile'],
    }),
    updateCurrentBusinessProfile: builder.mutation<
      ApiSuccessResponse<BusinessProfile>,
      Partial<BusinessProfileUpdateValues>
    >({
      query: (body) => ({
        url: '/businesses/current/',
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['BusinessProfile', 'Memberships'],
    }),
    submitCurrentBusiness: builder.mutation<
      ApiSuccessResponse<BusinessProfile>,
      { notes?: string }
    >({
      query: (body) => ({
        url: '/businesses/current/submit/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['BusinessProfile', 'BusinessHistory', 'AdminBusinesses'],
    }),
    listCurrentBusinessHistory: builder.query<
      ApiSuccessResponse<PaginatedData<BusinessVerificationHistoryItem>>,
      void
    >({
      query: () => '/businesses/current/history/?page_size=50',
      providesTags: ['BusinessHistory'],
    }),
    listCurrentBusinessDocuments: builder.query<
      ApiSuccessResponse<PaginatedData<BusinessDocument>>,
      void
    >({
      query: () => '/businesses/current/documents/?page_size=50',
      providesTags: ['BusinessDocuments'],
    }),
    uploadBusinessDocument: builder.mutation<
      ApiSuccessResponse<BusinessDocument>,
      { document_type: DocumentType; file: File }
    >({
      query: ({ document_type, file }) => {
        const formData = new FormData();
        formData.append('document_type', document_type);
        formData.append('file', file);
        return {
          url: '/businesses/current/documents/',
          method: 'POST',
          body: formData,
        };
      },
      invalidatesTags: ['BusinessDocuments'],
    }),
    listBranches: builder.query<ApiSuccessResponse<PaginatedData<Branch>>, void>({
      query: () => '/businesses/branches/?page_size=100',
      providesTags: ['Branches'],
    }),
    createBranch: builder.mutation<ApiSuccessResponse<Branch>, BranchFormValues>({
      query: (body) => ({
        url: '/businesses/branches/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Branches'],
    }),
    updateBranch: builder.mutation<
      ApiSuccessResponse<Branch>,
      { id: string; body: Partial<BranchFormValues> }
    >({
      query: ({ id, body }) => ({
        url: `/businesses/branches/${id}/`,
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['Branches'],
    }),
    // Platform admin verification queue
    listAdminBusinesses: builder.query<
      ApiSuccessResponse<PaginatedData<BusinessProfile>>,
      { verification_status?: string; search?: string } | void
    >({
      query: (params) => ({
        url: '/businesses/admin/',
        params: {
          page_size: 50,
          ...(params?.verification_status ? { verification_status: params.verification_status } : {}),
          ...(params?.search ? { search: params.search } : {}),
        },
      }),
      providesTags: ['AdminBusinesses'],
    }),
    getAdminBusinessDetail: builder.query<
      ApiSuccessResponse<AdminBusinessDetailPayload>,
      string
    >({
      query: (id) => `/businesses/admin/${id}/`,
      providesTags: ['AdminBusinesses', 'BusinessDocuments', 'BusinessHistory'],
    }),
    reviewBusinessStatus: builder.mutation<
      ApiSuccessResponse<BusinessProfile>,
      { id: string; status: VerificationStatus; notes?: string }
    >({
      query: ({ id, status, notes }) => ({
        url: `/businesses/admin/${id}/review/`,
        method: 'POST',
        body: { status, notes: notes ?? '' },
      }),
      invalidatesTags: ['AdminBusinesses', 'BusinessProfile', 'BusinessHistory', 'Tenants'],
    }),
    reviewBusinessDocument: builder.mutation<
      ApiSuccessResponse<BusinessDocument>,
      { id: string; status: DocumentStatus; review_notes?: string }
    >({
      query: ({ id, status, review_notes }) => ({
        url: `/businesses/documents/${id}/review/`,
        method: 'POST',
        body: { status, review_notes: review_notes ?? '' },
      }),
      invalidatesTags: ['BusinessDocuments', 'AdminBusinesses'],
    }),
  }),
});

export const {
  useListBusinessCategoriesQuery,
  useCreateBusinessCategoryMutation,
  useUpdateBusinessCategoryMutation,
  useRegisterBusinessMutation,
  useGetCurrentBusinessProfileQuery,
  useUpdateCurrentBusinessProfileMutation,
  useSubmitCurrentBusinessMutation,
  useListCurrentBusinessHistoryQuery,
  useListCurrentBusinessDocumentsQuery,
  useUploadBusinessDocumentMutation,
  useListBranchesQuery,
  useCreateBranchMutation,
  useUpdateBranchMutation,
  useListAdminBusinessesQuery,
  useGetAdminBusinessDetailQuery,
  useReviewBusinessStatusMutation,
  useReviewBusinessDocumentMutation,
} = businessApi;
