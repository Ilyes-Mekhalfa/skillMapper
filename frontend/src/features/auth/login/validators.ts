/**
 * Pure validation functions for the login form.
 * Mirrors backend/app/schemas/auth.py constraints (email max 320, password max 1024).
 */
import { fr } from '@/i18n/fr';

export const MAX_EMAIL_LENGTH = 320;
export const MAX_PASSWORD_LENGTH = 1024;

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/**
 * Validate email: trimmed before checking required & format.
 * Does NOT lowercase (backend normalizes).
 */
export function validateEmail(rawEmail: string): string | null {
  const trimmed = rawEmail.trim();
  if (trimmed.length === 0) {
    return fr.auth.loginForm.validation.emailRequired;
  }
  if (trimmed.length > MAX_EMAIL_LENGTH || !EMAIL_PATTERN.test(trimmed)) {
    return fr.auth.loginForm.validation.emailInvalid;
  }
  return null;
}

/**
 * Validate password: NEVER trimmed or altered.
 * No strength rules on login (only required + backend max length).
 */
export function validatePassword(password: string): string | null {
  if (password.length === 0) {
    return fr.auth.loginForm.validation.passwordRequired;
  }
  if (password.length > MAX_PASSWORD_LENGTH) {
    return fr.auth.loginForm.validation.passwordTooLong;
  }
  return null;
}
