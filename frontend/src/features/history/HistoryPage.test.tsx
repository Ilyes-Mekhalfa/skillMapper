import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { ThemeProvider } from '@mui/material/styles';
import { http, HttpResponse } from 'msw';
import { MemoryRouter } from 'react-router';
import { describe, expect, it } from 'vitest';

import theme from '@/app/theme';
import { server } from '@/test/server';

import { HistoryPage } from './HistoryPage';

function renderHistoryPage() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <ThemeProvider theme={theme}>
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <HistoryPage />
        </MemoryRouter>
      </QueryClientProvider>
    </ThemeProvider>,
  );
}

describe('HistoryPage', () => {
  it('loads additional pages and links each row to its result', async () => {
    const requestedPages: string[] = [];
    server.use(
      http.get('/api/v1/analyses', ({ request }) => {
        const page = new URL(request.url).searchParams.get('page') ?? '1';
        requestedPages.push(page);
        const isFirstPage = page === '1';
        return HttpResponse.json({
          items: [
            {
              id: isFirstPage ? 'analysis-1' : 'analysis-2',
              module_name: isFirstPage ? 'Bases de données' : 'Systèmes',
              department: 'Informatique',
              academic_year: '2026-2027',
              field: 'it',
              status: 'done',
              created_at: '2026-12-01T10:00:00Z',
              finished_at: '2026-12-01T10:00:45Z',
              summary: { gap_rate: 0.41, coverage_rate: 0.59 },
              by_category: [{ category: 'Web', coverage: 0.45 }],
            },
          ],
          page: Number(page),
          page_size: 10,
          total: 11,
        });
      }),
    );
    renderHistoryPage();

    const firstItem = await screen.findByText('Bases de données');
    expect(firstItem.closest('a')).toHaveAttribute('href', '/analyses/analysis-1/resultat');
    expect(screen.getByText('Moyenne')).toBeInTheDocument();
    expect(screen.getByText('Couverture par catégorie')).toBeInTheDocument();
    expect(screen.getByText('Web')).toBeInTheDocument();
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '45');
    fireEvent.click(screen.getByRole('button', { name: 'Charger plus' }));

    expect(await screen.findByText('Systèmes')).toBeInTheDocument();
    await waitFor(() => expect(requestedPages).toEqual(['1', '2']));
  });

  it('shows the French empty state', async () => {
    server.use(
      http.get('/api/v1/analyses', () =>
        HttpResponse.json({
          items: [],
          page: 1,
          page_size: 10,
          total: 0,
        }),
      ),
    );
    renderHistoryPage();

    expect(await screen.findByText('Aucune analyse pour le moment')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Lancer une analyse' })).toHaveAttribute('href', '/');
  });

  it('lets the user retry after an initial load error', async () => {
    let requestCount = 0;
    server.use(
      http.get('/api/v1/analyses', () => {
        requestCount += 1;
        if (requestCount === 1) {
          return HttpResponse.json(
            { error: { code: 'INTERNAL_ERROR', message: 'Unavailable', details: null } },
            { status: 500 },
          );
        }
        return HttpResponse.json({
          items: [],
          page: 1,
          page_size: 10,
          total: 0,
        });
      }),
    );
    renderHistoryPage();

    expect(
      await screen.findByText('Impossible de charger l’historique. Vérifiez votre connexion.'),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Réessayer' }));

    expect(await screen.findByText('Aucune analyse pour le moment')).toBeInTheDocument();
    expect(requestCount).toBe(2);
  });
});
