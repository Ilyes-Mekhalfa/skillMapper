/**
 * Tests for AuthProvider (src/features/auth/AuthProvider.tsx)
 */
import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { ThemeProvider } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router';

import { server, mockTokenResponse, mockRefreshedTokenResponse } from '@/test/server';
import { AuthProvider } from '@/features/auth/AuthProvider';
import { useAuth } from '@/features/auth/useAuth';
import { clearAccessToken, getAccessToken } from '@/api/tokenStore';
import theme from '@/app/theme';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
function createClient() {
  return new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
}

interface WrapperProps {
  children: React.ReactNode;
  queryClient?: QueryClient;
}

function Wrapper({ children, queryClient = createClient() }: WrapperProps) {
  return (
    <ThemeProvider theme={theme}>
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <AuthProvider>{children}</AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

function StatusDisplay() {
  const { status, user, sessionExpired } = useAuth();
  return (
    <div>
      <span data-testid="status">{status}</span>
      <span data-testid="user">{user?.full_name ?? 'none'}</span>
      <span data-testid="expired">{String(sessionExpired)}</span>
    </div>
  );
}

// Reset token between tests
beforeEach(() => {
  clearAccessToken();
});

// ---------------------------------------------------------------------------
// Bootstrap
// ---------------------------------------------------------------------------
describe('AuthProvider bootstrap', () => {
  it('bootstrap success → authenticated, user available', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () => HttpResponse.json(mockRefreshedTokenResponse)),
    );

    render(<StatusDisplay />, { wrapper: Wrapper });

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('authenticated');
    });
    expect(screen.getByTestId('user').textContent).toBe(mockRefreshedTokenResponse.user.full_name);
  });

  it('bootstrap 401 REFRESH_TOKEN_MISSING → unauthenticated with no error', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: 'Jeton manquant.', details: null } },
          { status: 401 },
        ),
      ),
    );

    render(<StatusDisplay />, { wrapper: Wrapper });

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('unauthenticated');
    });
    expect(screen.getByTestId('user').textContent).toBe('none');
    expect(screen.getByTestId('expired').textContent).toBe('false');
  });

  it('bootstrap network error → unavailable', async () => {
    server.use(http.post('/api/v1/auth/refresh', () => HttpResponse.error()));

    render(<StatusDisplay />, { wrapper: Wrapper });

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('unavailable');
    });
  });

  it('retryBootstrap() after unavailable → recovers to authenticated', async () => {
    let callCount = 0;
    server.use(
      http.post('/api/v1/auth/refresh', () => {
        callCount++;
        if (callCount === 1) return HttpResponse.error();
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    function RetryUI() {
      const { status, retryBootstrap } = useAuth();
      return (
        <div>
          <span data-testid="status">{status}</span>
          <button onClick={retryBootstrap}>Retry</button>
        </div>
      );
    }

    render(<RetryUI />, { wrapper: Wrapper });

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('unavailable');
    });

    await userEvent.click(screen.getByText('Retry'));

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('authenticated');
    });
  });

  it('StrictMode: renders under React.StrictMode and sends exactly one refresh request', async () => {
    let refreshCount = 0;
    server.use(
      http.post('/api/v1/auth/refresh', () => {
        refreshCount++;
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    render(
      <React.StrictMode>
        <Wrapper>
          <StatusDisplay />
        </Wrapper>
      </React.StrictMode>,
    );

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('authenticated');
    });

    expect(refreshCount).toBe(1);
  });
});

