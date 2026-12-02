/**
 * useLoginForm — state machine for the login form.
 * Handles validation, double-submit guard, focus management,
 * error normalization, and 429 countdown integration.
 */
import { useCallback, useRef, useState } from 'react';

import { useAuth } from '@/features/auth/useAuth';
import { ApiError, getErrorMessage } from '@/api/errors';
import { fr } from '@/i18n/fr';
import { validateEmail, validatePassword } from '@/features/auth/login/validators';
import { useCountdown } from '@/hooks/useCountdown';

const DEFAULT_RATE_LIMIT_SECONDS = 60;

export interface FieldErrors {
  email: string | null;
  password: string | null;
}

export function useLoginForm() {
  const { login } = useAuth();
  const countdown = useCountdown();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({
    email: null,
    password: null,
  });
  const [touched, setTouched] = useState<{ email: boolean; password: boolean }>({
    email: false,
    password: false,
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [liveAnnouncement, setLiveAnnouncement] = useState<string>('');

  const inFlightRef = useRef(false);
  const emailInputRef = useRef<HTMLInputElement | null>(null);
  const passwordInputRef = useRef<HTMLInputElement | null>(null);

  const handleEmailChange = useCallback(
    (value: string) => {
      setEmail(value);
      if (touched.email) {
        setFieldErrors((prev) => ({ ...prev, email: validateEmail(value) }));
      }
    },
    [touched.email],
  );

  const handlePasswordChange = useCallback(
    (value: string) => {
      setPassword(value);
      if (touched.password) {
        setFieldErrors((prev) => ({ ...prev, password: validatePassword(value) }));
      }
    },
    [touched.password],
  );

  const handleEmailBlur = useCallback(() => {
    if (touched.email) {
      setFieldErrors((prev) => ({ ...prev, email: validateEmail(email) }));
    }
  }, [email, touched.email]);

  const handlePasswordBlur = useCallback(() => {
    if (touched.password) {
      setFieldErrors((prev) => ({ ...prev, password: validatePassword(password) }));
    }
  }, [password, touched.password]);

  const toggleShowPassword = useCallback(() => {
    setShowPassword((prev) => !prev);
  }, []);

  const handleSubmit = useCallback(
    async (e: React.FormEvent<HTMLFormElement>) => {
      e.preventDefault();

      // Guard against double-click / double-Enter re-entry
      if (inFlightRef.current || countdown.isActive) {
        return;
      }

      const emailErr = validateEmail(email);
      const passwordErr = validatePassword(password);

      setTouched({ email: true, password: true });
      setFieldErrors({ email: emailErr, password: passwordErr });

      if (emailErr || passwordErr) {
        if (emailErr) {
          emailInputRef.current?.focus();
        } else if (passwordErr) {
          passwordInputRef.current?.focus();
        }
        return;
      }

      inFlightRef.current = true;
      setIsSubmitting(true);
      setServerError(null);
      countdown.dismissEnded();

      try {
        await login(email.trim(), password);
        // On success: keep loading state until PublicOnlyRoute redirects.
        setPassword('');
      } catch (err: unknown) {
        inFlightRef.current = false;
        setIsSubmitting(false);

        if (err instanceof ApiError) {
          if (err.code === 'INVALID_CREDENTIALS') {
            setPassword('');
            setServerError(fr.auth.loginForm.errors.invalidCredentials);
            // Focus password field on next tick so it's re-enabled first
            window.setTimeout(() => {
              passwordInputRef.current?.focus();
            }, 0);
            return;
          }

          if (err.code === 'RATE_LIMITED') {
            const seconds = err.retryAfterSeconds ?? DEFAULT_RATE_LIMIT_SECONDS;
            countdown.start(seconds);
            setLiveAnnouncement(getErrorMessage(err));
            return;
          }
        }

        setServerError(getErrorMessage(err));
      }
    },
    [countdown, email, login, password],
  );

  return {
    email,
    password,
    showPassword,
    fieldErrors,
    isSubmitting,
    serverError,
    countdown,
    liveAnnouncement,
    emailInputRef,
    passwordInputRef,
    handleEmailChange,
    handlePasswordChange,
    handleEmailBlur,
    handlePasswordBlur,
    toggleShowPassword,
    handleSubmit,
  };
}
