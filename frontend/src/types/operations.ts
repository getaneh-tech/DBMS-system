export type PurchaseOrderStatus =
  | 'draft'
  | 'ordered'
  | 'partially_received'
  | 'received'
  | 'cancelled';

export type PurchasePaymentStatus = 'unpaid' | 'partial' | 'paid';

export type POSSessionStatus = 'open' | 'closed';
export type POSTenderMethod = 'cash' | 'card' | 'mobile_money' | 'bank_transfer';

export interface Supplier {
  id: string;
  tenant: string;
  name: string;
  contact_person: string;
  email: string;
  phone_number: string;
  city: string;
  address_line: string;
  payment_terms: string;
  notes: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PurchaseOrderItem {
  id: string;
  product: string;
  product_name: string;
  unit_cost: string;
  quantity_ordered: number;
  quantity_received: number;
  line_total: string;
}

export interface GoodsReceiptItem {
  id: string;
  purchase_order_item: string;
  product_name: string;
  quantity_received: number;
}

export interface GoodsReceipt {
  id: string;
  receipt_number: string;
  received_by_email: string | null;
  notes: string;
  items: GoodsReceiptItem[];
  received_at: string;
}

export interface PurchaseOrder {
  id: string;
  tenant: string;
  supplier: string;
  supplier_name: string;
  branch: string | null;
  branch_name: string | null;
  po_number: string;
  status: PurchaseOrderStatus;
  payment_status: PurchasePaymentStatus;
  currency: string;
  total_amount: string;
  amount_paid: string;
  expected_date: string | null;
  notes: string;
  items: PurchaseOrderItem[];
  receipts: GoodsReceipt[];
  created_at: string;
  updated_at: string;
}

export interface ExpenseCategory {
  id: string;
  tenant: string;
  name: string;
  description: string;
  is_active: boolean;
  created_at: string;
}

export interface Expense {
  id: string;
  tenant: string;
  category: string | null;
  category_name: string | null;
  branch: string | null;
  branch_name: string | null;
  title: string;
  amount: string;
  currency: string;
  expense_date: string;
  payee: string;
  payment_method: string;
  reference_number: string;
  notes: string;
  recorded_by_email: string | null;
  created_at: string;
  updated_at: string;
}

export interface POSSession {
  id: string;
  tenant: string;
  branch: string | null;
  branch_name: string | null;
  opened_by_email: string;
  status: POSSessionStatus;
  opening_cash: string;
  closing_cash_declared: string | null;
  expected_cash: string;
  notes: string;
  opened_at: string;
  closed_at: string | null;
}

export interface POSSaleItem {
  id: string;
  product: string;
  product_name: string;
  product_sku: string;
  unit_price: string;
  quantity: number;
  line_subtotal: string;
}

export interface POSSale {
  id: string;
  tenant: string;
  session: string | null;
  branch: string | null;
  branch_name: string | null;
  cashier_email: string;
  receipt_number: string;
  customer_name: string;
  tender_method: POSTenderMethod;
  status: 'completed' | 'voided';
  currency: string;
  subtotal_amount: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
  amount_tendered: string;
  change_due: string;
  items: POSSaleItem[];
  created_at: string;
}

export interface BusinessFinancialReport {
  currency: string;
  disclaimer: string;
  period: {
    start_date: string | null;
    end_date: string | null;
  };
  summary: {
    pos_sales_count: number;
    online_paid_orders_count: number;
    online_pending_orders_count: number;
    online_cancelled_orders_count: number;
    pos_net_sales_revenue: string;
    pos_discounts: string;
    pos_tax_collected: string;
    pos_total_collected: string;
    online_paid_revenue: string;
    online_pending_payment_revenue: string;
    total_recognized_sales_revenue: string;
    operating_expenses_total: string;
    operating_surplus_before_cogs: string;
    inventory_purchases_ordered_total: string;
    inventory_purchases_received_value: string;
    supplier_payments_total: string;
    unpaid_purchase_order_commitments: string;
    inventory_units_on_hand: number;
    inventory_units_reserved: number;
    low_stock_items: number;
    cogs: string | null;
    gross_profit: string | null;
    net_profit: string | null;
    cogs_status: string;
    cogs_note: string;
  };
  expenses_by_category: Array<{ category: string; total: string }>;
  top_selling_products: Array<{
    product_id: string;
    product_name: string;
    quantity_sold: number;
    revenue: string;
  }>;
}
