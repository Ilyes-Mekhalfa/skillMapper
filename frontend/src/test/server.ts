/**
 * MSW server + default request handlers.
 * All tests run against these; individual tests can add/override via
 * server.use(...) which is reset by afterEach in setup.ts.
 */
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

import type { TokenResponse, UserRead } from '@/types/api';

// ---------------------------------------------------------------------------
// Default fixture data
// ---------------------------------------------------------------------------
export const mockUser: UserRead = {
  id: '59d5e0e6-927f-4efb-9700-ed678cb28f9d',
  email: 'admin@example.com',
  full_name: 'SkillMapper Admin',
  institution_name: 'ESI-SBA',
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
};

export const mockTokenResponse: TokenResponse = {
  access_token: 'mock-access-token-v1',
  token_type: 'bearer',
  expires_in: 900,
  user: mockUser,
};

export const mockRefreshedTokenResponse: TokenResponse = {
  access_token: 'mock-access-token-v2',
  token_type: 'bearer',
  expires_in: 900,
  user: mockUser,
};

// ---------------------------------------------------------------------------
// Default handlers
// ---------------------------------------------------------------------------
export const handlers = [
  // POST /api/v1/auth/login — success
  http.post('/api/v1/auth/login', () => {
    return HttpResponse.json(mockTokenResponse);
  }),

  // POST /api/v1/auth/refresh — success by default
  http.post('/api/v1/auth/refresh', () => {
    return HttpResponse.json(mockRefreshedTokenResponse);
  }),

  // POST /api/v1/auth/logout — success
  http.post('/api/v1/auth/logout', () => {
    return new HttpResponse(null, { status: 204 });
  }),

  // GET /api/v1/auth/me — success
  http.get('/api/v1/auth/me', () => {
    return HttpResponse.json(mockUser);
  }),
];

export const server = setupServer(...handlers);
