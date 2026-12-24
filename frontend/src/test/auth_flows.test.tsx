import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { baseApi } from '@/api/baseApi';
import { GoogleSignInButton } from '@/components/auth/GoogleSignInButton';
import { ForgotPasswordPage } from '@/pages/auth/ForgotPasswordPage';
import { ResetPasswordPage } from '@/pages/auth/ResetPasswordPage';
import { VerifyEmailPage } from '@/pages/auth/VerifyEmailPage';
import authReducer from '@/store/authSlice';
import themeReducer from '@/store/themeSlice';
import { getSafeRedirectPath } from '@/utils/navigation';

function createStore() {
  return configureStore({
    reducer: {
      auth: authReducer,
      theme: themeReducer,
      [baseApi.reducerPath]: baseApi.reducer,
    },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(baseApi.middleware),
  });
}

function patchRequestForJsdom() {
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
}

describe('Phase 1 Completion Auth Flows & Security Utils', () => {
  it('blocks open-redirect attack vectors in getSafeRedirectPath', () => {
    expect(getSafeRedirectPath('/admin')).toBe('/admin');
    expect(getSafeRedirectPath('/business/team')).toBe('/business/team');
    expect(getSafeRedirectPath('//evil.com')).toBeNull();
    expect(getSafeRedirectPath('/\\evil.com')).toBeNull();
    expect(getSafeRedirectPath('/\tevil.com')).toBeNull();
    expect(getSafeRedirectPath('https://evil.com')).toBeNull();
    expect(getSafeRedirectPath(undefined)).toBeNull();
  });

  it('shows honest notice when Google Sign-In client ID is not configured', () => {
    const store = createStore();
    render(
      <Provider store={store}>
        <GoogleSignInButton />
      </Provider>,
    );
    expect(screen.getByText(/google sign-in is not configured/i)).toBeInTheDocument();
  });

  it('validates and submits forgot password request', async () => {
    patchRequestForJsdom();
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
          success: true,
          message: 'If an account exists for that email, a password reset link has been sent.',
          data: {},
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const user = userEvent.setup();
    const store = createStore();
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/forgot-password']}>
          <ForgotPasswordPage />
        </MemoryRouter>
      </Provider>,
    );

    await user.click(screen.getByRole('button', { name: /send reset link/i }));
    expect(await screen.findByText(/email is required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/email address/i), 'user@example.com');
    await user.click(screen.getByRole('button', { name: /send reset link/i }));

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/if an account exists/i);
    });

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });

  it('handles missing token and successful confirmation on ResetPasswordPage', async () => {
    const store = createStore();
    const { unmount } = render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/reset-password']}>
          <ResetPasswordPage />
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent(/token is missing/i);
    unmount();

    patchRequestForJsdom();
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes('/auth/csrf/')) {
        return new Response(JSON.stringify({ success: true, message: 'ok', data: { csrf_token: 't' } }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(
        JSON.stringify({ success: true, message: 'Password has been reset successfully.', data: {} }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const user = userEvent.setup();
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/reset-password?token=valid-token']}>
          <ResetPasswordPage />
        </MemoryRouter>
      </Provider>,
    );

    await user.type(screen.getByLabelText(/^new password$/i), 'StrongPass123!');
    await user.type(screen.getByLabelText(/confirm new password/i), 'StrongPass123!');
    await user.click(screen.getByRole('button', { name: /update password/i }));

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/password has been updated/i);
    });

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });

  it('verifies email automatically when token is provided', async () => {
    patchRequestForJsdom();
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url;
      if (url.includes('/auth/csrf/')) {
        return new Response(JSON.stringify({ success: true, message: 'ok', data: { csrf_token: 't' } }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(
        JSON.stringify({ success: true, message: 'Email address verified successfully.', data: { user: {} } }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      );
    });

    const store = createStore();
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/verify-email?token=verify-abc']}>
          <Routes>
            <Route path="/verify-email" element={<VerifyEmailPage />} />
          </Routes>
        </MemoryRouter>
      </Provider>,
    );

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(/email address verified successfully/i);
    });

    fetchMock.mockRestore();
    vi.unstubAllGlobals();
  });
});
