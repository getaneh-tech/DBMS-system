export type AppTarget = 'admin' | 'business' | 'marketplace';

export const APP_URLS = {
  apiBaseUrl: (import.meta.env.VITE_API_BASE_URL as string | undefined) || 'http://localhost:8000/api/v1',
  admin: (import.meta.env.VITE_ADMIN_URL as string | undefined) || 'http://localhost:8080',
  business: (import.meta.env.VITE_BUSINESS_URL as string | undefined) || 'http://localhost:8070',
  marketplace: (import.meta.env.VITE_MARKETPLACE_URL as string | undefined) || 'http://localhost:8060',
} as const;
