import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withField } from '@lib/backend/resource/utils/withField/withField';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { type EntityMetadata, MetadataStorage } from '@mikro-orm/core';

const { displayName } = withTest({ withField });

@withDatabaseEntity({
  indices: [{ isUnique: true, keys: ['code', 'number'] }, { keys: ['label'] }],
  name: 'WithFieldTestable',
})
class WithFieldTestable {
  @withField({ isDatabase: true, isOptional: true })
  code?: string;

  @withField({ expire: 60, isDatabase: true })
  expiring!: string;

  @withField({ isDatabase: true })
  label!: string;

  @withField({ isDatabase: true, isOptional: true })
  number?: string;

  @withField({ isDatabase: true, isOptional: true, isUnique: true })
  optional?: string;

  @withField({ isDatabase: true, isUnique: true })
  required!: string;
}

describe(displayName, () => {
  const { indexes, uniques } = (
    WithFieldTestable as unknown as Record<symbol, EntityMetadata<WithFieldTestable>>
  )[MetadataStorage.META_SYMBOL];

  test('declares unique fields as unique indexes', () => {
    expect(uniques).toContainEqual({ options: {}, properties: 'required' });
    expect(uniques).toContainEqual({ options: { sparse: true }, properties: 'optional' });
  });

  test('declares compound unique indexes only over documents with every key', () => {
    expect(uniques).toContainEqual({
      options: {
        partialFilterExpression: { code: { $exists: true }, number: { $exists: true } },
      },
      properties: ['code', 'number'],
    });
  });

  test('keeps other indexes non-unique', () => {
    expect(uniques).toHaveLength(3);
    expect(indexes).toContainEqual({
      options: { expireAfterSeconds: 60 },
      properties: 'expiring',
    });
    expect(indexes).toContainEqual({ properties: ['label'], type: undefined });
  });
});
