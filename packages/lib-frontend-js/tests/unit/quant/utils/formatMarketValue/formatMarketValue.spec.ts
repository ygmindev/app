import { formatMarketValue } from '@lib/frontend/quant/utils/formatMarketValue/formatMarketValue';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ formatMarketValue });

describe(displayName, () => {
  test('shows rates as percentages', () => {
    expect(formatMarketValue({ field_name: 'yield_rate', value: 0.0445 })).toBe('4.45%');
    expect(formatMarketValue({ field_name: 'rate', value: 0.0405675 })).toBe('4.0568%');
  });

  test('leaves other values alone and falls back to text', () => {
    expect(formatMarketValue({ field_name: 'price', value: 99.5 })).toBe('99.5');
    expect(formatMarketValue({ field_name: 'note', value_text: 'n/a' })).toBe('n/a');
    expect(formatMarketValue({ field_name: 'rate' })).toBe('-');
  });
});
