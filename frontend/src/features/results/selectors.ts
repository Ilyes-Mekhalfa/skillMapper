import type { CategoryCoverage, MissingSkill, OutdatedSkill, AnalysisSkill } from '@/types/api';

export function isValidUuid(value: string | undefined): value is string {
  if (!value) return false;
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);
}

export function formatPercent(value01: number): string {
  const safe = Number.isFinite(value01) ? Math.max(0, Math.min(1, value01)) : 0;
  return new Intl.NumberFormat('fr-FR', {
    style: 'percent',
    maximumFractionDigits: 0,
  }).format(safe);
}

export function formatGapAndCoverage(gap01: number): {
  gap: number;
  coverage: number;
  gapLabel: string;
  coverageLabel: string;
} {
  const safeGap = Number.isFinite(gap01) ? Math.max(0, Math.min(1, gap01)) : 0;
  const roundedGap = Math.round(safeGap * 100);
  const roundedCoverage = 100 - roundedGap;
  return {
    gap: roundedGap,
    coverage: roundedCoverage,
    gapLabel: formatPercent(roundedGap / 100),
    coverageLabel: formatPercent(roundedCoverage / 100),
  };
}

export function formatGeneratedAt(iso: string | undefined): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('fr-FR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date);
}

export function sortMissing(skills: MissingSkill[]): MissingSkill[] {
  return [...skills].sort((a, b) => b.demand - a.demand || a.skill.localeCompare(b.skill, 'fr'));
}

export function sortCovered(skills: AnalysisSkill[]): AnalysisSkill[] {
  return [...skills].sort((a, b) => b.demand - a.demand || a.skill.localeCompare(b.skill, 'fr'));
}

export function sortOutdated(skills: OutdatedSkill[]): OutdatedSkill[] {
  return [...skills].sort((a, b) => a.demand - b.demand || a.skill.localeCompare(b.skill, 'fr'));
}

export function sortCategories(categories: CategoryCoverage[]): CategoryCoverage[] {
  return [...categories].sort(
    (a, b) => a.coverage - b.coverage || a.category.localeCompare(b.category, 'fr'),
  );
}

export function moduleSlug(value: string): string {
  const normalized = value.normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  const slug = normalized
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 80);
  return slug || 'module';
}

export function fallbackReportFilename(moduleName: string | null | undefined): string {
  return `rapport-skillmapper-${moduleSlug(moduleName ?? 'module')}.pdf`;
}

export function fieldLabel(field: string | undefined): string {
  return field === 'it' ? 'Informatique' : (field ?? '');
}
