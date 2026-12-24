import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import { ProtectedRoute } from '@/components/guards/ProtectedRoute';
import { AdminLayout } from '@/layouts/admin/AdminLayout';
import { AdminBusinessCategoriesPage } from '@/pages/admin/AdminBusinessCategoriesPage';
import { AdminBusinessesPage } from '@/pages/admin/AdminBusinessesPage';
import { AdminHomePage } from '@/pages/admin/AdminHomePage';
import { AdminOrdersPage } from '@/pages/admin/AdminOrdersPage';
import { AdminPaymentsPage } from '@/pages/admin/AdminPaymentsPage';
import { AdminProductCategoriesPage } from '@/pages/admin/AdminProductCategoriesPage';
import { AdminProductsPage } from '@/pages/admin/AdminProductsPage';
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { ResetPasswordPage } from '@/pages/auth/ResetPasswordPage';
import { VerifyEmailPage } from '@/pages/auth/VerifyEmailPage';
import { ForbiddenPage } from '@/pages/errors/ForbiddenPage';
import { NotFoundPage } from '@/pages/errors/NotFoundPage';
import { UnauthorizedPage } from '@/pages/errors/UnauthorizedPage';

const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  { path: '/register', element: <RegisterPage /> },
  { path: '/forgot-password', element: <ForgotPasswordPage /> },
  { path: '/reset-password', element: <ResetPasswordPage /> },
  { path: '/verify-email', element: <VerifyEmailPage /> },
  { path: '/unauthorized', element: <UnauthorizedPage /> },
  { path: '/forbidden', element: <ForbiddenPage /> },
  { path: '/admin', element: <Navigate to="/" replace /> },

  {
    path: '/',
    element: (
      <ProtectedRoute requiredPermission="platform.dashboard.view" permissionScope="platform">
        <AdminLayout />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <AdminHomePage sectionTitle="Overview" /> },
      { path: 'businesses', element: <AdminBusinessesPage /> },
      { path: 'tenants', element: <AdminBusinessesPage /> },
      { path: 'approvals', element: <AdminBusinessesPage /> },
      { path: 'categories', element: <AdminBusinessCategoriesPage /> },
      { path: 'product-categories', element: <AdminProductCategoriesPage /> },
      { path: 'products', element: <AdminProductsPage /> },
      { path: 'orders', element: <AdminOrdersPage /> },
      { path: 'users', element: <AdminHomePage sectionTitle="Users" /> },
      { path: 'disputes', element: <AdminHomePage sectionTitle="Disputes" /> },
      { path: 'payments', element: <AdminPaymentsPage /> },
      { path: 'permissions', element: <AdminHomePage sectionTitle="Roles & Permissions" /> },
      { path: 'rules', element: <AdminHomePage sectionTitle="System Rules" /> },
      { path: 'audit', element: <AdminHomePage sectionTitle="Audit Logs" /> },
      { path: 'reports', element: <AdminHomePage sectionTitle="Reports / Exports" /> },
    ],
  },

  { path: '*', element: <NotFoundPage /> },
]);

export function AdminRouter() {
  return <RouterProvider router={router} />;
}
