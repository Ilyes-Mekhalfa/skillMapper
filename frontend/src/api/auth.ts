/**
 * Auth API — thin typed wrappers over the backend /auth endpoints.
 * All paths are relative to VITE_API_BASE_URL (e.g. /api/v1).
 */
import { apiClient, refreshAccessToken } from '@/api/client';
import type { TokenResponse, UserRead } from '@/types/api';

export async function login(email: string, password: string): Promise<TokenResponse> {
  const response = await apiClient.post<TokenResponse>('/auth/login', { email, password });
  return response.data;
}

export async function logout(): Promise<void> {
  await apiClient.post('/auth/logout');
}

export async function fetchMe(): Promise<UserRead> {
  const response = await apiClient.get<UserRead>('/auth/me');
  return response.data;
}

// Re-export for convenience; AuthProvider uses this directly.
export { refreshAccessToken as refresh };
