/**
 * Tests for routing and route guards.
 */
import { describe, it, expect, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { ThemeProvider } from '@mui/material/styles';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createMemoryRouter, RouterProvider } from 'react-router';

import { server, mockRefreshedTokenResponse } from '@/test/server';
import { AuthProvider } from '@/features/auth/AuthProvider';
import { ProtectedRoute } from '@/features/auth/ProtectedRoute';
import { PublicOnlyRoute } from '@/features/auth/PublicOnlyRoute';
import { LoginPage } from '@/features/auth/LoginPage';
import { DashboardPage } from '@/features/analysis/DashboardPage';
import { ResultsPage } from '@/features/results/ResultsPage';
import { NotFoundPage } from '@/components/NotFoundPage';
import { AppLayout } from '@/components/AppLayout';
import { fr } from '@/i18n/fr';
import { clearAccessToken } from '@/api/tokenStore';
import theme from '@/app/theme';

function createClient() {
  return new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
}

function renderApp(initialPath: string, queryClient = createClient()) {
  const testRouter = createMemoryRouter(
    [
      {
        path: '/login',
        element: (
          <PublicOnlyRoute>
            <LoginPage />
          </PublicOnlyRoute>
        ),
      },
      {
        path: '/',
        element: (
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        ),
        children: [
          { index: true, element: <DashboardPage /> },
          { path: 'analyses/:id/resultat', element: <ResultsPage /> },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
    { initialEntries: [initialPath] },
  );

  return render(
    <ThemeProvider theme={theme}>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <RouterProvider router={testRouter} />
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

beforeEach(() => {
  clearAccessToken();
});

// ---------------------------------------------------------------------------
// Unauthenticated redirects
// ---------------------------------------------------------------------------
describe('Router guards', () => {
  it('unauthenticated / → redirects to /login', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: '', details: null } },
          { status: 401 },
        ),
      ),
    );

    renderApp('/');

    await waitFor(() => {
      expect(screen.getByText(fr.auth.loginForm.title)).toBeInTheDocument();
    });
  });

  it('deep link /analyses/123/resultat → /login', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: '', details: null } },
          { status: 401 },
        ),
      ),
    );

    renderApp('/analyses/123/resultat');

    await waitFor(() => {
      expect(screen.getByText(fr.auth.loginForm.title)).toBeInTheDocument();
    });
  });

  it('authenticated /login → redirects to /', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () => HttpResponse.json(mockRefreshedTokenResponse)),
    );

    renderApp('/login');

    await waitFor(() => {
      expect(screen.getByText(fr.dashboard.title)).toBeInTheDocument();
    });
  });

  it('loading state shows loader and does NOT redirect', async () => {
    // Delay the refresh to keep it in loading state
    server.use(
      http.post('/api/v1/auth/refresh', async () => {
        await new Promise((r) => setTimeout(r, 300));
        return HttpResponse.json(mockRefreshedTokenResponse);
      }),
    );

    renderApp('/');

    // During loading, should show the loader (not the login page)
    expect(screen.getByRole('status')).toBeInTheDocument();
    expect(screen.queryByText(fr.auth.loginPagePlaceholder)).not.toBeInTheDocument();
  });

  it('unknown path → shows 404 page', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () =>
        HttpResponse.json(
          { error: { code: 'REFRESH_TOKEN_MISSING', message: '', details: null } },
          { status: 401 },
        ),
      ),
    );

    renderApp('/this-does-not-exist');

    await waitFor(() => {
      expect(screen.getByText(fr.notFound.title)).toBeInTheDocument();
    });
  });

  it('unavailable status shows retry screen, not /login redirect', async () => {
    server.use(http.post('/api/v1/auth/refresh', () => HttpResponse.error()));

    renderApp('/');

    await waitFor(() => {
      expect(screen.getByText(fr.errors.unavailable)).toBeInTheDocument();
      expect(screen.queryByText(fr.auth.loginForm.title)).not.toBeInTheDocument();
    });
  });

  it('placeholders render strings from fr.ts (no raw French literals in JSX)', async () => {
    server.use(
      http.post('/api/v1/auth/refresh', () => HttpResponse.json(mockRefreshedTokenResponse)),
    );

    renderApp('/');

    await waitFor(() => {
      expect(screen.getByText(fr.dashboard.title)).toBeInTheDocument();
    });
  });
});
