const DAYS_PER_UNIT: Record<string, number> = { D: 1, M: 30, W: 7, Y: 365 };

/** Approximate length of a tenor-like key ('3M', '10Y', 'AVG_30D', 'OVERNIGHT'), used for ordering. */
export const getTenorDays = (key: string): number | undefined => {
  if (key === 'OVERNIGHT') {
    return 1;
  }
  const match = /(?:^|_)(\d+)([DMWY])$/.exec(key);
  return match ? Number(match[1]) * DAYS_PER_UNIT[match[2]] : undefined;
};
