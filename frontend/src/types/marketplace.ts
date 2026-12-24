export type ProductStatus = 'draft' | 'published' | 'archived';

export interface ProductCategory {
  id: string;
  name: string;
  slug: string;
  parent: string | null;
  parent_name: string;
  description: string;
  image_url: string | null;
  sort_order: number;
  is_active: boolean;
  is_visible: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProductImage {
  id: string;
  image_url: string | null;
  alt_text: string;
  sort_order: number;
  is_primary: boolean;
  created_at: string;
}

export interface TenantProduct {
  id: string;
  tenant: string;
  business: string;
  business_name: string;
  category: string;
  category_name: string;
  name: string;
  slug: string;
  sku: string;
  description: string;
  price: string;
  discounted_price: string | null;
  effective_price: string;
  currency: string;
  stock_quantity: number;
  is_tracked: boolean;
  min_order_quantity: number;
  max_order_quantity: number | null;
  attributes: Record<string, string>;
  status: ProductStatus;
  is_visible: boolean;
  is_moderated_hidden: boolean;
  moderation_notes: string;
  is_available_for_purchase: boolean;
  images: ProductImage[];
  published_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface PublicProduct {
  id: string;
  name: string;
  slug: string;
  sku: string;
  description: string;
  category: string;
  category_name: string;
  category_slug: string;
  business_id: string;
  business_name: string;
  business_city: string;
  price: string;
  discounted_price: string | null;
  effective_price: string;
  currency: string;
  stock_quantity: number;
  is_tracked: boolean;
  in_stock: boolean;
  min_order_quantity: number;
  max_order_quantity: number | null;
  attributes: Record<string, string>;
  images: ProductImage[];
  published_at: string | null;
}

export interface CustomerProfile {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone_number: string;
  default_shipping_city: string;
  preferred_currency: string;
  marketing_opt_in: boolean;
  created_at: string;
  updated_at: string;
}

export interface CustomerAddress {
  id: string;
  label: string;
  recipient_name: string;
  phone_number: string;
  region: string;
  city: string;
  subcity: string;
  address_line: string;
  delivery_notes: string;
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface CartItem {
  id: string;
  product_id: string;
  product_name: string;
  product_slug: string;
  image_url: string | null;
  unit_price: string;
  regular_price: string;
  currency: string;
  quantity: number;
  line_subtotal: string;
  stock_quantity: number;
  is_tracked: boolean;
  is_available: boolean;
  unavailable_reason: string;
}

export interface CartVendorGroup {
  business_id: string;
  business_name: string;
  tenant_id: string;
  subtotal: string;
  items: CartItem[];
}

export interface CartSummary {
  id: string | null;
  currency: string;
  total_items: number;
  subtotal: string;
  has_unavailable_items: boolean;
  vendor_groups: CartVendorGroup[];
}
