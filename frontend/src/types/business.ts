export type VerificationStatus =
  | 'draft'
  | 'submitted'
  | 'under_review'
  | 'more_info_required'
  | 'approved'
  | 'rejected'
  | 'suspended';

export type DocumentType =
  | 'business_license'
  | 'tin_certificate'
  | 'owner_id'
  | 'tax_clearance'
  | 'other';

export type DocumentStatus = 'pending' | 'verified' | 'rejected';

export type InvitationStatus = 'pending' | 'accepted' | 'revoked' | 'expired';

export interface BusinessCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BusinessProfile {
  id: string;
  tenant_id: string;
  tenant_status: string;
  owner: string;
  owner_email: string;
  category: string;
  category_name: string;
  legal_name: string;
  display_name: string;
  description: string;
  business_type: string;
  registration_number: string;
  tax_id: string;
  contact_email: string;
  contact_phone: string;
  website: string;
  country_code: string;
  region: string;
  city: string;
  address_line: string;
  postal_code: string;
  logo_url: string | null;
  opening_hours: Record<string, string>;
  return_policy: string;
  verification_status: VerificationStatus;
  is_marketplace_eligible: boolean;
  submitted_at: string | null;
  reviewed_at: string | null;
  decision_notes: string;
  created_at: string;
  updated_at: string;
}

export interface BusinessDocument {
  id: string;
  tenant: string;
  business: string;
  document_type: DocumentType;
  original_filename: string;
  content_type: string;
  file_size: number;
  status: DocumentStatus;
  review_notes: string;
  uploaded_by_email: string;
  created_at: string;
  updated_at: string;
}

export interface BusinessVerificationHistoryItem {
  id: string;
  from_status: string;
  to_status: VerificationStatus;
  actor_email: string;
  notes: string;
  created_at: string;
}

export interface Branch {
  id: string;
  tenant: string;
  business: string;
  name: string;
  code: string;
  phone_number: string;
  email: string;
  region: string;
  city: string;
  address_line: string;
  opening_hours: Record<string, string>;
  is_primary: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TenantRole {
  id: string;
  name: string;
  slug: string;
  description: string;
  scope: 'platform' | 'tenant' | 'customer';
  is_system: boolean;
}

export interface EmployeeRoleSummary {
  id: string;
  slug: string;
  name: string;
}

export interface EmployeeItem {
  id: string;
  tenant: string;
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone_number: string;
  status: 'active' | 'invited' | 'suspended' | 'revoked';
  job_title: string;
  employee_code: string;
  primary_branch_id: string | null;
  primary_branch_name: string;
  branch_ids: string[];
  roles: EmployeeRoleSummary[];
  created_at: string;
  updated_at: string;
}

export interface BusinessInvitation {
  id: string;
  tenant: string;
  email: string;
  role: string;
  role_name: string;
  role_slug: string;
  branch: string | null;
  branch_name: string;
  status: InvitationStatus;
  invited_by_email: string;
  expires_at: string;
  accepted_at: string | null;
  created_at: string;
}

export interface AdminBusinessDetailPayload {
  business: BusinessProfile;
  documents: BusinessDocument[];
  history: BusinessVerificationHistoryItem[];
}
