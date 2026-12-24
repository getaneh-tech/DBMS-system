import { z } from 'zod';

const phoneCheck = (val: string) =>
  /^\+?[0-9]{7,15}$/.test(val.replace(/[\s-]/g, ''));

export const productCategorySchema = z.object({
  name: z.string().trim().min(2, 'Category name is required.').max(120),
  parent: z.string().optional().default(''),
  description: z.string().trim().max(500).optional().default(''),
  sort_order: z.coerce.number().int().min(0).default(0),
  is_active: z.boolean().default(true),
  is_visible: z.boolean().default(true),
});

export type ProductCategoryFormValues = z.infer<typeof productCategorySchema>;

export const productFormSchema = z
  .object({
    category: z.string().min(1, 'Please select a product category.'),
    name: z.string().trim().min(2, 'Product name is required.').max(200),
    sku: z.string().trim().max(80).optional().default(''),
    description: z.string().trim().max(5000).optional().default(''),
    price: z.coerce.number().min(0, 'Price must be 0 or greater.'),
    discounted_price: z
      .union([z.coerce.number().min(0), z.literal('')])
      .optional()
      .transform((val) => (val === '' || val === undefined ? null : Number(val))),
    stock_quantity: z.coerce.number().int().min(0, 'Stock cannot be negative.'),
    is_tracked: z.boolean().default(true),
    min_order_quantity: z.coerce.number().int().min(1).default(1),
    is_visible: z.boolean().default(true),
  })
  .refine(
    (data) =>
      data.discounted_price === null ||
      data.discounted_price === undefined ||
      data.discounted_price < data.price,
    {
      message: 'Discounted price must be less than regular price.',
      path: ['discounted_price'],
    },
  );

export type ProductFormValues = z.infer<typeof productFormSchema>;

export const customerAddressSchema = z.object({
  label: z.string().trim().min(1, 'Label is required.').max(60),
  recipient_name: z.string().trim().min(2, 'Recipient name is required.').max(150),
  phone_number: z
    .string()
    .trim()
    .refine(phoneCheck, 'Enter a valid phone number (7–15 digits).'),
  region: z.string().trim().max(100).optional().default(''),
  city: z.string().trim().min(2, 'City is required.').max(100),
  subcity: z.string().trim().max(100).optional().default(''),
  address_line: z.string().trim().min(3, 'Street address is required.').max(255),
  delivery_notes: z.string().trim().max(255).optional().default(''),
  is_default: z.boolean().default(false),
});

export type CustomerAddressFormValues = z.infer<typeof customerAddressSchema>;
