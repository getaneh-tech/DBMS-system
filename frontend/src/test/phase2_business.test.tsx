import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import { MemoryRouter } from 'react-router-dom';
import { baseApi } from '@/api/baseApi';
import { BusinessRegisterPage } from '@/pages/business/BusinessRegisterPage';
import { AcceptInvitationPage } from '@/pages/business/AcceptInvitationPage';
import authReducer, { type AuthState } from '@/store/authSlice';
import themeReducer from '@/store/themeSlice';

function createStore(authOverride?: Partial<AuthState>) {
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

describe('Phase 2 Frontend Onboarding & Invitations', () => {
  it('validates required business registration fields', async () => {
    const user = userEvent.setup();
    const store = createStore({ isAuthenticated: true });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/register-business']}>
          <BusinessRegisterPage />
        </MemoryRouter>
      </Provider>,
    );

    await user.click(screen.getByRole('button', { name: /submit for verification/i }));
    expect(await screen.findByText(/legal business name is required/i)).toBeInTheDocument();
    expect(await screen.findByText(/display name is required/i)).toBeInTheDocument();
    expect(await screen.findByText(/select a business category/i)).toBeInTheDocument();
  });

  it('shows missing token error on AcceptInvitationPage', () => {
    const store = createStore({ isAuthenticated: true });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/accept-invitation']}>
          <AcceptInvitationPage />
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent(/invitation token is missing/i);
  });

  it('prompts unauthenticated users to sign in before accepting invitation', () => {
    const store = createStore({ isAuthenticated: false });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={['/accept-invitation?token=abc123']}>
          <AcceptInvitationPage />
        </MemoryRouter>
      </Provider>,
    );
    expect(screen.getByText(/please sign in/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /sign in/i })).toBeInTheDocument();
  });
});
