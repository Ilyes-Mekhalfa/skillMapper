/**
 * Hand-written TypeScript types mirroring the backend API contracts.
 * Do not auto-generate — keep in sync with backend/app/schemas/*.
 */

export interface UserRead {
  id: string;
  email: string;
  full_name: string;
  institution_name: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: UserRead;
}

export interface ApiErrorBody {
  error: {
    code: ApiErrorCode;
    message: string;
    details: unknown;
  };
}

/**
 * Known stable error codes from the backend.
 * The `(string & {})` intersection allows unknown codes to still type-check.
 */
export type ApiErrorCode =
  | 'NOT_AUTHENTICATED'
  | 'TOKEN_INVALID'
  | 'TOKEN_EXPIRED'
  | 'INVALID_CREDENTIALS'
  | 'REFRESH_TOKEN_MISSING'
  | 'REFRESH_TOKEN_INVALID'
  | 'REFRESH_TOKEN_EXPIRED'
  | 'REFRESH_TOKEN_REUSED'
  | 'RATE_LIMITED'
  | 'RATE_LIMIT_UNAVAILABLE'
  | 'VALIDATION_ERROR'
  | 'NOT_FOUND'
  | 'CONFLICT'
  | 'ANALYSIS_ALREADY_RUNNING'
  | 'ANALYSIS_NOT_FOUND'
  | 'ANALYSIS_NOT_DONE'
  | 'NETWORK_ERROR'
  | 'TIMEOUT_CLIENT'
  | 'UNKNOWN_ERROR'
  // Phase 9 codes
  | 'ANALYSIS_QUOTA_EXCEEDED'
  | 'FILE_TOO_LARGE'
  | 'FILE_INVALID'
  | 'UNSUPPORTED_MEDIA_TYPE'
  | 'PAYLOAD_TOO_LARGE'
  // Fallback: allow any other string codes from future backend versions
  | (string & Record<never, never>);

export interface RateLimitDetails {
  retry_after: number;
  limit: number;
  window_seconds: number;
  rule: string;
}

export type AnalysisStatus = 'queued' | 'processing' | 'done' | 'failed';

export type AnalysisFailureCode =
  | 'INVALID_PDF'
  | 'EMPTY_TEXT'
  | 'NO_SKILLS_FOUND'
  | 'NO_MARKET_DATA'
  | 'TIMEOUT'
  | 'INTERNAL_ERROR'
  | (string & Record<never, never>);

export interface AnalysisCreated {
  id: string;
  status: AnalysisStatus;
}

export interface AnalysisRead {
  id: string;
  status: AnalysisStatus;
  progress: number;
  current_step: string | null;
  error_code: AnalysisFailureCode | null;
  error_message: string | null;
  institution_name?: string;
  department?: string;
  module_name?: string;
  academic_year?: string;
  field?: string;
  created_at?: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export type Severity = 'critique' | 'important' | 'souhaitable';

export interface AnalysisSkill {
  skill: string;
  category: string;
  demand: number;
}

export interface MissingSkill extends AnalysisSkill {
  severity: Severity;
}

export type OutdatedSkill = AnalysisSkill;

export interface CategoryCoverage {
  category: string;
  coverage: number;
  weight: number;
}

export interface SyllabusSkill {
  skill: string;
  category: string;
  count: number;
  match_types: string[];
  evidence: string[];
}

export interface AnalysisMarketData {
  sources: Record<string, number>;
  synthetic_ads: number;
  date_range: string[];
}

export interface AnalysisMeta {
  field: string;
  institution_name?: string | null;
  module_name: string | null;
  ads_count: number;
  taxonomy_version: string;
  generated_at: string;
  synthetic_data: boolean;
  market_data: AnalysisMarketData;
  gap_scope: 'all' | 'categories_touched';
  scope_categories: string[];
  scope_fallback: boolean;
}

export interface AnalysisSummary {
  gap_rate: number;
  coverage_rate: number;
  syllabus_skills_count: number;
  top_n: number;
}

export interface AnalysisResult {
  meta: AnalysisMeta;
  summary: AnalysisSummary;
  covered: AnalysisSkill[];
  missing: MissingSkill[];
  outdated: OutdatedSkill[];
  by_category: CategoryCoverage[];
  recommendations: string[];
  syllabus_skills: SyllabusSkill[];
}

export interface AnalysisHistorySummary {
  gap_rate: number;
  coverage_rate: number;
}

export interface AnalysisHistoryCategory {
  category: string;
  coverage: number;
}

export interface AnalysisHistoryItem {
  id: string;
  module_name: string;
  department: string;
  academic_year: string;
  field: string;
  status: AnalysisStatus;
  created_at: string;
  finished_at: string | null;
  summary: AnalysisHistorySummary | null;
  by_category: AnalysisHistoryCategory[];
}

export interface AnalysisHistoryPage {
  items: AnalysisHistoryItem[];
  page: number;
  page_size: number;
  total: number;
}
