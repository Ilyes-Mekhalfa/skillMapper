/**
 * Analyses API — typed wrappers over /analyses endpoints.
 * All requests go through apiClient (inherits auth refresh & error normalization).
 */
import { apiClient } from '@/api/client';
import { ApiError } from '@/api/errors';
import type {
  AnalysisCreated,
  AnalysisHistoryPage,
  AnalysisRead,
  AnalysisResult,
} from '@/types/api';

/** Raised timeout for 10 MB PDF uploads on slow links (120 s). */
export const UPLOAD_TIMEOUT_MS = 120_000;

export const analysisKeys = {
  all: ['analyses'] as const,
  detail: (id: string) => ['analyses', id] as const,
  active: () => ['analyses', 'active'] as const,
  result: (id: string) => ['analyses', id, 'result'] as const,
  history: () => ['analyses', 'history'] as const,
};
export const REPORT_DOWNLOAD_TIMEOUT_MS = 60_000;

export interface CreateAnalysisOptions {
  onUploadProgress?: (percent: number) => void;
  signal?: AbortSignal;
}

export interface ListAnalysesOptions {
  page: number;
  pageSize: number;
  signal?: AbortSignal;
}

export async function listAnalyses({
  page,
  pageSize,
  signal,
}: ListAnalysesOptions): Promise<AnalysisHistoryPage> {
  const response = await apiClient.get<AnalysisHistoryPage>('/analyses', {
    params: { page, page_size: pageSize },
    signal,
  });
  return response.data;
}

/**
 * Submit a new syllabus analysis (multipart/form-data).
 * Do NOT set Content-Type manually; the browser adds the multipart boundary.
 */
export async function createAnalysis(
  formData: FormData,
  options: CreateAnalysisOptions = {},
): Promise<AnalysisCreated> {
  const response = await apiClient.post<AnalysisCreated>('/analyses', formData, {
    timeout: UPLOAD_TIMEOUT_MS,
    signal: options.signal,
    onUploadProgress: (event) => {
      if (options.onUploadProgress && event.total && event.total > 0) {
        const pct = Math.min(100, Math.round((event.loaded * 100) / event.total));
        options.onUploadProgress(pct);
      }
    },
  });
  return response.data;
}

/** Fetch the current status and progress of an analysis by id. */
export async function getAnalysis(id: string): Promise<AnalysisRead> {
  const response = await apiClient.get<AnalysisRead>(`/analyses/${encodeURIComponent(id)}`);
  return response.data;
}

/**
 * Fetch the user's currently running analysis, if any.
 * Normalizes 204 No Content, empty body, or 404 Not Found to null.
 */
export async function getActiveAnalysis(): Promise<AnalysisRead | null> {
  try {
    const response = await apiClient.get<AnalysisRead | null>('/analyses/active');
    if (response.status === 204 || !response.data) {
      return null;
    }
    return response.data;
  } catch (err: unknown) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }
    throw err;
  }
}

export async function getAnalysisResult(id: string): Promise<AnalysisResult> {
  const response = await apiClient.get<AnalysisResult>(
    `/analyses/${encodeURIComponent(id)}/result`,
  );
  return response.data;
}

export interface ReportDownload {
  blob: Blob;
  filename: string | null;
}

function stripControlCharacters(value: string): string {
  return Array.from(value)
    .filter((character) => {
      const code = character.charCodeAt(0);
      return code > 31 && code !== 127;
    })
    .join('');
}

function filenameFromDisposition(value: string | null): string | null {
  if (!value) return null;
  const utfMatch = value.match(/filename\*=UTF-8''([^;]+)/i);
  if (utfMatch?.[1]) {
    try {
      return stripControlCharacters(decodeURIComponent(utfMatch[1]));
    } catch {
      return null;
    }
  }
  const match = value.match(/filename="?([^";]+)"?/i);
  return match?.[1] ? stripControlCharacters(match[1]) : null;
}

export async function downloadReport(id: string): Promise<ReportDownload> {
  const response = await apiClient.get<Blob>(`/analyses/${encodeURIComponent(id)}/report`, {
    responseType: 'blob',
    timeout: REPORT_DOWNLOAD_TIMEOUT_MS,
  });
  const contentType = String(response.headers['content-type'] ?? '').toLowerCase();
  if (!contentType.startsWith('application/pdf') || response.data.type === 'text/html') {
    throw new ApiError({
      status: response.status,
      code: 'INVALID_REPORT_RESPONSE',
      message: 'Le serveur n’a pas renvoyé un fichier PDF valide.',
    });
  }
  const disposition = String(response.headers['content-disposition'] ?? '');
  return {
    blob: response.data,
    filename: filenameFromDisposition(disposition),
  };
}
