import { baseApi } from '@/api/baseApi';
import type { ApiSuccessResponse } from '@/types/api';
import type {
  BusinessFinancialReport,
  Expense,
  ExpenseCategory,
  GoodsReceipt,
  POSSale,
  POSSession,
  POSTenderMethod,
  PurchaseOrder,
  Supplier,
} from '@/types/operations';

export const operationsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    // Suppliers & Purchase Orders
    getSuppliers: builder.query<ApiSuccessResponse<Supplier[]>, void>({
      query: () => '/suppliers/',
      providesTags: ['Suppliers'],
    }),

    createSupplier: builder.mutation<
      ApiSuccessResponse<Supplier>,
      {
        name: string;
        contact_person?: string;
        email?: string;
        phone_number?: string;
        city?: string;
        payment_terms?: string;
      }
    >({
      query: (body) => ({ url: '/suppliers/', method: 'POST', body }),
      invalidatesTags: ['Suppliers'],
    }),

    getPurchaseOrders: builder.query<ApiSuccessResponse<PurchaseOrder[]>, void>({
      query: () => '/suppliers/purchase-orders/',
      providesTags: ['PurchaseOrders'],
    }),

    createPurchaseOrder: builder.mutation<
      ApiSuccessResponse<PurchaseOrder>,
      {
        supplier_id: string;
        branch_id?: string | null;
        notes?: string;
        items: Array<{ product_id: string; unit_cost: string; quantity_ordered: number }>;
      }
    >({
      query: (body) => ({ url: '/suppliers/purchase-orders/', method: 'POST', body }),
      invalidatesTags: ['PurchaseOrders', 'FinancialReport'],
    }),

    receivePurchaseOrder: builder.mutation<
      ApiSuccessResponse<GoodsReceipt>,
      {
        poId: string;
        notes?: string;
        items: Array<{ purchase_order_item_id: string; quantity_received: number }>;
      }
    >({
      query: ({ poId, ...body }) => ({
        url: `/suppliers/purchase-orders/${poId}/receive/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['PurchaseOrders', 'InventoryBalances', 'InventoryMovements', 'TenantProducts'],
    }),

    recordSupplierPayment: builder.mutation<
      ApiSuccessResponse<PurchaseOrder>,
      { poId: string; amount: string }
    >({
      query: ({ poId, amount }) => ({
        url: `/suppliers/purchase-orders/${poId}/pay/`,
        method: 'POST',
        body: { amount },
      }),
      invalidatesTags: ['PurchaseOrders', 'FinancialReport'],
    }),

    // Expenses
    getExpenseCategories: builder.query<ApiSuccessResponse<ExpenseCategory[]>, void>({
      query: () => '/expenses/categories/',
      providesTags: ['ExpenseCategories'],
    }),

    createExpenseCategory: builder.mutation<
      ApiSuccessResponse<ExpenseCategory>,
      { name: string; description?: string }
    >({
      query: (body) => ({ url: '/expenses/categories/', method: 'POST', body }),
      invalidatesTags: ['ExpenseCategories'],
    }),

    getExpenses: builder.query<ApiSuccessResponse<Expense[]>, void>({
      query: () => '/expenses/',
      providesTags: ['Expenses'],
    }),

    createExpense: builder.mutation<
      ApiSuccessResponse<Expense>,
      {
        title: string;
        amount: string;
        expense_date: string;
        category?: string | null;
        payee?: string;
        payment_method?: string;
        notes?: string;
      }
    >({
      query: (body) => ({ url: '/expenses/', method: 'POST', body }),
      invalidatesTags: ['Expenses', 'FinancialReport'],
    }),

    deleteExpense: builder.mutation<ApiSuccessResponse<{ deleted: boolean }>, string>({
      query: (expenseId) => ({ url: `/expenses/${expenseId}/`, method: 'DELETE' }),
      invalidatesTags: ['Expenses', 'FinancialReport'],
    }),

    // Point of Sale (POS)
    getPOSSessions: builder.query<ApiSuccessResponse<POSSession[]>, void>({
      query: () => '/pos/sessions/',
      providesTags: ['POSSessions'],
    }),

    openPOSSession: builder.mutation<
      ApiSuccessResponse<POSSession>,
      { opening_cash: string; branch_id?: string | null; notes?: string }
    >({
      query: (body) => ({ url: '/pos/sessions/', method: 'POST', body }),
      invalidatesTags: ['POSSessions'],
    }),

    closePOSSession: builder.mutation<
      ApiSuccessResponse<POSSession>,
      { sessionId: string; closing_cash_declared: string; notes?: string }
    >({
      query: ({ sessionId, ...body }) => ({
        url: `/pos/sessions/${sessionId}/close/`,
        method: 'POST',
        body,
      }),
      invalidatesTags: ['POSSessions'],
    }),

    getPOSSales: builder.query<ApiSuccessResponse<POSSale[]>, void>({
      query: () => '/pos/sales/',
      providesTags: ['POSSales'],
    }),

    createPOSSale: builder.mutation<
      ApiSuccessResponse<POSSale>,
      {
        session_id?: string | null;
        customer_name?: string;
        tender_method: POSTenderMethod;
        discount_amount?: string;
        tax_rate_percent?: string;
        amount_tendered?: string;
        idempotency_key?: string;
        items: Array<{ product_id: string; quantity: number }>;
      }
    >({
      query: (body) => ({ url: '/pos/sales/', method: 'POST', body }),
      invalidatesTags: [
        'POSSales',
        'POSSessions',
        'InventoryBalances',
        'InventoryMovements',
        'TenantProducts',
        'FinancialReport',
      ],
    }),

    // Financial & Operational Reports
    getBusinessFinancialReport: builder.query<
      ApiSuccessResponse<BusinessFinancialReport>,
      { start_date?: string; end_date?: string } | void
    >({
      query: (params) => {
        const qs = new URLSearchParams();
        if (params?.start_date) qs.set('start_date', params.start_date);
        if (params?.end_date) qs.set('end_date', params.end_date);
        const queryStr = qs.toString();
        return queryStr ? `/reports/business/financial/?${queryStr}` : '/reports/business/financial/';
      },
      providesTags: ['FinancialReport'],
    }),
  }),
});

export const {
  useGetSuppliersQuery,
  useCreateSupplierMutation,
  useGetPurchaseOrdersQuery,
  useCreatePurchaseOrderMutation,
  useReceivePurchaseOrderMutation,
  useRecordSupplierPaymentMutation,
  useGetExpenseCategoriesQuery,
  useCreateExpenseCategoryMutation,
  useGetExpensesQuery,
  useCreateExpenseMutation,
  useDeleteExpenseMutation,
  useGetPOSSessionsQuery,
  useOpenPOSSessionMutation,
  useClosePOSSessionMutation,
  useGetPOSSalesQuery,
  useCreatePOSSaleMutation,
  useGetBusinessFinancialReportQuery,
} = operationsApi;
