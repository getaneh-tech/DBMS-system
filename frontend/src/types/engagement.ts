export type ComplaintCategory =
  | 'product_quality'
  | 'delivery_issue'
  | 'payment_issue'
  | 'seller_behavior'
  | 'other';

export type ComplaintStatus =
  | 'open'
  | 'seller_responded'
  | 'under_review'
  | 'resolved'
  | 'closed';

export type ReturnReason =
  | 'damaged'
  | 'wrong_item'
  | 'defective'
  | 'not_as_described'
  | 'changed_mind'
  | 'other';

export type ReturnStatus =
  | 'requested'
  | 'approved'
  | 'rejected'
  | 'goods_received'
  | 'refund_pending'
  | 'refund_completed'
  | 'refund_rejected';

export type RefundStatus = 'pending' | 'completed' | 'rejected';

export interface FavoriteItem {
  id: string;
  product: string;
  product_name: string;
  product_slug: string;
  effective_price: string;
  currency: string;
  is_available: boolean;
  business_name: string;
  created_at: string;
}

export interface ProductReviewItem {
  id: string;
  product: string;
  reviewer_name: string;
  rating: number;
  title: string;
  comment: string;
  is_verified_purchase: boolean;
  is_moderated_hidden: boolean;
  created_at: string;
}

export interface ComplaintItem {
  id: string;
  reference_number: string;
  customer_email: string;
  tenant: string | null;
  tenant_name: string | null;
  seller_order: string | null;
  seller_order_number: string | null;
  category: ComplaintCategory;
  subject: string;
  description: string;
  status: ComplaintStatus;
  seller_response: string;
  resolution_notes: string;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface RefundItem {
  id: string;
  reference_number: string;
  return_request: string;
  return_reference: string;
  order: string;
  payment: string | null;
  customer_email: string;
  amount: string;
  currency: string;
  status: RefundStatus;
  provider_reference: string;
  notes: string;
  processed_at: string | null;
  created_at: string;
}

export interface ReturnRequestItem {
  id: string;
  reference_number: string;
  customer_email: string;
  tenant: string;
  seller_order: string;
  seller_order_number: string;
  business_name: string;
  order_item: string;
  product_name: string;
  quantity: number;
  reason: ReturnReason;
  description: string;
  status: ReturnStatus;
  seller_notes: string;
  inventory_restored: boolean;
  refund: RefundItem | null;
  reviewed_at: string | null;
  received_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: string;
  notification_type: string;
  title: string;
  body: string;
  reference_type: string;
  reference_id: string;
  is_read: boolean;
  created_at: string;
}
