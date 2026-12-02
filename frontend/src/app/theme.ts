import { createTheme } from '@mui/material/styles';

export const layoutTokens = {
  container: {
    dashboard: '720px',
    results: '1000px',
    landing: '1140px',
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
    iconCircleSize: 52,
    imageWidth: 720,
    imageHeight: 480,
    progressHeight: 6,
  },
} as const;

export const landingMotionTokens = {
  revealDurationMs: 520,
  revealOffset: '18px',
  revealEasing: 'cubic-bezier(0.22, 1, 0.36, 1)',
  hoverDurationMs: 220,
  hoverLift: '-4px',
  floatDurationSeconds: 7,
  floatEasing: 'ease-in-out',
  floatUpTransform: 'translateY(-6px)',
  floatDownTransform: 'translateY(4px)',
  barDurationMs: 1050,
  stepStaggerMs: 90,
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

export const landingPalette = {
  primary: '#1E40AF', // Deep academic cobalt
  primaryVibrant: '#2563EB', // Electric royal blue
  primaryDark: '#1E3A8A',
  primarySoft: '#EFF6FF',
  primaryBorder: '#BFDBFE',
  teal: '#0D9488', // Modern emerald-teal accent
  tealSoft: '#F0FDFA',
  tealBorder: '#99F6E4',
  amber: '#D97706',
  amberSoft: '#FFFBEB',
  rose: '#DC2626',
  roseSoft: '#FEF2F2',
  background: '#F8FAFC',
  paper: '#FFFFFF',
  text: '#0F172A',
  textSecondary: '#475569',
  divider: '#E2E8F0',
  track: '#E2E8F0',
  heroGradient:
    'radial-gradient(circle at 12% 18%, rgba(37, 99, 235, 0.11) 0%, transparent 45%), radial-gradient(circle at 88% 22%, rgba(13, 148, 136, 0.10) 0%, transparent 42%), linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%)',
  ctaGradient:
    'linear-gradient(135deg, #1E3A8A 0%, #1D4ED8 55%, #0F766E 100%)',
} as const;

const pageTitle = {
  fontSize: '1.75rem',
  fontWeight: 700,
  lineHeight: 1.28,
  letterSpacing: '-0.02em',
};

const sectionTitle = {
  fontSize: '1.35rem',
  fontWeight: 700,
  lineHeight: 1.35,
  letterSpacing: '-0.015em',
};

const bodyText = {
  fontSize: '1rem',
  fontWeight: 400,
  lineHeight: 1.6,
};

const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: landingPalette.primaryVibrant,
      dark: landingPalette.primaryDark,
      light: '#60A5FA',
      contrastText: landingPalette.paper,
    },
    secondary: {
      main: landingPalette.teal,
      dark: '#0F766E',
      light: '#2DD4BF',
      contrastText: landingPalette.paper,
    },
    background: {
      default: landingPalette.background,
      paper: landingPalette.paper,
    },
    text: {
      primary: landingPalette.text,
      secondary: landingPalette.textSecondary,
    },
    divider: landingPalette.divider,
    error: {
      main: landingPalette.rose,
      contrastText: landingPalette.paper,
    },
    warning: {
      main: landingPalette.amber,
      contrastText: landingPalette.paper,
    },
    info: {
      main: landingPalette.primaryVibrant,
      contrastText: landingPalette.paper,
    },
    success: {
      main: landingPalette.teal,
      contrastText: landingPalette.paper,
    },
  },
  typography: {
    fontFamily: 'Inter, Roboto, Arial, sans-serif',
    h1: pageTitle,
    h2: pageTitle,
    h3: pageTitle,
    h4: pageTitle,
    h5: sectionTitle,
    h6: sectionTitle,
    subtitle1: sectionTitle,
    subtitle2: sectionTitle,
    body1: bodyText,
    body2: {
      ...bodyText,
      fontSize: '0.9375rem',
    },
    caption: {
      ...bodyText,
      fontSize: '0.8125rem',
    },
    button: {
      ...bodyText,
      fontWeight: 600,
      textTransform: 'none',
    },
  },
  shape: {
    borderRadius: 12,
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
          transition: `transform ${landingMotionTokens.hoverDurationMs}ms ${landingMotionTokens.revealEasing}, box-shadow ${landingMotionTokens.hoverDurationMs}ms ${landingMotionTokens.revealEasing}, border-color ${landingMotionTokens.hoverDurationMs}ms ${landingMotionTokens.revealEasing}`,
          '&:hover': {
            transform: `translateY(${landingMotionTokens.hoverLift})`,
            borderColor: landingPalette.primaryBorder,
            boxShadow: '0 14px 32px -12px rgba(30, 64, 175, 0.16)',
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
          '[data-landing-float="true"], [data-landing-bar="true"], [data-landing-pulse="true"]': {
            animation: 'none !important',
            transform: 'none !important',
          },
          '[data-landing-card="true"]': {
            transition: 'none !important',
            transform: 'none !important',
            boxShadow: 'none !important',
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
        '@keyframes landingPulseRing': {
          '0%': { transform: 'scale(0.95)', opacity: 0.7 },
          '70%': { transform: 'scale(1.18)', opacity: 0 },
          '100%': { transform: 'scale(1.18)', opacity: 0 },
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
          backgroundColor: 'rgba(255, 255, 255, 0.86)',
          backdropFilter: 'blur(12px)',
          borderBottom: `1px solid ${landingPalette.divider}`,
          boxShadow: 'none',
          color: landingPalette.text,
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
          borderRadius: 10,
          paddingLeft: 18,
          paddingRight: 18,
          transition: `transform 160ms ${landingMotionTokens.revealEasing}, background-color 160ms ease, box-shadow 160ms ease`,
          '&:active': {
            transform: 'scale(0.98)',
          },
          '&:focus-visible': {
            outline: `2px solid ${landingPalette.primaryVibrant}`,
            outlineOffset: 2,
          },
        },
        containedPrimary: {
          background: `linear-gradient(135deg, ${landingPalette.primaryVibrant} 0%, ${landingPalette.primary} 100%)`,
          boxShadow: '0 8px 20px -6px rgba(37, 99, 235, 0.45)',
          '&:hover': {
            background: `linear-gradient(135deg, ${landingPalette.primary} 0%, ${landingPalette.primaryDark} 100%)`,
            boxShadow: '0 10px 24px -6px rgba(30, 58, 138, 0.5)',
          },
        },
      },
    },
    MuiLink: {
      styleOverrides: {
        root: {
          '&:focus-visible': {
            outline: `2px solid ${landingPalette.primaryVibrant}`,
            outlineOffset: 2,
            borderRadius: 4,
          },
        },
      },
    },
    MuiCard: {
      defaultProps: {
        variant: 'outlined',
      },
      styleOverrides: {
        root: {
          backgroundColor: landingPalette.paper,
          borderColor: landingPalette.divider,
          boxShadow: '0 4px 20px -8px rgba(15, 23, 42, 0.06)',
        },
      },
    },
  },
});

export default theme;
