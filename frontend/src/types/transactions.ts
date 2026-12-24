export type ParentOrderStatus =
  | 'pending_payment'
  | 'paid'
  | 'processing'
  | 'completed'
  | 'cancelled';

export type OrderPaymentStatus = 'pending' | 'paid' | 'failed' | 'cancelled';

export type SellerOrderStatus =
  | 'pending_payment'
  | 'confirmed'
  | 'processing'
  | 'ready_for_dispatch'
  | 'shipped'
  | 'delivered'
  | 'cancelled'
  | 'rejected';

export type FulfillmentType = 'pickup' | 'seller_delivery' | 'platform_delivery';

export type ShipmentStatus =
  | 'pending'
  | 'assigned'
  | 'picked_up'
  | 'in_transit'
  | 'out_for_delivery'
  | 'delivered'
  | 'failed';

export type PaymentProvider = 'cash_on_delivery' | 'bank_transfer' | 'provider_sandbox';
export type PaymentStatus = 'pending' | 'processing' | 'succeeded' | 'failed' | 'cancelled';

export interface OrderItem {
  id: string;
  product: string;
  product_name: string;
  product_sku: string;
  unit_price: string;
  quantity: number;
  line_subtotal: string;
}

export interface OrderStatusHistory {
  id: string;
  previous_status: string;
  new_status: string;
  actor_email: string | null;
  reason: string;
  created_at: string;
}

export interface TrackingEvent {
  id: string;
  status: ShipmentStatus;
  location: string;
  notes: string;
  created_at: string;
}

export interface Shipment {
  id: string;
  seller_order: string;
  delivery_option: string | null;
  delivery_option_name: string | null;
  fulfillment_type: FulfillmentType;
  carrier_name: string;
  tracking_number: string;
  driver_name: string;
  driver_phone: string;
  delivery_fee: string;
  status: ShipmentStatus;
  delivered_at: string | null;
  events: TrackingEvent[];
  created_at: string;
  updated_at: string;
}

export interface ShippingSnapshot {
  address_id?: string;
  label?: string;
  recipient_name: string;
  phone_number: string;
  region?: string;
  city: string;
  subcity?: string;
  address_line: string;
  delivery_notes?: string;
}

export interface SellerOrder {
  id: string;
  order: string;
  parent_order_number: string;
  parent_payment_status: OrderPaymentStatus;
  order_number: string;
  tenant: string;
  business: string;
  business_name: string;
  branch: string | null;
  customer_email: string;
  shipping_snapshot: ShippingSnapshot;
  status: SellerOrderStatus;
  fulfillment_type: FulfillmentType;
  subtotal_amount: string;
  delivery_fee: string;
  total_amount: string;
  cancellation_reason: string;
  cancelled_at: string | null;
  items: OrderItem[];
  status_history: OrderStatusHistory[];
  shipment: Shipment | null;
  created_at: string;
  updated_at: string;
}

export interface Order {
  id: string;
  order_number: string;
  customer: string;
  customer_email: string;
  status: ParentOrderStatus;
  payment_status: OrderPaymentStatus;
  currency: string;
  subtotal_amount: string;
  delivery_fee_total: string;
  total_amount: string;
  shipping_snapshot: ShippingSnapshot;
  notes: string;
  seller_orders: SellerOrder[];
  created_at: string;
  updated_at: string;
}

export interface DeliveryOption {
  id: string;
  tenant: string;
  name: string;
  fulfillment_type: FulfillmentType;
  fee: string;
  estimated_days_min: number;
  estimated_days_max: number;
  supported_cities: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface StockBalance {
  id: string;
  product: string;
  product_name: string;
  product_sku: string;
  branch: string | null;
  branch_name: string | null;
  quantity_on_hand: number;
  reserved_quantity: number;
  available_quantity: number;
  low_stock_threshold: number;
  is_low_stock: boolean;
  updated_at: string;
}

export interface StockMovement {
  id: string;
  product: string;
  product_name: string;
  branch: string | null;
  branch_name: string | null;
  movement_type: string;
  quantity_delta: number;
  balance_after: number;
  reference_type: string;
  reference_id: string;
  reason: string;
  actor_email: string | null;
  created_at: string;
}

export interface Payment {
  id: string;
  order: string;
  order_number: string;
  customer: string;
  customer_email: string;
  provider: PaymentProvider;
  amount: string;
  currency: string;
  status: PaymentStatus;
  provider_reference: string;
  instructions: string;
  failure_reason: string;
  paid_at: string | null;
  created_at: string;
  updated_at: string;
}
