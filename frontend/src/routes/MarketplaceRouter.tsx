import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import { ProtectedRoute } from '@/components/guards/ProtectedRoute';
import { CustomerLayout } from '@/layouts/customer/CustomerLayout';
import { CartPage } from '@/pages/customer/CartPage';
import { CheckoutPage } from '@/pages/customer/CheckoutPage';
import { CustomerAccountPage } from '@/pages/customer/CustomerAccountPage';
import { CustomerHomePage } from '@/pages/customer/CustomerHomePage';
import { CustomerOrderDetailPage } from '@/pages/customer/CustomerOrderDetailPage';
import { CustomerOrdersPage } from '@/pages/customer/CustomerOrdersPage';
import { ProductDetailPage } from '@/pages/customer/ProductDetailPage';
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

  {
    path: '/',
    element: <CustomerLayout />,
    children: [
      { index: true, element: <CustomerHomePage /> },
      { path: 'shop', element: <CustomerHomePage /> },
      { path: 'products/:id', element: <ProductDetailPage /> },
      { path: 'cart', element: <CartPage /> },
      {
        path: 'checkout',
        element: (
          <ProtectedRoute>
            <CheckoutPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'orders',
        element: (
          <ProtectedRoute>
            <CustomerOrdersPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'orders/:id',
        element: (
          <ProtectedRoute>
            <CustomerOrderDetailPage />
          </ProtectedRoute>
        ),
      },
      {
        path: 'account',
        element: (
          <ProtectedRoute>
            <CustomerAccountPage />
          </ProtectedRoute>
        ),
      },
      { path: 'deals', element: <CustomerHomePage sectionTitle="Deals & Promotions" /> },
      { path: 'new-arrivals', element: <CustomerHomePage sectionTitle="New Arrivals" /> },
      { path: 'best-sellers', element: <CustomerHomePage sectionTitle="Best Sellers" /> },
      {
        path: 'track-order',
        element: (
          <ProtectedRoute>
            <CustomerOrdersPage />
          </ProtectedRoute>
        ),
      },
      { path: 'contact', element: <CustomerHomePage sectionTitle="Contact Us" /> },
      { path: 'wishlist', element: <CustomerHomePage sectionTitle="Wishlist" /> },
    ],
  },

  { path: '*', element: <NotFoundPage /> },
]);

export function MarketplaceRouter() {
  return <RouterProvider router={router} />;
}
