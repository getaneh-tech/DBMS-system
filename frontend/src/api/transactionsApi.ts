import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse } from '@/types/api';
import type {
  DeliveryOption,
  FulfillmentType,
  Order,
  Payment,
  PaymentProvider,
  SellerOrder,
  SellerOrderStatus,
  Shipment,
  ShipmentStatus,
  StockBalance,
  StockMovement,
} from '@/types/transactions';

export const transactionsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    // Customer Checkout & Orders
    checkoutOrder: builder.mutation<
      ApiSuccessResponse<Order>,
      {
        address_id: string;
        idempotency_key: string;
        delivery_selections?: Record<string, string>;
        notes?: string;
      }
    >({
      query: (body) => ({
        url: '/orders/checkout/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Cart', 'CustomerOrders', 'BusinessOrders', 'PlatformOrders', 'InventoryBalances'],
    }),

    getMyOrders: builder.query<ApiSuccessResponse<Order[]>, void>({
      query: () => '/orders/my/',
      providesTags: ['CustomerOrders'],
    }),

    getMyOrderDetail: builder.query<ApiSuccessResponse<Order>, string>({
      query: (orderId) => `/orders/my/${orderId}/`,
      providesTags: ['CustomerOrders'],
    }),

    cancelMyVendorOrder: builder.mutation<
      ApiSuccessResponse<SellerOrder>,
      { sellerOrderId: string; reason?: string }
    >({
      query: ({ sellerOrderId, reason }) => ({
        url: `/orders/my/vendor-orders/${sellerOrderId}/cancel/`,
        method: 'POST',
        body: { reason: reason ?? '' },
      }),
      invalidatesTags: ['CustomerOrders', 'BusinessOrders', 'PlatformOrders', 'InventoryBalances'],
    }),

    // Payments
    initiatePayment: builder.mutation<
      ApiSuccessResponse<Payment>,
      { order_id: string; provider: PaymentProvider; idempotency_key: string }
    >({
      query: (body) => ({
        url: '/payments/initiate/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['Payments', 'CustomerOrders'],
    }),

    getMyPayments: builder.query<ApiSuccessResponse<Payment[]>, void>({
      query: () => '/payments/my/',
      providesTags: ['Payments'],
    }),

    // Delivery options (public checkout & business management)
    getPublicDeliveryOptions: builder.query<ApiSuccessResponse<DeliveryOption[]>, string | void>({
      query: (tenantId) =>
        tenantId ? `/deliveries/options/?tenant_id=${encodeURIComponent(tenantId)}` : '/deliveries/options/',
      providesTags: ['DeliveryOptions'],
    }),

    getBusinessDeliveryOptions: builder.query<ApiSuccessResponse<DeliveryOption[]>, void>({
      query: () => '/deliveries/business/options/',
      providesTags: ['DeliveryOptions'],
    }),

    createBusinessDeliveryOption: builder.mutation<
      ApiSuccessResponse<DeliveryOption>,
      {
        name: string;
        fulfillment_type: FulfillmentType;
        fee: string;
        estimated_days_min: number;
        estimated_days_max: number;
        is_active?: boolean;
      }
    >({
      query: (body) => ({
        url: '/deliveries/business/options/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['DeliveryOptions'],
    }),

    updateBusinessShipment: builder.mutation<
      ApiSuccessResponse<Shipment>,
      {
        sellerOrderId: string;
        status?: ShipmentStatus;
        carrier_name?: string;
        tracking_number?: string;
        driver_name?: string;
        driver_phone?: string;
        location?: string;
        notes?: string;
      }
    >({
      query: ({ sellerOrderId, ...body }) => ({
        url: `/deliveries/business/shipments/${sellerOrderId}/assign/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['BusinessOrders', 'CustomerOrders'],
    }),

    // Business Workspace Orders & Inventory
    getBusinessOrders: builder.query<ApiSuccessResponse<SellerOrder[]>, string | void>({
      query: (statusFilter) =>
        statusFilter ? `/orders/business/?status=${encodeURIComponent(statusFilter)}` : '/orders/business/',
      providesTags: ['BusinessOrders'],
    }),

    transitionBusinessOrder: builder.mutation<
      ApiSuccessResponse<SellerOrder>,
      { sellerOrderId: string; status: SellerOrderStatus; reason?: string }
    >({
      query: ({ sellerOrderId, status, reason }) => ({
        url: `/orders/business/${sellerOrderId}/transition/`,
        method: 'POST',
        body: { status, reason: reason ?? '' },
      }),
      invalidatesTags: ['BusinessOrders', 'CustomerOrders', 'PlatformOrders', 'InventoryBalances'],
    }),

    getInventoryBalances: builder.query<ApiSuccessResponse<StockBalance[]>, void>({
      query: () => '/inventory/balances/',
      providesTags: ['InventoryBalances'],
    }),

    getInventoryMovements: builder.query<ApiSuccessResponse<StockMovement[]>, void>({
      query: () => '/inventory/movements/',
      providesTags: ['InventoryMovements'],
    }),

    adjustInventoryStock: builder.mutation<
      ApiSuccessResponse<StockBalance>,
      {
        product_id: string;
        branch_id?: string | null;
        quantity_delta: number;
        movement_type: 'restock' | 'adjustment';
        low_stock_threshold?: number | null;
        reason?: string;
      }
    >({
      query: (body) => ({
        url: '/inventory/adjust/',
        method: 'POST',
        body,
      }),
      invalidatesTags: ['InventoryBalances', 'InventoryMovements', 'TenantProducts'],
    }),

    // Platform Admin Orders & Payments
    getPlatformOrders: builder.query<ApiSuccessResponse<Order[]>, string | void>({
      query: (statusFilter) =>
        statusFilter ? `/orders/platform/?status=${encodeURIComponent(statusFilter)}` : '/orders/platform/',
      providesTags: ['PlatformOrders'],
    }),

    getPlatformPayments: builder.query<ApiSuccessResponse<Payment[]>, void>({
      query: () => '/payments/platform/',
      providesTags: ['Payments'],
    }),

    confirmPlatformPayment: builder.mutation<ApiSuccessResponse<Payment>, string>({
      query: (paymentId) => ({
        url: `/payments/platform/${paymentId}/confirm/`,
        method: 'POST',
      }),
      invalidatesTags: ['Payments', 'PlatformOrders', 'BusinessOrders', 'CustomerOrders', 'InventoryBalances'],
    }),
  }),
});

export const {
  useCheckoutOrderMutation,
  useGetMyOrdersQuery,
  useGetMyOrderDetailQuery,
  useCancelMyVendorOrderMutation,
  useInitiatePaymentMutation,
  useGetMyPaymentsQuery,
  useGetPublicDeliveryOptionsQuery,
  useGetBusinessDeliveryOptionsQuery,
  useCreateBusinessDeliveryOptionMutation,
  useUpdateBusinessShipmentMutation,
  useGetBusinessOrdersQuery,
  useTransitionBusinessOrderMutation,
  useGetInventoryBalancesQuery,
  useGetInventoryMovementsQuery,
  useAdjustInventoryStockMutation,
  useGetPlatformOrdersQuery,
  useGetPlatformPaymentsQuery,
  useConfirmPlatformPaymentMutation,
} = transactionsApi;
