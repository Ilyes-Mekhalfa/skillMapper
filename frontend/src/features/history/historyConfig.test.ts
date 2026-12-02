import { describe, expect, it } from 'vitest';

import { getCoverageLevel } from './historyConfig';

describe('getCoverageLevel', () => {
  it.each([
    [0.399, 'low'],
    [0.4, 'medium'],
    [0.7, 'medium'],
    [0.701, 'good'],
  ] as const)('maps coverage %s to level %s', (coverage, level) => {
    expect(getCoverageLevel(coverage)).toBe(level);
  });
});
