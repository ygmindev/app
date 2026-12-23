import { authorize } from '@lib/backend/auth/utils/authorize/authorize';
import { ACCESS_ROLE } from '@lib/model/auth/Access/Access.constants';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ authorize });

describe(displayName, () => {
  const context = (): { token: { access: string } } => ({ token: { access: 'Bearer TOKEN' } });
  const getMany = jest.fn();
  const verifyToken = jest.fn();

  beforeEach(() => {
    jest.spyOn(Container, 'get').mockReturnValue({ getMany, verifyToken } as never);
    getMany.mockResolvedValue({ result: { items: [] } });
    verifyToken.mockResolvedValue({ _id: '65e0b6b0b2e8c2a3f4e5d6c7' });
  });

  test('denies when no roles are given', async () => {
    expect(await authorize({ context: context(), roles: [] })).toStrictEqual(false);
  });

  test('denies without a token', async () => {
    expect(await authorize({ context: {}, roles: [ACCESS_ROLE.USER] })).toStrictEqual(false);
  });

  test('allows a signed in user', async () => {
    expect(await authorize({ context: context(), roles: [ACCESS_ROLE.USER] })).toStrictEqual(true);
  });

  test('allows an admin whose role is not tied to a group', async () => {
    getMany.mockResolvedValue({
      result: { items: [{ Group: { _id: 'GROUP' }, Role: ACCESS_ROLE.USER }, { Role: 'Admin' }] },
    });
    const roles = [ACCESS_ROLE.USER, ACCESS_ROLE.ADMIN];
    expect(await authorize({ context: context(), roles })).toStrictEqual(true);
  });

  test('denies an admin of a group, e.g. its creator', async () => {
    getMany.mockResolvedValue({
      result: { items: [{ Group: { _id: 'GROUP' }, Role: ACCESS_ROLE.ADMIN }] },
    });
    // the single record lookup that `authorize` should not rely on
    const get = jest.fn().mockResolvedValue({
      result: { Group: { _id: 'GROUP' }, Role: ACCESS_ROLE.ADMIN },
    });
    jest.spyOn(Container, 'get').mockReturnValue({ get, getMany, verifyToken } as never);
    const roles = [ACCESS_ROLE.USER, ACCESS_ROLE.ADMIN];
    expect(await authorize({ context: context(), roles })).toStrictEqual(false);
  });
});
