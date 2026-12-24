import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import { ProtectedRoute } from '@/components/guards/ProtectedRoute';
import { AdminLayout } from '@/layouts/admin/AdminLayout';
import { BusinessLayout } from '@/layouts/business/BusinessLayout';
import { CustomerLayout } from '@/layouts/customer/CustomerLayout';
import { AdminHomePage } from '@/pages/admin/AdminHomePage';
import { BusinessHomePage } from '@/pages/business/BusinessHomePage';
import { CustomerHomePage } from '@/pages/customer/CustomerHomePage';
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { ResetPasswordPage } from '@/pages/auth/ResetPasswordPage';
import { VerifyEmailPage } from '@/pages/auth/VerifyEmailPage';
import { ForbiddenPage } from '@/pages/errors/ForbiddenPage';
import { NotFoundPage } from '@/pages/errors/NotFoundPage';
import { UnauthorizedPage } from '@/pages/errors/UnauthorizedPage';

const router = createBrowserRouter([
  // Public auth & error routes
  { path: '/login', element: <LoginPage /> },
  { path: '/register', element: <RegisterPage /> },
  { path: '/forgot-password', element: <ForgotPasswordPage /> },
  { path: '/reset-password', element: <ResetPasswordPage /> },
  { path: '/verify-email', element: <VerifyEmailPage /> },
  { path: '/unauthorized', element: <UnauthorizedPage /> },
  { path: '/forbidden', element: <ForbiddenPage /> },

  // 1. Customer Marketplace Application
  {
    path: '/',
    element: <CustomerLayout />,
    children: [{ index: true, element: <CustomerHomePage /> }],
  },

  // 2. Business Owner Application (tenant-isolated)
  {
    path: '/business',
    element: (
      <ProtectedRoute
        requireTenantMembership
        requiredPermission="business.dashboard.view"
        permissionScope="tenant"
      >
        <BusinessLayout />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <BusinessHomePage /> },
      { path: 'team', element: <BusinessHomePage /> },
      { path: 'settings', element: <BusinessHomePage /> },
    ],
  },

  // 3. Platform Administrator Application
  {
    path: '/admin',
    element: (
      <ProtectedRoute requiredPermission="platform.dashboard.view" permissionScope="platform">
        <AdminLayout />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <AdminHomePage /> },
      { path: 'users', element: <AdminHomePage /> },
      { path: 'tenants', element: <AdminHomePage /> },
      { path: 'permissions', element: <AdminHomePage /> },
      { path: 'audit', element: <AdminHomePage /> },
    ],
  },

  { path: '*', element: <NotFoundPage /> },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
