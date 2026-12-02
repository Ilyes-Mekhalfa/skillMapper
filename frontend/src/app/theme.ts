import { createTheme } from '@mui/material/styles';

export const layoutTokens = {
  container: {
    dashboard: '720px',
    results: '1000px',
    landing: '1100px',
  },
  headerUserWidth: {
    mobile: '56px',
    desktop: '180px',
  },
  chart: {
    minimumHeight: 260,
    rowHeight: 52,
    categoryAxisWidth: 145,
  },
  brandLogo: {
    intrinsicWidth: 2048,
    intrinsicHeight: 768,
    width: {
      mobile: '120px',
      desktop: '160px',
    },
  },
  landingVisual: {
    iconCircleSize: 48,
    imageWidth: 720,
    imageHeight: 480,
    progressHeight: 4,
  },
} as const;

export const landingMotionTokens = {
  revealDurationMs: 360,
  revealOffset: '12px',
  revealEasing: 'ease-out',
  hoverDurationMs: 180,
  hoverLift: '-2px',
  floatDurationSeconds: 6,
  floatEasing: 'ease-in-out',
  floatUpTransform: 'translateY(-6px)',
  floatDownTransform: 'translateY(6px)',
  barDurationMs: 900,
  stepStaggerMs: 100,
} as const;

export const visuallyHiddenSx = {
  border: 0,
  clip: 'rect(0, 0, 0, 0)',
  height: '1px',
  margin: '-1px',
  overflow: 'hidden',
  padding: 0,
  position: 'absolute',
  whiteSpace: 'nowrap',
  width: '1px',
} as const;

const colors = {
  accent: '#0055B8',
  accentDark: '#003F8A',
  accentLight: '#3377C6',
  background: '#F7F8FA',
  paper: '#FFFFFF',
  text: '#252B33',
  textSecondary: '#59616D',
  divider: '#D9DEE5',
  track: '#E9EDF2',
  error: '#C62828',
  warning: '#B25E00',
  success: '#1B7A3D',
} as const;

const pageTitle = {
  fontSize: '1.5rem',
  fontWeight: 600,
  lineHeight: 1.35,
};

const sectionTitle = {
  fontSize: '1.125rem',
  fontWeight: 600,
  lineHeight: 1.45,
};

