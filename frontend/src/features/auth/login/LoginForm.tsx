/**
 * LoginForm — controlled email + password form with French validation,
 * loading state, show/hide password toggle, icons, and 429 countdown alert.
 */
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import IconButton from '@mui/material/IconButton';
import InputAdornment from '@mui/material/InputAdornment';
import TextField from '@mui/material/TextField';
import ArrowForwardOutlined from '@mui/icons-material/ArrowForwardOutlined';
import KeyOutlined from '@mui/icons-material/KeyOutlined';
import MailOutlineOutlined from '@mui/icons-material/MailOutlineOutlined';
import Visibility from '@mui/icons-material/Visibility';
import VisibilityOff from '@mui/icons-material/VisibilityOff';

import { landingPalette, visuallyHiddenSx } from '@/app/theme';
import { useLoginForm } from '@/features/auth/login/useLoginForm';
import { rateLimitMessage } from '@/i18n/format';
import { fr } from '@/i18n/fr';

export function LoginForm() {
  const {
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
  } = useLoginForm();

  const submitDisabled = isSubmitting || countdown.isActive;

  return (
    <Box
      component="form"
      noValidate
      onSubmit={(e) => {
        void handleSubmit(e);
      }}
      sx={{ display: 'flex', flexDirection: 'column', gap: 2.25 }}
    >
      <Box aria-live="polite" aria-atomic="true" sx={visuallyHiddenSx}>
        {countdown.justEnded ? fr.auth.loginForm.errors.rateLimitEnded : liveAnnouncement}
      </Box>

      {serverError && (
        <Alert
          severity="error"
          role="alert"
          sx={{
            borderRadius: 2.5,
            bgcolor: landingPalette.roseSoft,
            border: 1,
            borderColor: 'error.light',
          }}
        >
          {serverError}
        </Alert>
      )}

      {countdown.isActive && (
        <Alert
          severity="warning"
          role="status"
          sx={{
            borderRadius: 2.5,
            bgcolor: landingPalette.amberSoft,
            border: 1,
            borderColor: 'warning.light',
          }}
        >
          <span aria-hidden="true">{rateLimitMessage(countdown.remainingSeconds)}</span>
        </Alert>
      )}

      {countdown.justEnded && !countdown.isActive && (
        <Alert
          severity="info"
          onClose={countdown.dismissEnded}
          sx={{
            borderRadius: 2.5,
            bgcolor: landingPalette.primarySoft,
            border: 1,
            borderColor: landingPalette.primaryBorder,
          }}
        >
          {fr.auth.loginForm.errors.rateLimitEnded}
        </Alert>
      )}

      <TextField
        id="login-email"
        inputRef={emailInputRef}
        label={fr.auth.loginForm.emailLabel}
        type="email"
        value={email}
        onChange={(e) => handleEmailChange(e.target.value)}
        onBlur={handleEmailBlur}
        disabled={isSubmitting}
        autoComplete="username"
        autoCapitalize="none"
        spellCheck={false}
        autoFocus
        fullWidth
        required
        error={Boolean(fieldErrors.email)}
        helperText={fieldErrors.email ?? undefined}
        slotProps={{
          htmlInput: {
            inputMode: 'email',
            'aria-invalid': Boolean(fieldErrors.email),
          },
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <MailOutlineOutlined
                  fontSize="small"
                  aria-hidden="true"
                  sx={{ color: fieldErrors.email ? 'error.main' : 'text.secondary' }}
                />
              </InputAdornment>
            ),
          },
        }}
        sx={{
          '& .MuiOutlinedInput-root': {
            borderRadius: 2.5,
            bgcolor: 'background.paper',
            transition: 'border-color 160ms ease, box-shadow 160ms ease',
            '&:hover .MuiOutlinedInput-notchedOutline': {
              borderColor: landingPalette.primaryVibrant,
            },
          },
        }}
      />

      <TextField
        id="login-password"
        inputRef={passwordInputRef}
        label={fr.auth.loginForm.passwordLabel}
        type={showPassword ? 'text' : 'password'}
        value={password}
        onChange={(e) => handlePasswordChange(e.target.value)}
        onBlur={handlePasswordBlur}
        disabled={isSubmitting}
        autoComplete="current-password"
        fullWidth
        required
        error={Boolean(fieldErrors.password)}
        helperText={fieldErrors.password ?? undefined}
        slotProps={{
          htmlInput: {
            'aria-invalid': Boolean(fieldErrors.password),
          },
          input: {
            startAdornment: (
              <InputAdornment position="start">
                <KeyOutlined
                  fontSize="small"
                  aria-hidden="true"
                  sx={{ color: fieldErrors.password ? 'error.main' : 'text.secondary' }}
                />
              </InputAdornment>
            ),
            endAdornment: (
              <InputAdornment position="end">
                <IconButton
                  aria-label={
                    showPassword ? fr.auth.loginForm.hidePassword : fr.auth.loginForm.showPassword
                  }
                  onClick={toggleShowPassword}
                  disabled={isSubmitting}
                  edge="end"
                  sx={{
                    color: 'text.secondary',
                    transition: 'color 150ms ease, background-color 150ms ease',
                    '&:hover': {
                      color: landingPalette.primaryVibrant,
                      bgcolor: landingPalette.primarySoft,
                    },
                  }}
                >
                  {showPassword ? <VisibilityOff fontSize="small" /> : <Visibility fontSize="small" />}
                </IconButton>
              </InputAdornment>
            ),
          },
        }}
        sx={{
          '& .MuiOutlinedInput-root': {
            borderRadius: 2.5,
            bgcolor: 'background.paper',
            transition: 'border-color 160ms ease, box-shadow 160ms ease',
            '&:hover .MuiOutlinedInput-notchedOutline': {
              borderColor: landingPalette.primaryVibrant,
            },
          },
        }}
      />

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, pt: 0.5 }}>
        <Button
          type="submit"
          variant="contained"
          size="large"
          fullWidth
          disabled={submitDisabled}
          startIcon={
            isSubmitting ? <CircularProgress size={18} color="inherit" aria-hidden="true" /> : null
          }
          endIcon={
            !isSubmitting ? <ArrowForwardOutlined fontSize="small" aria-hidden="true" /> : null
          }
        >
          {isSubmitting ? fr.auth.loginForm.submitting : fr.auth.loginForm.submit}
        </Button>
      </Box>
    </Box>
  );
}
