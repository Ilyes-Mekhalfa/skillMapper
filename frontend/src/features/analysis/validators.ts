/**
 * Pure validation functions for the analysis form and PDF upload.
 */
import {
  ACADEMIC_YEAR_PATTERN,
  ACCEPTED_PDF_EXT,
  ACCEPTED_PDF_MIME,
  FIELD_MAX_LENGTHS,
  MAX_UPLOAD_BYTES,
} from '@/features/analysis/constants';
import { fr } from '@/i18n/fr';

export function validateRequiredText(raw: string, maxLength: number): string | null {
  const trimmed = raw.trim();
  if (trimmed.length === 0) {
    return fr.dashboard.validation.required;
  }
  if (trimmed.length > maxLength) {
    return fr.dashboard.validation.tooLong(maxLength);
  }
  return null;
}

/**
 * Validate academic year: YYYY-YYYY with consecutive years (e.g. 2026-2027).
 */
export function validateAcademicYear(raw: string): string | null {
  const trimmed = raw.trim();
  if (trimmed.length === 0) {
    return fr.dashboard.validation.required;
  }
  if (trimmed.length > FIELD_MAX_LENGTHS.academic_year) {
    return fr.dashboard.validation.tooLong(FIELD_MAX_LENGTHS.academic_year);
  }
  const match = ACADEMIC_YEAR_PATTERN.exec(trimmed);
  if (!match || !match[1] || !match[2]) {
    return fr.dashboard.validation.academicYearFormat;
  }
  const startYear = parseInt(match[1], 10);
  const endYear = parseInt(match[2], 10);
  if (endYear !== startYear + 1) {
    return fr.dashboard.validation.academicYearFormat;
  }
  return null;
}

/**
 * Client-side PDF validation: extension AND MIME, non-empty, <= 10 MB.
 * Page count and magic bytes are checked server-side (spec §6).
 */
export function validatePdfFile(file: File | null): string | null {
  if (!file) {
    return fr.dashboard.upload.errors.required;
  }
  const hasPdfExt = file.name.toLowerCase().endsWith(ACCEPTED_PDF_EXT);
  const hasPdfMime = file.type === ACCEPTED_PDF_MIME;
  if (!hasPdfExt || !hasPdfMime) {
    return fr.dashboard.upload.errors.invalidType;
  }
  if (file.size === 0) {
    return fr.dashboard.upload.errors.emptyFile;
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return fr.dashboard.upload.errors.tooLarge;
  }
  return null;
}
