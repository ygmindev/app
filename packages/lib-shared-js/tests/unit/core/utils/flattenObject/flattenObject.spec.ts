import { flattenObject } from '@lib/shared/core/utils/flattenObject/flattenObject';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ flattenObject });

describe(displayName, () => {
  const VALUE = {
    '%d': { dk: 'dv' },
    $c: { ck: 'cv' },
    a: 'av',
    b: { bk: 'bv' },
    e: [{ ek1: 'ev1' }, { ek2: { ek2k: 'ek2v' } }],
  };

  test('works', async () => {
    const result = flattenObject(VALUE);
    expect(result).toEqual({
      '%d.dk': 'dv',
      $c: { ck: 'cv' },
      a: 'av',
      'b.bk': 'bv',
      e: [{ ek1: 'ev1' }, { 'ek2.ek2k': 'ek2v' }],
    });
  });

  test('delimiter', async () => {
    const result = flattenObject(VALUE, { delimiter: '/' });
    expect(result).toEqual({
      '%d/dk': 'dv',
      $c: { ck: 'cv' },
      a: 'av',
      'b/bk': 'bv',
      e: [{ ek1: 'ev1' }, { 'ek2/ek2k': 'ek2v' }],
    });
  });

  test('prefix', async () => {
    const result = flattenObject(VALUE, { prefixes: ['%'] });
    expect(result).toEqual({
      '%d': { dk: 'dv' },
      '$c.ck': 'cv',
      a: 'av',
      'b.bk': 'bv',
      e: [{ ek1: 'ev1' }, { 'ek2.ek2k': 'ek2v' }],
    });
  });
});