// ---------------------------------------------------------------------------
// login / logout
// ---------------------------------------------------------------------------
describe('AuthProvider login/logout', () => {
  it('login() sets user + token in memory', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: '', details: null } },
          { status: 401 },
        ),
      ),
      http.post('/api/v1/auth/login', () => HttpResponse.json(mockTokenResponse)),
    );

    function LoginUI() {
      const { status, login } = useAuth();
      return (
        <div>
          <span data-testid="status">{status}</span>
          <button onClick={() => void login('x@x.com', 'pass')}>Login</button>
        </div>
      );
    }

    render(<LoginUI />, { wrapper: Wrapper });

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('unauthenticated');
    });

    await userEvent.click(screen.getByText('Login'));

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('authenticated');
    });
    expect(getAccessToken()).toBe(mockTokenResponse.access_token);
  });

  it('login() failure throws ApiError with code INVALID_CREDENTIALS', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: '', details: null } },
          { status: 401 },
        ),
      ),
      http.post('/api/v1/auth/login', () =>
        HttpResponse.json(
          {
            error: {
              code: 'INVALID_CREDENTIALS',
              message: 'Identifiants invalides.',
              details: null,
            },
          },
          { status: 401 },
        ),
      ),
    );

    let caughtCode: string | undefined;

    function LoginUI() {
      const { login } = useAuth();
      return (
        <button
          onClick={async () => {
            try {
              await login('x@x.com', 'wrong');
            } catch (e) {
              const { ApiError: AE } = await import('@/api/errors');
              if (e instanceof AE) caughtCode = e.code;
            }
          }}
        >
          Login
        </button>
      );
    }

    render(<LoginUI />, { wrapper: Wrapper });
    await userEvent.click(screen.getByText('Login'));
    await waitFor(() => expect(caughtCode).toBe('INVALID_CREDENTIALS'));
  });

  it('logout() calls the API and clears state', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () => HttpResponse.json(mockRefreshedTokenResponse)),
      http.post('/api/v1/auth/logout', () => new HttpResponse(null, { status: 204 })),
    );

    function LogoutUI() {
      const { status, logout } = useAuth();
      return (
        <div>
          <span data-testid="status">{status}</span>
          <button onClick={() => void logout()}>Logout</button>
        </div>
      );
    }

    render(<LogoutUI />, { wrapper: Wrapper });

    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('authenticated'));
    await userEvent.click(screen.getByText('Logout'));
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('unauthenticated'));
    expect(getAccessToken()).toBeNull();
  });

  it('logout() still clears state when the API call fails', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () => HttpResponse.json(mockRefreshedTokenResponse)),
      http.post('/api/v1/auth/logout', () => HttpResponse.error()),
    );

    function LogoutUI() {
      const { status, logout } = useAuth();
      return (
        <div>
          <span data-testid="status">{status}</span>
          <button onClick={() => void logout()}>Logout</button>
        </div>
      );
    }

    render(<LogoutUI />, { wrapper: Wrapper });

    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('authenticated'));
    await userEvent.click(screen.getByText('Logout'));
    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('unauthenticated'));
    expect(getAccessToken()).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// No persistence
// ---------------------------------------------------------------------------
describe('No persistence', () => {
  it('after login, localStorage and sessionStorage are empty', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: '', details: null } },
          { status: 401 },
        ),
      ),
      http.post('/api/v1/auth/login', () => HttpResponse.json(mockTokenResponse)),
    );

    const lsSpy = vi.spyOn(Storage.prototype, 'setItem');

    function LoginUI() {
      const { login } = useAuth();
      return <button onClick={() => void login('x@x.com', 'pass')}>Login</button>;
    }

    render(<LoginUI />, { wrapper: Wrapper });
    await userEvent.click(screen.getByText('Login'));

    await act(async () => {
      await new Promise<void>((r) => setTimeout(r, 50));
    });

    // No token strings should appear in storage
    const tokenCalls = lsSpy.mock.calls.filter(
      ([, v]) => typeof v === 'string' && v.includes('mock-access-token'),
    );
    expect(tokenCalls).toHaveLength(0);
  });
});

// ---------------------------------------------------------------------------
// Session-expired event
// ---------------------------------------------------------------------------
describe('session-expired event', () => {
  it('session-expired event → unauthenticated + sessionExpired true', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () => HttpResponse.json(mockRefreshedTokenResponse)),
    );

    render(<StatusDisplay />, { wrapper: Wrapper });

    await waitFor(() => expect(screen.getByTestId('status').textContent).toBe('authenticated'));

    // Simulate session-expired by firing the event from client.ts
    const { onSessionExpired } = await import('@/api/client');
    // We can't directly fire emitSessionExpired, so we test via onSessionExpired listener.
    // Instead, trigger it by having a 401 refresh fail.
    server.use(
      http.get('/api/v1/protected', () =>
        HttpResponse.json(
          { error: { code: 'TOKEN_EXPIRED', message: '', details: null } },
          { status: 401 },
        ),
      ),
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_EXPIRED', message: '', details: null } },
          { status: 401 },
        ),
      ),
    );

    const { apiClient } = await import('@/api/client');
    await expect(apiClient.get('/protected')).rejects.toBeDefined();

    await waitFor(() => {
      expect(screen.getByTestId('status').textContent).toBe('unauthenticated');
      expect(screen.getByTestId('expired').textContent).toBe('true');
    });

    void onSessionExpired; // suppress unused warning
  });
});
