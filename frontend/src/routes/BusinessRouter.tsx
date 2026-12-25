import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import { ProtectedRoute } from '@/components/guards/ProtectedRoute';
import { BusinessLayout } from '@/layouts/business/BusinessLayout';
import { AcceptInvitationPage } from '@/pages/business/AcceptInvitationPage';
import { BranchesPage } from '@/pages/business/BranchesPage';
import { BusinessHomePage } from '@/pages/business/BusinessHomePage';
import { BusinessBillingPage } from '@/pages/business/BusinessBillingPage';
import { BusinessExpensesPage } from '@/pages/business/BusinessExpensesPage';
import { BusinessInventoryPage } from '@/pages/business/BusinessInventoryPage';
import { BusinessOrdersPage } from '@/pages/business/BusinessOrdersPage';
import { BusinessPOSPage } from '@/pages/business/BusinessPOSPage';
import { BusinessProductsPage } from '@/pages/business/BusinessProductsPage';
import { BusinessProfilePage } from '@/pages/business/BusinessProfilePage';
import { BusinessRegisterPage } from '@/pages/business/BusinessRegisterPage';
import { BusinessReportsPage } from '@/pages/business/BusinessReportsPage';
import { BusinessSuppliersPage } from '@/pages/business/BusinessSuppliersPage';
import { EmployeesPage } from '@/pages/business/EmployeesPage';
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
  { path: '/business', element: <Navigate to="/" replace /> },

  // Onboarding & invitation acceptance (do not require existing tenant membership)
  {
    path: '/register-business',
    element: (
      <ProtectedRoute>
        <BusinessRegisterPage />
      </ProtectedRoute>
    ),
  },
  { path: '/accept-invitation', element: <AcceptInvitationPage /> },

  {
    path: '/',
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
      { index: true, element: <BusinessHomePage sectionTitle="Dashboard" /> },
      { path: 'branches', element: <BranchesPage /> },
      { path: 'team', element: <EmployeesPage /> },
      { path: 'settings', element: <BusinessProfilePage /> },
      { path: 'pos', element: <BusinessPOSPage /> },
      { path: 'orders', element: <BusinessOrdersPage /> },
      { path: 'inventory', element: <BusinessInventoryPage /> },
      { path: 'reports', element: <BusinessReportsPage /> },
      { path: 'products', element: <BusinessProductsPage /> },
      { path: 'suppliers', element: <BusinessSuppliersPage /> },
      { path: 'expenses', element: <BusinessExpensesPage /> },
      { path: 'customers', element: <BusinessHomePage sectionTitle="Customers" /> },
      { path: 'billing', element: <BusinessBillingPage /> },
      { path: 'integrations', element: <BusinessHomePage sectionTitle="Integrations" /> },
      { path: 'system', element: <BusinessHomePage sectionTitle="System Settings" /> },
      { path: 'support', element: <BusinessHomePage sectionTitle="Help & Support" /> },
    ],
  },

  { path: '*', element: <NotFoundPage /> },
]);

export function BusinessRouter() {
  return <RouterProvider router={router} />;
}
