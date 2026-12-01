export const OUTCOMES = ['oscc_suspected', 'inconclusive', 'non_oscc'] as const;
export type Outcome = (typeof OUTCOMES)[number];

export const DEFAULT_MARGIN = 0.05;

function assertUnitInterval(name: string, value: number): void {
  if (!Number.isFinite(value) || value < 0 || value > 1) {
    throw new RangeError(`${name} must be a number between 0 and 1, got ${value}`);
  }
}

export function classifyOutcome(probability: number, tau: number, margin: number): Outcome {
  assertUnitInterval('probability', probability);
  assertUnitInterval('tau', tau);
  if (!Number.isFinite(margin) || margin < 0) {
    throw new RangeError(`margin must be a non-negative number, got ${margin}`);
  }
  if (probability >= tau + margin) return 'oscc_suspected';
  if (probability >= tau - margin) return 'inconclusive';
  return 'non_oscc';
}
