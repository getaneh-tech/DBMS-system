import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { AuthSessionPayload, BusinessMembership, User } from '@/types/auth';

export interface AuthState {
  user: User | null;
  memberships: BusinessMembership[];
  platformPermissions: string[];
  tenantPermissions: string[];
  activeTenantId: string | null;
  isInitialized: boolean;
  isAuthenticated: boolean;
}

const initialState: AuthState = {
  user: null,
  memberships: [],
  platformPermissions: [],
  tenantPermissions: [],
  activeTenantId: null,
  isInitialized: false,
  isAuthenticated: false,
};

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    setSession(state, action: PayloadAction<AuthSessionPayload>) {
      state.user = action.payload.user;
      state.memberships = action.payload.memberships;
      state.platformPermissions = action.payload.platform_permissions;
      state.tenantPermissions = action.payload.tenant_permissions;
      state.activeTenantId =
        action.payload.active_tenant_id ??
        state.activeTenantId ??
        action.payload.memberships[0]?.tenant.id ??
        null;
      state.isAuthenticated = true;
      state.isInitialized = true;
    },
    clearSession(state) {
      state.user = null;
      state.memberships = [];
      state.platformPermissions = [];
      state.tenantPermissions = [];
      state.activeTenantId = null;
      state.isAuthenticated = false;
      state.isInitialized = true;
    },
    setActiveTenantId(state, action: PayloadAction<string | null>) {
      state.activeTenantId = action.payload;
    },
    setPermissions(
      state,
      action: PayloadAction<{ platform: string[]; tenant: string[] }>,
    ) {
      state.platformPermissions = action.payload.platform;
      state.tenantPermissions = action.payload.tenant;
    },
  },
});

export const { setSession, clearSession, setActiveTenantId, setPermissions } = authSlice.actions;
export default authSlice.reducer;
