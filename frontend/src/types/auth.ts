export type AccountStatus = 'pending_verification' | 'active' | 'suspended' | 'deactivated';

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone_number: string;
  profile_image_url: string | null;
  account_status: AccountStatus;
  is_email_verified: boolean;
  is_active: boolean;
  date_joined: string;
  last_login: string | null;
  created_at: string;
  updated_at: string;
}

export type TenantStatus = 'active' | 'suspended' | 'inactive';

export interface Tenant {
  id: string;
  name: string;
  slug: string;
  status: TenantStatus;
  created_at: string;
  updated_at: string;
}

export interface BusinessMembership {
  id: string;
  tenant: Tenant;
  status: 'active' | 'invited' | 'suspended' | 'revoked';
  created_at: string;
  updated_at: string;
}

export interface AuthSessionPayload {
  user: User;
  memberships: BusinessMembership[];
  platform_permissions: string[];
  active_tenant_id: string | null;
  tenant_permissions: string[];
}

export interface CsrfPayload {
  csrf_token: string;
}

export interface PermissionsPayload {
  platform_permissions: string[];
  active_tenant_id: string | null;
  tenant_permissions: string[];
}
