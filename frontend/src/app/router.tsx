/**
 * React Router — data-router API (createBrowserRouter).
 * Routes (spec §3.10 / §11.1):
 *   /login                       PublicOnlyRoute  → LoginPage
 *   /                            LandingPage
 *   /dashboard                   ProtectedRoute   → AppLayout → DashboardPage
 *   /analyses/:id/resultat       ProtectedRoute   → AppLayout → ResultsPage
 *   *                            none             → NotFoundPage
 */
import { lazy, Suspense } from 'react';
import { createBrowserRouter } from 'react-router';

import { LoginPage } from '@/features/auth/LoginPage';
import { DashboardPage } from '@/features/analysis/DashboardPage';
import { LandingPage } from '@/features/landing/LandingPage';
import { ProtectedRoute } from '@/features/auth/ProtectedRoute';
import { PublicOnlyRoute } from '@/features/auth/PublicOnlyRoute';
import { AppLayout } from '@/components/AppLayout';
import { NotFoundPage } from '@/components/NotFoundPage';
import { FullPageLoader } from '@/components/FullPageLoader';

const ResultsPage = lazy(() =>
  import('@/features/results/ResultsPage').then((module) => ({
    default: module.ResultsPage,
  })),
);

const HistoryPage = lazy(() =>
  import('@/features/history/HistoryPage').then((module) => ({
    default: module.HistoryPage,
  })),
);

export const router = createBrowserRouter([
  {
    path: '/',
    element: <LandingPage />,
  },
  {
    path: '/login',
    element: (
      <PublicOnlyRoute>
        <LoginPage />
      </PublicOnlyRoute>
    ),
  },
  {
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        path: 'dashboard',
        element: <DashboardPage />,
      },
      {
        path: 'historique',
        element: (
          <Suspense fallback={<FullPageLoader />}>
            <HistoryPage />
          </Suspense>
        ),
      },
      {
        path: 'analyses/:id/resultat',
        element: (
          <Suspense fallback={<FullPageLoader />}>
            <ResultsPage />
          </Suspense>
        ),
      },
    ],
  },
  {
    path: '*',
    element: <NotFoundPage />,
  },
]);
