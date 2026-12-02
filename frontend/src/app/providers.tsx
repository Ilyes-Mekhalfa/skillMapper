/**
 * Providers — wraps the app with all context providers in the specified order.
 * Order (spec §3.5):
 *   React.StrictMode → ThemeProvider + CssBaseline → QueryClientProvider
 *   → AuthProvider → RouterProvider
 * Wrapped in ErrorBoundary at the top level.
 */
import React from 'react';
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RouterProvider } from 'react-router';

import theme from '@/app/theme';
import { router } from '@/app/router';
import { AuthProvider } from '@/features/auth/AuthProvider';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { ApiError } from '@/api/errors';

/** TanStack Query client with sane defaults (spec §3.5). */
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) => {
        // Never retry on 4xx errors; allow 1 retry otherwise.
        if (
          error instanceof ApiError &&
          error.status !== null &&
          error.status >= 400 &&
          error.status < 500
        ) {
          return false;
        }
        return failureCount < 1;
      },
      refetchOnWindowFocus: false,
    },
    mutations: {
      retry: false,
    },
  },
});

export function Providers() {
  return (
    <ErrorBoundary>
      <React.StrictMode>
        <ThemeProvider theme={theme}>
          <CssBaseline />
          <QueryClientProvider client={queryClient}>
            <AuthProvider>
              <RouterProvider router={router} />
            </AuthProvider>
          </QueryClientProvider>
        </ThemeProvider>
      </React.StrictMode>
    </ErrorBoundary>
  );
}
