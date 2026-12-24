import { useCallback } from 'react';
import { useAppSelector } from '@/hooks/storeHooks';

export function usePermissions() {
  const platformPermissions = useAppSelector((state) => state.auth.platformPermissions);
  const tenantPermissions = useAppSelector((state) => state.auth.tenantPermissions);

  const can = useCallback(
    (permissionCode: string, scope: 'any' | 'platform' | 'tenant' = 'any'): boolean => {
      if (scope === 'platform') {
        return platformPermissions.includes(permissionCode);
      }
      if (scope === 'tenant') {
        return (
          tenantPermissions.includes(permissionCode) ||
          platformPermissions.includes(permissionCode)
        );
      }
      return (
        platformPermissions.includes(permissionCode) ||
        tenantPermissions.includes(permissionCode)
      );
    },
    [platformPermissions, tenantPermissions],
  );

  const canAny = useCallback(
    (codes: string[], scope: 'any' | 'platform' | 'tenant' = 'any'): boolean =>
      codes.some((code) => can(code, scope)),
    [can],
  );

  return { can, canAny, platformPermissions, tenantPermissions };
}
