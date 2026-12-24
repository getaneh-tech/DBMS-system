import { useAppSelector } from '@/hooks/storeHooks';

export function useAuth() {
  return useAppSelector((state) => state.auth);
}
