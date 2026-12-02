/**
 * Test render helpers — wraps components with all providers using a MemoryRouter.
 */
import React from 'react';
import { render, type RenderResult } from '@testing-library/react';
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Routes, Route } from 'react-router';

import theme from '@/app/theme';
import { AuthProvider } from '@/features/auth/AuthProvider';

/** Create a test QueryClient that never retries. */
export function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

interface RenderWithProvidersOptions {
  initialEntries?: string[];
  queryClient?: QueryClient;
  route?: string;
}

/**
 * Render a component inside all providers with a MemoryRouter.
 * Uses AuthProvider so tests that need auth context work correctly.
 */
export function renderWithProviders(
  ui: React.ReactElement,
  {
    initialEntries = ['/'],
    queryClient = createTestQueryClient(),
  }: RenderWithProvidersOptions = {},
): RenderResult & { queryClient: QueryClient } {
  function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={initialEntries}>
            <AuthProvider>{children}</AuthProvider>
          </MemoryRouter>
        </QueryClientProvider>
      </ThemeProvider>
    );
  }

  const result = render(ui, { wrapper: Wrapper });
  return Object.assign(result, { queryClient });
}

/**
 * Render a full router setup with routes — for testing routing/guards.
 */
export function renderWithRouter(
  routes: { path: string; element: React.ReactElement }[],
  {
    initialEntries = ['/'],
    queryClient = createTestQueryClient(),
  }: RenderWithProvidersOptions = {},
): RenderResult {
  function Wrapper() {
    return (
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={initialEntries}>
            <AuthProvider>
              <Routes>
                {routes.map(({ path, element }) => (
                  <Route key={path} path={path} element={element} />
                ))}
              </Routes>
            </AuthProvider>
          </MemoryRouter>
        </QueryClientProvider>
      </ThemeProvider>
    );
  }

  return render(<Wrapper />);
}
