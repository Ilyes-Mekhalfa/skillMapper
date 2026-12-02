/**
 * Resolves the post-login redirect path from router location state.
 * Only allows internal paths starting with a single '/' (prevents open redirects).
 * Never redirects back to /login.
 */
interface LocationLike {
  pathname?: unknown;
  search?: unknown;
  hash?: unknown;
}

function isObject(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null;
}

export function resolvePostLoginPath(state: unknown): string {
  if (!isObject(state) || !isObject(state['from'])) {
    return '/dashboard';
  }

  const from = state['from'] as LocationLike;
  const pathname = typeof from.pathname === 'string' ? from.pathname : '';

  // Must start with a single '/' (not '//' and no scheme)
  if (!pathname.startsWith('/') || pathname.startsWith('//')) {
    return '/dashboard';
  }

  // Never redirect back to /login
  if (pathname === '/login' || pathname.startsWith('/login/')) {
    return '/dashboard';
  }

  const search = typeof from.search === 'string' ? from.search : '';
  const hash = typeof from.hash === 'string' ? from.hash : '';

  if (pathname === '/') {
    return `/dashboard${search}${hash}`;
  }

  return `${pathname}${search}${hash}`;
}
