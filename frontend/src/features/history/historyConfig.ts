export const HISTORY_CONFIG = {
  pageSize: 10,
  coverageThresholds: {
    lowUpperBound: 0.4,
    mediumUpperBound: 0.7,
  },
} as const;

export type CoverageLevel = 'low' | 'medium' | 'good';

export function getCoverageLevel(coverage: number): CoverageLevel {
  if (coverage < HISTORY_CONFIG.coverageThresholds.lowUpperBound) {
    return 'low';
  }
  if (coverage <= HISTORY_CONFIG.coverageThresholds.mediumUpperBound) {
    return 'medium';
  }
  return 'good';
}
