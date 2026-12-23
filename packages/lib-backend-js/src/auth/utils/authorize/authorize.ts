import {
  type AuthorizeModel,
  type AuthorizeParamsModel,
} from '@lib/backend/auth/utils/authorize/authorize.models';
import { getTokenFromHeader } from '@lib/backend/auth/utils/getTokenFromHeader/getTokenFromHeader';
import { ACCESS_ROLE } from '@lib/model/auth/Access/Access.constants';
import { AccessImplementation } from '@lib/model/auth/Access/AccessImplementation/AccessImplementation';
import { ROLE_RESOURCE_NAME } from '@lib/model/auth/Role/Role.constants';
import { GROUP_RESOURCE_NAME } from '@lib/model/group/Group/Group.constants';
import { USER_RESOURCE_NAME } from '@lib/model/user/User/User.constants';
import { Container } from '@lib/shared/core/utils/Container/Container';
import { ObjectId } from '@lib/shared/data/utils/ObjectId/ObjectId';
import pullAt from 'lodash/pullAt';

export const authorize = async ({
  context,
  roles,
}: AuthorizeParamsModel): Promise<AuthorizeModel> => {
  if (roles?.length) {
    const rolesF = [...roles];
    const userIndex = rolesF.findIndex((v) => v === ACCESS_ROLE.USER);
    if (userIndex >= 0) {
      pullAt(rolesF, userIndex);
      const access = context?.token?.access;
      if (access) {
        try {
          const user = await getTokenFromHeader(access);
          if (user) {
            context.user = user;
            if (!rolesF.length) {
              return true;
            }
            const { result } = await Container.get(AccessImplementation).getMany({
              filter: [{ field: USER_RESOURCE_NAME, value: new ObjectId(user._id) }],
            });
            // A record tied to a group only grants its role within that group (e.g. the creator
            // of a group is its admin), so it must not count here
            const globalRoles = (result?.items ?? [])
              .filter((v) => !v[GROUP_RESOURCE_NAME])
              .map((v) => v[ROLE_RESOURCE_NAME]);
            return rolesF.every((v) => globalRoles.includes(v));
          }
        } catch (e) {
          console.warn(e);
          return false;
        }
        return false;
      }
      return false;
    }
    return false;
  }
  return false;
};
