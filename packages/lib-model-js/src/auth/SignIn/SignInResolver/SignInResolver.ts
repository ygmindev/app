import { withContainer } from '@lib/backend/core/utils/withContainer/withContainer';
import { withContext } from '@lib/backend/http/utils/withContext/withContext';
import { withResolver } from '@lib/backend/http/utils/withResolver/withResolver';
import { withInput } from '@lib/backend/resource/utils/withInput/withInput';
import { withMutationOutput } from '@lib/backend/resource/utils/withMutationOutput/withMutationOutput';
import { withQueryOutput } from '@lib/backend/resource/utils/withQueryOutput/withQueryOutput';
import { type RequestContextModel } from '@lib/config/api/api.models';
import { ACCESS_LEVEL } from '@lib/model/auth/Access/Access.constants';
import {
  SIGN_IN_USER_UPDATE,
  SIGN_IN_USERNAME_UPDATE,
} from '@lib/model/auth/SignIn/SignIn.constants';
import { SignIn } from '@lib/model/auth/SignIn/SignIn.entity';
import { type SignInModel } from '@lib/model/auth/SignIn/SignIn.models';
import { SignInImplementation } from '@lib/model/auth/SignIn/SignInImplementation/SignInImplementation';
import { SignInInput } from '@lib/model/auth/SignIn/SignInInput/SignInInput';
import { type SignInInputModel } from '@lib/model/auth/SignIn/SignInInput/SignInInput.models';
import { type SignInResolverModel } from '@lib/model/auth/SignIn/SignInResolver/SignInResolver.models';
import { SignInUserUpdate } from '@lib/model/auth/SignIn/SignInUserUpdate/SignInUserUpdate';
import { type SignInUserUpdateModel } from '@lib/model/auth/SignIn/SignInUserUpdate/SignInUserUpdate.models';
import { SignInUserUpdateInput } from '@lib/model/auth/SignIn/SignInUserUpdateInput/SignInUserUpdateInput';
import { type SignInUserUpdateInputModel } from '@lib/model/auth/SignIn/SignInUserUpdateInput/SignInUserUpdateInput.model';
import { SIGN_IN, VERIFY_TOKEN } from '@lib/shared/auth/auth.constants';
import { withInject } from '@lib/shared/core/utils/withInject/withInject';

@withContainer()
@withResolver({ Resource: () => SignIn })
export class SignInResolver implements SignInResolverModel {
  @withInject(SignInImplementation) protected signInImplementation!: SignInImplementation;

  @withQueryOutput({
    access: ACCESS_LEVEL.PUBLIC,
    name: SIGN_IN,
    Resource: () => SignIn,
  })
  async signIn(
    @withInput({ Resource: () => SignInInput })
    input: SignInInputModel,
  ): Promise<SignInModel> {
    return this.signInImplementation.signIn(input);
  }

  @withMutationOutput({
    access: ACCESS_LEVEL.PROTECTED,
    name: SIGN_IN_USER_UPDATE,
    Resource: () => SignInUserUpdate,
  })
  async userUpdate(
    @withInput({ Resource: () => SignInUserUpdateInput })
    input: SignInUserUpdateInputModel,
    @withContext()
    context?: RequestContextModel,
  ): Promise<SignInUserUpdateModel> {
    return this.signInImplementation.userUpdate(input, context);
  }

  @withQueryOutput({
    access: ACCESS_LEVEL.PROTECTED,
    name: SIGN_IN_USERNAME_UPDATE,
    Resource: () => SignIn,
  })
  async usernameUpdate(
    @withInput({ Resource: () => SignInInput })
    input: SignInInputModel,
    @withContext()
    context?: RequestContextModel,
  ): Promise<SignInModel> {
    return this.signInImplementation.usernameUpdate(input, context);
  }

  @withQueryOutput({
    access: ACCESS_LEVEL.PUBLIC,
    name: VERIFY_TOKEN,
    Resource: () => SignIn,
  })
  async verifyToken(
    @withInput({ Resource: () => String })
    input: string,
  ): Promise<SignInModel> {
    return this.signInImplementation.verifyToken(input);
  }
}