const bodyText = {
  fontSize: '1rem',
  fontWeight: 400,
  lineHeight: 1.5,
};

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: colors.accent,
      dark: colors.accentDark,
      light: colors.accentLight,
      contrastText: colors.paper,
    },
    secondary: {
      main: colors.textSecondary,
      dark: colors.text,
      light: colors.textSecondary,
      contrastText: colors.paper,
    },
    background: {
      default: colors.background,
      paper: colors.paper,
    },
    text: {
      primary: colors.text,
      secondary: colors.textSecondary,
    },
    divider: colors.divider,
    error: {
      main: colors.error,
      contrastText: colors.paper,
    },
    warning: {
      main: colors.warning,
      contrastText: colors.paper,
    },
    info: {
      main: colors.accent,
      contrastText: colors.paper,
    },
    success: {
      main: colors.success,
      contrastText: colors.paper,
    },
  },
  typography: {
    fontFamily: 'Roboto, Arial, sans-serif',
    h1: pageTitle,
    h2: pageTitle,
    h3: pageTitle,
    h4: pageTitle,
    h5: sectionTitle,
    h6: sectionTitle,
    subtitle1: sectionTitle,
    subtitle2: sectionTitle,
    body1: bodyText,
    body2: bodyText,
    caption: bodyText,
    button: {
      ...bodyText,
      fontWeight: 500,
      textTransform: 'none',
    },
  },
  shape: {
    borderRadius: 8,
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: (currentTheme) => ({
        html: {
          scrollBehavior: 'smooth',
        },
        body: {
          backgroundColor: currentTheme.palette.background.default,
          color: currentTheme.palette.text.primary,
        },
        '[data-landing-card="true"]': {
          transition: `transform ${landingMotionTokens.hoverDurationMs}ms ${landingMotionTokens.revealEasing}, border-color ${landingMotionTokens.hoverDurationMs}ms ${landingMotionTokens.revealEasing}`,
          '&:hover': {
            transform: `translateY(${landingMotionTokens.hoverLift})`,
            borderColor: colors.textSecondary,
            '& .MuiCard-root': {
              borderColor: colors.textSecondary,
            },
          },
        },
        '@media (prefers-reduced-motion: reduce)': {
          '*, *::before, *::after': {
            animationDuration: '0.01ms !important',
            animationIterationCount: '1 !important',
            transitionDuration: '0.01ms !important',
            scrollBehavior: 'auto !important',
          },
          '[data-landing-reveal="true"]': {
            opacity: '1 !important',
            transform: 'none !important',
            transition: 'none !important',
            transitionDelay: '0ms !important',
          },
          '[data-landing-float="true"], [data-landing-bar="true"]': {
            animation: 'none !important',
            transform: 'none !important',
          },
          '[data-landing-card="true"]': {
            transition: 'none !important',
            transform: 'none !important',
          },
        },
        '@keyframes landingFloat': {
          '0%, 100%': { transform: landingMotionTokens.floatDownTransform },
          '50%': { transform: landingMotionTokens.floatUpTransform },
        },
        '@keyframes landingBar': {
          from: { transform: 'scaleX(0)' },
          to: { transform: 'scaleX(1)' },
        },
      }),
    },
    MuiContainer: {
      styleOverrides: {
        maxWidthSm: {
          maxWidth: layoutTokens.container.dashboard,
        },
        maxWidthLg: {
          maxWidth: layoutTokens.container.results,
        },
      },
    },
    MuiAppBar: {
      defaultProps: {
        color: 'default',
        elevation: 0,
      },
      styleOverrides: {
        root: {
          backgroundColor: colors.paper,
          borderBottom: `1px solid ${colors.divider}`,
          boxShadow: 'none',
          color: colors.text,
        },
      },
    },
    MuiButton: {
      defaultProps: {
        disableElevation: true,
      },
      styleOverrides: {
        root: {
          minHeight: 44,
          borderRadius: 8,
          paddingLeft: 16,
          paddingRight: 16,
          '&:focus-visible': {
            outline: `2px solid ${colors.accent}`,
            outlineOffset: 2,
          },
        },
      },
    },
    MuiLink: {
      styleOverrides: {
        root: {
          '&:focus-visible': {
            outline: `2px solid ${colors.accent}`,
            outlineOffset: 2,
            borderRadius: 4,
          },
        },
      },
    },
    MuiButtonBase: {
      defaultProps: {
        disableRipple: true,
      },
    },
    MuiCard: {
      defaultProps: {
        variant: 'outlined',
      },
      styleOverrides: {
        root: {
          backgroundColor: colors.paper,
          borderColor: colors.divider,
          boxShadow: 'none',
        },
      },
    },
    MuiPaper: {
      defaultProps: {
        elevation: 0,
        variant: 'outlined',
      },
      styleOverrides: {
        root: {
          backgroundColor: colors.paper,
          boxShadow: 'none',
        },
      },
    },
    MuiTextField: {
      defaultProps: {
        variant: 'outlined',
        size: 'medium',
      },
    },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          backgroundColor: colors.paper,
          transition: 'none',
          '&.Mui-focused .MuiOutlinedInput-notchedOutline': {
            borderWidth: 2,
          },
        },
      },
    },
    MuiInputLabel: {
      styleOverrides: {
        root: bodyText,
      },
    },
    MuiFormHelperText: {
      styleOverrides: {
        root: bodyText,
      },
    },
    MuiTableCell: {
      styleOverrides: {
        root: {
          borderColor: colors.divider,
          fontSize: bodyText.fontSize,
          lineHeight: bodyText.lineHeight,
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          alignItems: 'center',
          borderRadius: 8,
        },
        message: {
          fontSize: bodyText.fontSize,
          lineHeight: bodyText.lineHeight,
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          fontSize: bodyText.fontSize,
          fontWeight: 500,
        },
        label: {
          fontSize: bodyText.fontSize,
          lineHeight: bodyText.lineHeight,
        },
      },
    },
    MuiLinearProgress: {
      styleOverrides: {
        root: {
          backgroundColor: colors.track,
          borderRadius: 8,
          height: 4,
        },
      },
    },
    MuiSkeleton: {
      defaultProps: {
        animation: false,
      },
      styleOverrides: {
        root: {
          borderRadius: 8,
        },
      },
    },
    MuiCircularProgress: {
      defaultProps: {
        size: 24,
      },
    },
  },
});

export default theme;
