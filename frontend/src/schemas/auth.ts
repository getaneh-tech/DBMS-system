import { z } from 'zod';

export const loginSchema = z.object({
  email: z.string().trim().min(1, 'Email is required.').email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export const registerSchema = z
  .object({
    first_name: z.string().trim().min(1, 'First name is required.').max(100),
    last_name: z.string().trim().min(1, 'Last name is required.').max(100),
    email: z.string().trim().min(1, 'Email is required.').email('Enter a valid email address.'),
    phone_number: z
      .string()
      .trim()
      .refine(
        (val) => val === '' || /^\+?[0-9]{7,15}$/.test(val.replace(/[\s-]/g, '')),
        'Enter a valid phone number (7–15 digits).',
      ),
    password: z
      .string()
      .min(10, 'Password must be at least 10 characters.')
      .regex(/[A-Za-z]/, 'Password must contain at least one letter.')
      .regex(/[0-9]/, 'Password must contain at least one number.'),
    password_confirm: z.string().min(1, 'Please confirm your password.'),
  })
  .refine((data) => data.password === data.password_confirm, {
    message: 'Passwords do not match.',
    path: ['password_confirm'],
  });

export type RegisterFormValues = z.infer<typeof registerSchema>;

export const passwordResetRequestSchema = z.object({
  email: z.string().trim().min(1, 'Email is required.').email('Enter a valid email address.'),
});

export type PasswordResetRequestValues = z.infer<typeof passwordResetRequestSchema>;

export const passwordResetConfirmSchema = z
  .object({
    new_password: z
      .string()
      .min(10, 'Password must be at least 10 characters.')
      .regex(/[A-Za-z]/, 'Password must contain at least one letter.')
      .regex(/[0-9]/, 'Password must contain at least one number.'),
    new_password_confirm: z.string().min(1, 'Please confirm your new password.'),
  })
  .refine((data) => data.new_password === data.new_password_confirm, {
    message: 'Passwords do not match.',
    path: ['new_password_confirm'],
  });

export type PasswordResetConfirmValues = z.infer<typeof passwordResetConfirmSchema>;
