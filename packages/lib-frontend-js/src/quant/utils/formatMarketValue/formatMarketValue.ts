import { type MarketDataPointModel } from '@lib/model/quant/MarketDataPoint/MarketDataPoint.models';
import { type PartialModel } from '@lib/shared/core/core.models';
import isNil from 'lodash/isNil';

export const isRateField = (fieldName?: string): boolean => /(^|_)rate$/.test(fieldName ?? '');

/** Rates are stored as fractions (0.0445), and shown as percentages (4.45%). */
export const formatMarketValue = ({
  field_name,
  value,
  value_text,
}: PartialModel<MarketDataPointModel>): string => {
  if (isNil(value)) {
    return value_text ?? '-';
  }
  return new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 4,
    ...(isRateField(field_name) ? { minimumFractionDigits: 2, style: 'percent' } : {}),
  }).format(value);
};
