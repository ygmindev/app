import { authorize } from '@lib/backend/auth/utils/authorize/authorize';
import { ACCESS_ROLE } from '@lib/model/auth/Access/Access.constants';
import { USER_FIXTURE } from '@lib/model/user/User/User.fixtures';
import { withTest } from '@lib/shared/test/utils/withTest/withTest';

const { displayName } = withTest({ authorize });

describe(displayName, () => {
  test('any role', async () => {
    let result = await authorize({ context: {}, roles: [] });
    expect(result).toStrictEqual(true);

    result = await authorize({
      context: { user: USER_FIXTURE },
      roles: [ACCESS_ROLE.USER],
    });
    expect(result).toStrictEqual(true);
  });
});
