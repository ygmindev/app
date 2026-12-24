import { Database } from '@lib/backend/database/utils/Database/Database';
import { type RepositoryModel } from '@lib/backend/database/utils/Database/Database.models';
import { createTestDatabase } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase';
import { type CreateTestDatabaseModel } from '@lib/backend/test/utils/createTestDatabase/createTestDatabase.models';
import { Access } from '@lib/model/auth/Access/Access.entity';
import { Chat } from '@lib/model/chat/Chat/Chat.entity';
import { Message } from '@lib/model/chat/Message/Message.entity';
import { Group } from '@lib/model/group/Group/Group.entity';
import { User } from '@lib/model/user/User/User.entity';
import { InvalidArgumentError } from '@lib/shared/core/errors/InvalidArgumentError/InvalidArgumentError';
import { ObjectId } from '@lib/shared/data/utils/ObjectId/ObjectId';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';
import { type Document } from 'mongodb';

const { displayName } = withTest({ Database });

describe(`${displayName} remove`, () => {
  let testDatabase: CreateTestDatabaseModel;
  let database: Database;

  const repository = (name: string): RepositoryModel<Document> =>
    database.getRepository<Document>({ name });

  const insert = async (name: string, form: Document = {}): Promise<ObjectId> => {
    const _id = new ObjectId();
    await repository(name)
      .collection()
      .insertOne({ ...form, _id });
    return _id as ObjectId;
  };

  const ids = async (name: string): Promise<Array<string>> =>
    (await repository(name).collection().find().toArray()).map((v) => String(v._id)).sort();

  const strings = (...values: Array<ObjectId>): Array<string> => values.map(String).sort();

  beforeAll(async () => {
    testDatabase = await createTestDatabase();
    database = new Database({
      ...testDatabase.params(),
      entities: [Access, Chat, Group, Message, User],
    });
    await database.initialize();
  });

  afterEach(async () => {
    await Promise.all(
      ['Access', 'Chat', 'Group', 'Message', 'User'].map(async (v) => repository(v).clear()),
    );
  });

  afterAll(async () => {
    await database.cleanUp();
    await testDatabase.stop();
  });

  test('removes children but not the users they refer to', async () => {
    const author = await insert('User', { first: 'author' });
    const participant = await insert('User', { first: 'participant' });
    const chat = await insert('Chat', { createdBy: author, participants: [participant] });
    const other = await insert('Chat', { createdBy: author });
    await insert('Message', { chat, createdBy: author });
    await insert('Message', { chat, createdBy: participant });
    const kept = await insert('Message', { chat: other, createdBy: author });

    await repository('Chat').remove({ id: [String(chat)] });

    expect(await ids('Chat')).toStrictEqual(strings(other));
    expect(await ids('Message')).toStrictEqual(strings(kept));
    expect(await ids('User')).toStrictEqual(strings(author, participant));
  });

  test('removes several parents by id', async () => {
    const chats = [await insert('Chat'), await insert('Chat')];
    const kept = await insert('Chat');
    await insert('Message', { chat: chats[0] });
    await insert('Message', { chat: chats[1] });

    await repository('Chat').remove({ id: chats.map(String) });

    expect(await ids('Chat')).toStrictEqual(strings(kept));
    expect(await ids('Message')).toStrictEqual([]);
  });

  test('removes children when removing by filter', async () => {
    const chat = await insert('Chat', { name: 'old' });
    const kept = await insert('Chat', { name: 'new' });
    await insert('Message', { chat });

    await repository('Chat').remove({ filter: [{ field: 'name', value: 'old' }] });

    expect(await ids('Chat')).toStrictEqual(strings(kept));
    expect(await ids('Message')).toStrictEqual([]);
  });

  test('removing a user removes access but keeps messages', async () => {
    const user = await insert('User');
    const group = await insert('Group');
    const message = await insert('Message', { createdBy: user });
    await insert('Access', { Group: group, User: user });

    await repository('User').remove({ id: [String(user)] });

    expect(await ids('User')).toStrictEqual([]);
    expect(await ids('Access')).toStrictEqual([]);
    expect(await ids('Group')).toStrictEqual(strings(group));
    expect(await ids('Message')).toStrictEqual(strings(message));
  });

  test('rejects an empty input instead of removing everything', async () => {
    const user = await insert('User');

    await expect(repository('User').remove({})).rejects.toThrow(InvalidArgumentError);
    await expect(repository('User').remove({ filter: [] })).rejects.toThrow(InvalidArgumentError);
    // An empty id list matches nothing
    await repository('User').remove({ id: [] });

    expect(await ids('User')).toStrictEqual(strings(user));
  });
});
