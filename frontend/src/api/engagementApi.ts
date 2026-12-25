import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse } from '@/types/api';
import type {
  ComplaintCategory,
  ComplaintItem,
  FavoriteItem,
  NotificationItem,
  ProductReviewItem,
  RefundItem,
  ReturnReason,
  ReturnRequestItem,
} from '@/types/engagement';

export const engagementApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    // Favorites
    getMyFavorites: builder.query<ApiSuccessResponse<FavoriteItem[]>, void>({
      query: () => '/engagement/favorites/',
      providesTags: ['Favorites'],
    }),
    addFavorite: builder.mutation<ApiSuccessResponse<FavoriteItem>, string>({
      query: (productId) => ({
        url: '/engagement/favorites/',
        method: 'POST',
        body: { product_id: productId },
      }),
      invalidatesTags: ['Favorites'],
    }),
    removeFavorite: builder.mutation<ApiSuccessResponse<{ removed: boolean }>, string>({
      query: (productId) => ({
        url: `/engagement/favorites/${productId}/`,
        method: 'DELETE',
      }),
      invalidatesTags: ['Favorites'],
    }),

    // Reviews
    getProductReviews: builder.query<ApiSuccessResponse<ProductReviewItem[]>, string>({
      query: (productId) => `/engagement/products/${productId}/reviews/`,
      providesTags: ['ProductReviews'],
    }),
    createProductReview: builder.mutation<
      ApiSuccessResponse<ProductReviewItem>,
      { productId: string; rating: number; title?: string; comment?: string }
    >({
      query: ({ productId, ...body }) => ({
        url: `/engagement/products/${productId}/reviews/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['ProductReviews'],
    }),

    // Complaints
    getMyComplaints: builder.query<ApiSuccessResponse<ComplaintItem[]>, void>({
      query: () => '/engagement/complaints/my/',
      providesTags: ['Complaints'],
    }),
    submitComplaint: builder.mutation<
      ApiSuccessResponse<ComplaintItem>,
      {
        seller_order_id?: string | null;
        category: ComplaintCategory;
        subject: string;
        description: string;
      }
    >({
      query: (body) => ({
        url: '/engagement/complaints/my/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Complaints', 'Notifications'],
    }),

    // Returns & Refunds
    getMyReturns: builder.query<ApiSuccessResponse<ReturnRequestItem[]>, void>({
      query: () => '/returns/my/',
      providesTags: ['Returns'],
    }),
    createReturnRequest: builder.mutation<
      ApiSuccessResponse<ReturnRequestItem>,
      { order_item_id: string; quantity: number; reason: ReturnReason; description?: string }
    >({
      query: (body) => ({
        url: '/returns/my/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Returns', 'Notifications'],
    }),
    getBusinessReturns: builder.query<ApiSuccessResponse<ReturnRequestItem[]>, void>({
      query: () => '/returns/business/',
      providesTags: ['Returns'],
    }),
    reviewBusinessReturn: builder.mutation<
      ApiSuccessResponse<ReturnRequestItem>,
      { returnId: string; approve: boolean; seller_notes?: string }
    >({
      query: ({ returnId, ...body }) => ({
        url: `/returns/business/${returnId}/review/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Returns', 'Notifications'],
    }),
    receiveBusinessReturn: builder.mutation<
      ApiSuccessResponse<ReturnRequestItem>,
      { returnId: string; notes?: string }
    >({
      query: ({ returnId, ...body }) => ({
        url: `/returns/business/${returnId}/receive/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Returns', 'Refunds', 'InventoryBalances', 'Notifications'],
    }),
    getPlatformRefunds: builder.query<ApiSuccessResponse<RefundItem[]>, void>({
      query: () => '/returns/refunds/platform/',
      providesTags: ['Refunds'],
    }),
    processPlatformRefund: builder.mutation<
      ApiSuccessResponse<RefundItem>,
      { refundId: string; complete: boolean; provider_reference?: string; notes?: string }
    >({
      query: ({ refundId, ...body }) => ({
        url: `/returns/refunds/platform/${refundId}/process/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Refunds', 'Returns', 'Notifications'],
    }),

    // Notifications
    getMyNotifications: builder.query<ApiSuccessResponse<NotificationItem[]>, void>({
      query: () => '/notifications/',
      providesTags: ['Notifications'],
    }),
    markNotificationRead: builder.mutation<ApiSuccessResponse<NotificationItem>, string>({
      query: (notificationId) => ({
        url: `/notifications/${notificationId}/read/`,
        method: 'POST',
      }),
      invalidatesTags: ['Notifications'],
    }),
    markAllNotificationsRead: builder.mutation<ApiSuccessResponse<{ marked_read: number }>, void>({
      query: () => ({
        url: '/notifications/read-all/',
        method: 'POST',
      }),
      invalidatesTags: ['Notifications'],
    }),
  }),
});

export const {
  useGetMyFavoritesQuery,
  useAddFavoriteMutation,
  useRemoveFavoriteMutation,
  useGetProductReviewsQuery,
  useCreateProductReviewMutation,
  useGetMyComplaintsQuery,
  useSubmitComplaintMutation,
  useGetMyReturnsQuery,
  useCreateReturnRequestMutation,
  useGetBusinessReturnsQuery,
  useReviewBusinessReturnMutation,
  useReceiveBusinessReturnMutation,
  useGetPlatformRefundsQuery,
  useProcessPlatformRefundMutation,
  useGetMyNotificationsQuery,
  useMarkNotificationReadMutation,
  useMarkAllNotificationsReadMutation,
} = engagementApi;
