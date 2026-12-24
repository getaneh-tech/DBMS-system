import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse, PaginatedData } from '@/types/api';
import type {
  CartSummary,
  CustomerAddress,
  CustomerProfile,
  ProductCategory,
  ProductImage,
  PublicProduct,
  TenantProduct,
} from '@/types/marketplace';
import type {
  CustomerAddressFormValues,
  ProductCategoryFormValues,
} from '@/schemas/marketplace';

export interface ProductQueryParams {
  search?: string;
  category?: string;
  business?: string;
  min_price?: string;
  max_price?: string;
  in_stock?: boolean;
  ordering?: string;
  page?: number;
  page_size?: number;
}

export const marketplaceApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    // ---- Product Categories ----
    listPublicCategories: builder.query<
      ApiSuccessResponse<PaginatedData<ProductCategory>>,
      void
    >({
      query: () => '/categories/?page_size=100',
      providesTags: ['ProductCategories'],
    }),
    listAdminProductCategories: builder.query<
      ApiSuccessResponse<PaginatedData<ProductCategory>>,
      void
    >({
      query: () => '/categories/admin/?page_size=100',
      providesTags: ['ProductCategories'],
    }),
    createProductCategory: builder.mutation<
      ApiSuccessResponse<ProductCategory>,
      ProductCategoryFormValues
    >({
      query: (body) => ({
        url: '/categories/admin/',
        method: 'POST',
        body: {
          ...body,
          parent: body.parent || null,
        },
      }),
      invalidatesTags: ['ProductCategories'],
    }),
    updateProductCategory: builder.mutation<
      ApiSuccessResponse<ProductCategory>,
      { id: string; body: Partial<ProductCategoryFormValues> }
    >({
      query: ({ id, body }) => ({
        url: `/categories/admin/${id}/`,
        method: 'PATCH',
        body: {
          ...body,
          ...(body.parent !== undefined ? { parent: body.parent || null } : {}),
        },
      }),
      invalidatesTags: ['ProductCategories'],
    }),

    // ---- Tenant Product Management (:8070) ----
    listTenantProducts: builder.query<
      ApiSuccessResponse<PaginatedData<TenantProduct>>,
      { search?: string; status?: string } | void
    >({
      query: (params) => ({
        url: '/products/',
        params: {
          page_size: 50,
          ...(params?.search ? { search: params.search } : {}),
          ...(params?.status ? { status: params.status } : {}),
        },
      }),
      providesTags: ['TenantProducts'],
    }),
    getTenantProduct: builder.query<ApiSuccessResponse<TenantProduct>, string>({
      query: (id) => `/products/${id}/`,
      providesTags: ['TenantProducts'],
    }),
    createTenantProduct: builder.mutation<
      ApiSuccessResponse<TenantProduct>,
      Record<string, unknown>
    >({
      query: (body) => ({
        url: '/products/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['TenantProducts', 'MarketplaceProducts'],
    }),
    updateTenantProduct: builder.mutation<
      ApiSuccessResponse<TenantProduct>,
      { id: string; body: Record<string, unknown> }
    >({
      query: ({ id, body }) => ({
        url: `/products/${id}/`,
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['TenantProducts', 'MarketplaceProducts', 'Cart'],
    }),
    publishTenantProduct: builder.mutation<
      ApiSuccessResponse<TenantProduct>,
      { id: string; publish: boolean }
    >({
      query: ({ id, publish }) => ({
        url: `/products/${id}/publish/`,
        method: 'POST',
        body: { publish },
      }),
      invalidatesTags: ['TenantProducts', 'MarketplaceProducts', 'Cart'],
    }),
    archiveTenantProduct: builder.mutation<ApiSuccessResponse<TenantProduct>, string>({
      query: (id) => ({
        url: `/products/${id}/`,
        method: 'DELETE',
      }),
      invalidatesTags: ['TenantProducts', 'MarketplaceProducts', 'Cart'],
    }),
    uploadProductImage: builder.mutation<
      ApiSuccessResponse<ProductImage>,
      { productId: string; image: File; alt_text?: string; is_primary?: boolean }
    >({
      query: ({ productId, image, alt_text, is_primary }) => {
        const formData = new FormData();
        formData.append('image', image);
        if (alt_text) formData.append('alt_text', alt_text);
        if (is_primary !== undefined) formData.append('is_primary', String(is_primary));
        return {
          url: `/products/${productId}/images/`,
          method: 'POST',
          body: formData,
        };
      },
      invalidatesTags: ['TenantProducts', 'MarketplaceProducts'],
    }),
    deleteProductImage: builder.mutation<ApiSuccessResponse<Record<string, never>>, string>({
      query: (imageId) => ({
        url: `/products/images/${imageId}/`,
        method: 'DELETE',
      }),
      invalidatesTags: ['TenantProducts', 'MarketplaceProducts'],
    }),

    // ---- Admin Product Moderation (:8080) ----
    listAdminProducts: builder.query<
      ApiSuccessResponse<PaginatedData<TenantProduct>>,
      { search?: string } | void
    >({
      query: (params) => ({
        url: '/products/admin/',
        params: {
          page_size: 50,
          ...(params?.search ? { search: params.search } : {}),
        },
      }),
      providesTags: ['AdminProducts'],
    }),
    moderateAdminProduct: builder.mutation<
      ApiSuccessResponse<TenantProduct>,
      { id: string; hide: boolean; notes: string }
    >({
      query: ({ id, hide, notes }) => ({
        url: `/products/admin/${id}/moderate/`,
        method: 'POST',
        body: { hide, notes },
      }),
      invalidatesTags: ['AdminProducts', 'MarketplaceProducts', 'Cart'],
    }),

    // ---- Public Marketplace Discovery (:8060) ----
    listMarketplaceProducts: builder.query<
      ApiSuccessResponse<PaginatedData<PublicProduct>>,
      ProductQueryParams | void
    >({
      query: (params) => ({
        url: '/products/marketplace/',
        params: {
          page_size: params?.page_size ?? 20,
          page: params?.page ?? 1,
          ...(params?.search ? { search: params.search } : {}),
          ...(params?.category ? { category: params.category } : {}),
          ...(params?.business ? { business: params.business } : {}),
          ...(params?.min_price ? { min_price: params.min_price } : {}),
          ...(params?.max_price ? { max_price: params.max_price } : {}),
          ...(params?.in_stock ? { in_stock: 'true' } : {}),
          ...(params?.ordering ? { ordering: params.ordering } : {}),
        },
      }),
      providesTags: ['MarketplaceProducts'],
    }),
    getMarketplaceProduct: builder.query<ApiSuccessResponse<PublicProduct>, string>({
      query: (id) => `/products/marketplace/${id}/`,
      providesTags: ['MarketplaceProducts'],
    }),

    // ---- Customer Profile & Addresses ----
    getCustomerProfile: builder.query<ApiSuccessResponse<CustomerProfile>, void>({
      query: () => '/customers/profile/',
      providesTags: ['CustomerProfile'],
    }),
    updateCustomerProfile: builder.mutation<
      ApiSuccessResponse<CustomerProfile>,
      Partial<Pick<CustomerProfile, 'default_shipping_city' | 'preferred_currency' | 'marketing_opt_in'>>
    >({
      query: (body) => ({
        url: '/customers/profile/',
        method: 'PATCH',
        body,
      }),
      invalidatesTags: ['CustomerProfile'],
    }),
    listCustomerAddresses: builder.query<ApiSuccessResponse<PaginatedData<CustomerAddress>>, void>({
      query: () => '/customers/addresses/?page_size=50',
      providesTags: ['CustomerAddresses'],
    }),
    createCustomerAddress: builder.mutation<
      ApiSuccessResponse<CustomerAddress>,
      CustomerAddressFormValues
    >({
      query: (body) => ({
        url: '/customers/addresses/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['CustomerAddresses'],
    }),
    deleteCustomerAddress: builder.mutation<ApiSuccessResponse<Record<string, never>>, string>({
      query: (id) => ({
        url: `/customers/addresses/${id}/`,
        method: 'DELETE',
      }),
      invalidatesTags: ['CustomerAddresses'],
    }),

    // ---- Shopping Cart ----
    getCart: builder.query<ApiSuccessResponse<CartSummary>, void>({
      query: () => '/cart/',
      providesTags: ['Cart'],
    }),
    addToCart: builder.mutation<
      ApiSuccessResponse<CartSummary>,
      { product_id: string; quantity?: number }
    >({
      query: (body) => ({
        url: '/cart/items/',
        method: 'POST',
        body: { product_id: body.product_id, quantity: body.quantity ?? 1 },
      }),
      invalidatesTags: ['Cart'],
    }),
    updateCartItem: builder.mutation<
      ApiSuccessResponse<CartSummary>,
      { id: string; quantity: number }
    >({
      query: ({ id, quantity }) => ({
        url: `/cart/items/${id}/`,
        method: 'PATCH',
        body: { quantity },
      }),
      invalidatesTags: ['Cart'],
    }),
    removeCartItem: builder.mutation<ApiSuccessResponse<CartSummary>, string>({
      query: (id) => ({
        url: `/cart/items/${id}/`,
        method: 'DELETE',
      }),
      invalidatesTags: ['Cart'],
    }),
    clearCart: builder.mutation<ApiSuccessResponse<CartSummary>, void>({
      query: () => ({
        url: '/cart/',
        method: 'DELETE',
      }),
      invalidatesTags: ['Cart'],
    }),
  }),
});

export const {
  useListPublicCategoriesQuery,
  useListAdminProductCategoriesQuery,
  useCreateProductCategoryMutation,
  useUpdateProductCategoryMutation,
  useListTenantProductsQuery,
  useGetTenantProductQuery,
  useCreateTenantProductMutation,
  useUpdateTenantProductMutation,
  usePublishTenantProductMutation,
  useArchiveTenantProductMutation,
  useUploadProductImageMutation,
  useDeleteProductImageMutation,
  useListAdminProductsQuery,
  useModerateAdminProductMutation,
  useListMarketplaceProductsQuery,
  useGetMarketplaceProductQuery,
  useGetCustomerProfileQuery,
  useUpdateCustomerProfileMutation,
  useListCustomerAddressesQuery,
  useCreateCustomerAddressMutation,
  useDeleteCustomerAddressMutation,
  useGetCartQuery,
  useAddToCartMutation,
  useUpdateCartItemMutation,
  useRemoveCartItemMutation,
  useClearCartMutation,
} = marketplaceApi;
