import { getTenorDays } from '@lib/frontend/quant/utils/getTenorDays/getTenorDays';

/** Orders keys by tenor length, with keys that are not tenors last. */
export const compareRecordKeys = (a: string, b: string): number => {
  const daysA = getTenorDays(a) ?? Number.MAX_SAFE_INTEGER;
  const daysB = getTenorDays(b) ?? Number.MAX_SAFE_INTEGER;
  return daysA - daysB || a.localeCompare(b);
};
