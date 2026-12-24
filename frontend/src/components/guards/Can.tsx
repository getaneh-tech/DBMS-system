import type { ReactNode } from 'react';
import { usePermissions } from '@/hooks/usePermissions';

interface CanProps {
  permission: string;
  scope?: 'any' | 'platform' | 'tenant';
  fallback?: ReactNode;
  children: ReactNode;
}

/**
 * UI-only permission visibility helper.
 * Backend authorization remains the authoritative security boundary.
 */
export function Can({ permission, scope = 'any', fallback = null, children }: CanProps) {
  const { can } = usePermissions();
  return can(permission, scope) ? <>{children}</> : <>{fallback}</>;
}
