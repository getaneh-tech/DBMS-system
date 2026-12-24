import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { LoadingScreen } from '@/components/common/LoadingScreen';
import { useAuth } from '@/hooks/useAuth';
import { usePermissions } from '@/hooks/usePermissions';

interface ProtectedRouteProps {
  children: ReactNode;
  requiredPermission?: string;
  permissionScope?: 'any' | 'platform' | 'tenant';
  requireTenantMembership?: boolean;
}

export function ProtectedRoute({
  children,
  requiredPermission,
  permissionScope = 'any',
  requireTenantMembership = false,
}: ProtectedRouteProps) {
  const { isAuthenticated, isInitialized, memberships } = useAuth();
  const { can } = usePermissions();
  const location = useLocation();

  if (!isInitialized) {
    return <LoadingScreen />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (requireTenantMembership && memberships.length === 0) {
    return <Navigate to="/forbidden" replace />;
  }

  if (requiredPermission && !can(requiredPermission, permissionScope)) {
    return <Navigate to="/forbidden" replace />;
  }

  return <>{children}</>;
}
