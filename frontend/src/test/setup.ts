/**
 * Vitest global setup.
 * Starts the MSW server before all tests and resets/closes it properly.
 * Imports jest-dom matchers for DOM assertions.
 */
import '@testing-library/jest-dom';
import { afterAll, afterEach, beforeAll } from 'vitest';

import { server } from '@/test/server';

// Start MSW server before all tests; fail on unhandled requests.
beforeAll(() => {
  server.listen({ onUnhandledRequest: 'error' });
});

// Reset handlers and token store after each test.
afterEach(() => {
  server.resetHandlers();
  // Reset token store between tests.
  void import('@/api/tokenStore').then(({ clearAccessToken }) => clearAccessToken());
});

afterAll(() => {
  server.close();
});
