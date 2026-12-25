export type DisputeStatus = 'open' | 'under_review' | 'resolved' | 'dismissed';

export interface PlatformAnalytics {
  currency: string;
  period?: {
    start_date: string | null;
    end_date: string | null;
  };
  users: {
    total: number;
    active: number;
    suspended: number;
  };
  businesses: {
    total_tenants: number;
    active_tenants: number;
    inactive_tenants?: number;
    pending_verification: number;
    approved: number;
    suspended: number;
  };
  marketplace: {
    published_products: number;
    total_orders: number;
    paid_orders: number;
    pending_orders?: number;
    recorded_order_totals?: string;
    paid_gmv: string;
    succeeded_payments_total: string;
    pending_payments_total?: string;
    refunded_amount_total?: string;
    commission_earned_total?: string;
  };
  subscriptions?: {
    total_plans: number;
    active_subscriptions: number;
  };
  governance: {
    open_disputes: number;
    security_alerts_total: number;
  };
}

export interface PlatformSetting {
  id: string;
  platform_name: string;
  support_email: string;
  default_currency: string;
  default_country: string;
  default_tax_rate_percent: string;
  allow_customer_registrations: boolean;
  allow_business_registrations: boolean;
  maintenance_mode: boolean;
  updated_by_email: string | null;
  updated_at: string;
}

export interface PlatformDispute {
  id: string;
  reference_number: string;
  opened_by: string;
  opened_by_email: string;
  tenant: string | null;
  tenant_name: string | null;
  seller_order: string | null;
  seller_order_number: string | null;
  subject: string;
  description: string;
  status: DisputeStatus;
  resolution_notes: string;
  resolved_by_email: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface PermissionItem {
  id: string;
  code: string;
  name: string;
  scope: 'platform' | 'tenant' | 'customer';
}

export interface RoleItem {
  id: string;
  name: string;
  slug: string;
  description: string;
  scope: 'platform' | 'tenant' | 'customer';
  is_system: boolean;
  permissions: PermissionItem[];
}

export type CommissionStatus = 'pending' | 'earned' | 'reversed' | 'settled';
export type SubscriptionStatus = 'trial' | 'active' | 'past_due' | 'cancelled' | 'expired';

export interface CommissionRule {
  id: string;
  name: string;
  category: string | null;
  category_name: string | null;
  rate_percent: string;
  is_active: boolean;
  effective_from: string;
  created_at: string;
}

export interface CommissionRecord {
  id: string;
  seller_order: string;
  seller_order_number: string;
  tenant: string;
  tenant_name: string;
  commission_rule: string | null;
  applied_rate_percent: string;
  gross_amount: string;
  commission_amount: string;
  seller_net_amount: string;
  currency: string;
  status: CommissionStatus;
  reversed_reason: string;
  settled_at: string | null;
  created_at: string;
}

export interface SubscriptionPlan {
  id: string;
  name: string;
  code: string;
  description: string;
  monthly_price: string;
  currency: string;
  trial_days: number;
  max_products: number;
  max_branches: number;
  max_employees: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BusinessSubscription {
  id: string;
  tenant: string;
  tenant_name: string;
  plan: string;
  plan_name: string;
  plan_code: string;
  monthly_price: string;
  max_products: number;
  max_branches: number;
  max_employees: number;
  status: SubscriptionStatus;
  started_at: string;
  trial_ends_at: string | null;
  current_period_end: string | null;
  cancelled_at: string | null;
  updated_at: string;
}
