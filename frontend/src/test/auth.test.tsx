import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { baseApi } from '@/api/baseApi';
import { Can } from '@/components/guards/Can';
import { ProtectedRoute } from '@/components/guards/ProtectedRoute';
import { AdminLayout } from '@/layouts/admin/AdminLayout';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { ForbiddenPage } from '@/pages/errors/ForbiddenPage';
import authReducer, { type AuthState } from '@/store/authSlice';
import themeReducer from '@/store/themeSlice';

function createTestStore(authOverride?: Partial<AuthState>) {
  return configureStore({
    reducer: {
      auth: authReducer,
      theme: themeReducer,
      [baseApi.reducerPath]: baseApi.reducer,
    },
    preloadedState: {
      auth: {
        user: null,
        memberships: [],
        platformPermissions: [],
        tenantPermissions: [],
        activeTenantId: null,
        isInitialized: true,
        isAuthenticated: false,
        ...authOverride,
      },
    },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(baseApi.middleware),
  });
}

describe('Frontend Authentication & Authorization Foundation', () => {
  it('validates login form inputs and shows helpful errors', async () => {
    const user = userEvent.setup();
    const store = createTestStore();

    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/login']}>
          <LoginPage />
        </MemoryRouter>
      </Provider>,
    );

    await user.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/email is required/i)).toBeInTheDocument();
    expect(await screen.findByText(/password is required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/email address/i), 'not-an-email');
    await user.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/enter a valid email address/i)).toBeInTheDocument();
  });

  it('validates registration form password strength and confirmation match', async () => {
    const user = userEvent.setup();
    const store = createTestStore();

    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/register']}>
          <RegisterPage />
        </MemoryRouter>
      </Provider>,
    );

    await user.type(screen.getByLabelText(/first name/i), 'Abebe');
    await user.type(screen.getByLabelText(/last name/i), 'Kebede');
    await user.type(screen.getByLabelText(/email address/i), 'abebe@example.com');
    await user.type(screen.getByLabelText(/^password$/i), 'short1');
    await user.type(screen.getByLabelText(/confirm password/i), 'different1');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByText(/at least 10 characters/i)).toBeInTheDocument();
    expect(await screen.findByText(/passwords do not match/i)).toBeInTheDocument();
  });

  it('displays loading screen while authentication state is initializing', () => {
    const store = createTestStore({ isInitialized: false });

    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/admin']}>
          <Routes>
            <Route
              path="/admin"
              element={
                <ProtectedRoute requiredPermission="platform.dashboard.view">
                  <div>Admin Secret</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </Provider>,
    );

    expect(screen.getByRole('status')).toHaveTextContent(/loading your workspace/i);
    expect(screen.queryByText('Admin Secret')).not.toBeInTheDocument();
  });

  it('redirects unauthenticated users to login and unauthorized users to forbidden', () => {
    const unauthStore = createTestStore({ isAuthenticated: false, isInitialized: true });
    const { unmount } = render(
      <Provider store={unauthStore}>
        <MemoryRouter initialEntries={['/admin']}>
          <Routes>
            <Route path="/login" element={<div>Login View</div>} />
            <Route path="/forbidden" element={<ForbiddenPage />} />
            <Route
              path="/admin"
              element={
                <ProtectedRoute
                  requiredPermission="platform.dashboard.view"
                  permissionScope="platform"
                >
                  <div>Admin Secret</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByText('Login View')).toBeInTheDocument();
    unmount();

    const customerStore = createTestStore({
      isAuthenticated: true,
      isInitialized: true,
      platformPermissions: ['marketplace.browse'],
    });
    render(
      <Provider store={customerStore}>
        <MemoryRouter initialEntries={['/admin']}>
          <Routes>
            <Route path="/forbidden" element={<ForbiddenPage />} />
            <Route
              path="/admin"
              element={
                <ProtectedRoute
                  requiredPermission="platform.dashboard.view"
                  permissionScope="platform"
                >
                  <div>Admin Secret</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByText(/access denied/i)).toBeInTheDocument();
    expect(screen.queryByText('Admin Secret')).not.toBeInTheDocument();
  });

  it('shows only permitted navigation items and action buttons', () => {
    const store = createTestStore({
      isAuthenticated: true,
      isInitialized: true,
      platformPermissions: ['platform.dashboard.view', 'users.view'],
    });

    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/admin']}>
          <Routes>
            <Route path="/admin" element={<AdminLayout />}>
              <Route
                index
                element={
                  <Can permission="roles.manage" fallback={<span>Hidden Action</span>}>
                    <button type="button">Manage Roles</button>
                  </Can>
                }
              />
            </Route>
          </Routes>
        </MemoryRouter>
      </Provider>,
    );

    expect(screen.getByRole('link', { name: /overview/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /users/i })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /audit logs/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /manage roles/i })).not.toBeInTheDocument();
    expect(screen.getByText('Hidden Action')).toBeInTheDocument();
  });

  it('displays API error message when login fails', async () => {
    const serverMsg = 'Account temporarily locked due to failed attempts.';
    const OrigRequest = globalThis.Request;
    const PatchedRequest = class extends OrigRequest {
      constructor(input: RequestInfo | URL, init?: RequestInit) {
        const resolved =
          typeof input === 'string' && input.startsWith('/') ? `http://localhost${input}` : input;
        if (init && 'signal' in init) {
          const rest = { ...init };
          delete rest.signal;
          super(resolved, rest);
          return;
        }
        super(resolved, init);
      }
    };
    vi.stubGlobal('Request', PatchedRequest);

    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes('/auth/csrf/')) {
        return new Response(JSON.stringify({ success: true, message: 'ok', data: { csrf_token: 't' } }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(
        JSON.stringify({
          success: false,
          message: serverMsg,
          errors: { detail: [serverMsg] },
        }),
        { status: 401, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const user = userEvent.setup();
    const store = createTestStore();

    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/login']}>
          <LoginPage />
        </MemoryRouter>
      </Provider>,
    );

    await user.type(screen.getByLabelText(/email address/i), 'test@example.com');
    await user.type(screen.getByLabelText(/password/i), 'WrongPassword1!');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(serverMsg);
    });

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });
});
