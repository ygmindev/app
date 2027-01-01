import { Database } from '@lib/backend/database/utils/Database/Database';
import { withDatabaseEntity } from '@lib/backend/resource/utils/withDatabaseEntity/withDatabaseEntity';
import { withDatabaseField } from '@lib/backend/resource/utils/withDatabaseField/withDatabaseField';
import { withManyToOneField } from '@lib/backend/resource/utils/withManyToOneField/withManyToOneField';
import { createTestDatabase } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase';
import { type CreateTestDatabaseModel } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase.models';
import { EntityResource } from '@lib/model/resource/EntityResource/EntityResource';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ Database });

@withDatabaseEntity({ name: 'RenamedParent' })
class a extends EntityResource {
  @withDatabaseField()
  label!: string;
}

@withDatabaseEntity({ name: 'RenamedChild' })
class b extends EntityResource {
  @withDatabaseField()
  label!: string;

  @withManyToOneField({ isDatabase: true, Resource: () => a })
  parent?: a;
}

describe(`${displayName} with renamed classes`, () => {
  let testDatabase: CreateTestDatabaseModel;
  let database: Database;

  beforeAll(async () => {
    testDatabase = await createTestDatabase();
    database = new Database({ ...testDatabase.params(), entities: [a, b] });
    await database.initialize();
  });

  afterAll(async () => {
    await database.cleanUp();
    await testDatabase.stop();
  });

  test('finds entities by the name in the decorator', async () => {
    const parents = database.getRepository<a>({ name: 'RenamedParent' });
    const { result } = await parents.create({ form: { label: 'parent' } });
    expect((await parents.get({ id: String(result?._id) })).result?.label).toBe('parent');
    expect(parents.collection().collectionName).toBe('RenamedParent');
  });

  test('creates an entity together with its relation', async () => {
    const children = database.getRepository<b>({ name: 'RenamedChild' });
    const { result } = await children.create({
      form: { label: 'child', parent: { label: 'parent' } as a },
    });
    const child = (
      await children.get({ id: String(result?._id), options: { populate: ['parent'] as never } })
    ).result;
    expect(child?.parent?.label).toBe('parent');
  });
});
