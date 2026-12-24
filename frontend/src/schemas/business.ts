import { z } from 'zod';

const phoneCheck = (val: string) =>
  val === '' || /^\+?[0-9]{7,15}$/.test(val.replace(/[\s-]/g, ''));

export const businessRegisterSchema = z.object({
  category: z.string().min(1, 'Please select a business category.'),
  legal_name: z.string().trim().min(2, 'Legal business name is required.').max(200),
  display_name: z.string().trim().min(2, 'Display name is required.').max(180),
  business_type: z.string().trim().min(1, 'Business type is required.').max(80),
  registration_number: z.string().trim().max(100).optional().default(''),
  tax_id: z.string().trim().max(60).optional().default(''),
  contact_email: z.string().trim().email('Enter a valid contact email.'),
  contact_phone: z
    .string()
    .trim()
    .min(7, 'Enter a valid phone number.')
    .refine(phoneCheck, 'Enter a valid phone number (7–15 digits).'),
  website: z
    .string()
    .trim()
    .refine((v) => v === '' || /^https?:\/\/.+/.test(v), 'Website must start with http:// or https://')
    .optional()
    .default(''),
  region: z.string().trim().max(100).optional().default(''),
  city: z.string().trim().min(1, 'City is required.').max(100),
  address_line: z.string().trim().max(255).optional().default(''),
  description: z.string().trim().max(2000).optional().default(''),
  return_policy: z.string().trim().max(2000).optional().default(''),
  submit_now: z.boolean().optional().default(true),
});

export type BusinessRegisterFormValues = z.infer<typeof businessRegisterSchema>;

export const businessProfileUpdateSchema = businessRegisterSchema.omit({ submit_now: true });
export type BusinessProfileUpdateValues = z.infer<typeof businessProfileUpdateSchema>;

export const branchSchema = z.object({
  name: z.string().trim().min(2, 'Branch name is required.').max(150),
  code: z
    .string()
    .trim()
    .min(2, 'Branch code is required.')
    .max(40)
    .regex(/^[A-Za-z0-9_-]+$/, 'Use letters, numbers, hyphens, or underscores.'),
  phone_number: z
    .string()
    .trim()
    .refine(phoneCheck, 'Enter a valid phone number (7–15 digits).')
    .optional()
    .default(''),
  email: z
    .string()
    .trim()
    .refine((v) => v === '' || z.string().email().safeParse(v).success, 'Enter a valid email.')
    .optional()
    .default(''),
  region: z.string().trim().max(100).optional().default(''),
  city: z.string().trim().max(100).optional().default(''),
  address_line: z.string().trim().max(255).optional().default(''),
  is_primary: z.boolean().optional().default(false),
  is_active: z.boolean().optional().default(true),
});

export type BranchFormValues = z.infer<typeof branchSchema>;

export const inviteEmployeeSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
  role: z.string().min(1, 'Select a tenant role.'),
  branch: z.string().optional().default(''),
});

export type InviteEmployeeFormValues = z.infer<typeof inviteEmployeeSchema>;

export const businessCategorySchema = z.object({
  name: z.string().trim().min(2, 'Category name is required.').max(120),
  description: z.string().trim().max(500).optional().default(''),
  is_active: z.boolean().optional().default(true),
});

export type BusinessCategoryFormValues = z.infer<typeof businessCategorySchema>;

export const reviewDecisionSchema = z.object({
  notes: z.string().trim().max(2000).optional().default(''),
});

export type ReviewDecisionValues = z.infer<typeof reviewDecisionSchema>;
