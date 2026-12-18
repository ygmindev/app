import { type AuthProviderPropsModel } from '@lib/frontend/auth/containers/AuthProvider/AuthProvider.models';
import { useAuth } from '@lib/frontend/auth/hooks/useAuth/useAuth';
import { useSignInResource } from '@lib/frontend/auth/hooks/useSignInResource/useSignInResource';
import { AUTH_STATUS } from '@lib/frontend/auth/stores/authStore/authStore.constants';
import { Loading } from '@lib/frontend/core/components/Loading/Loading';
import { Wrapper } from '@lib/frontend/core/components/Wrapper/Wrapper';
import { type FCModel } from '@lib/frontend/core/core.models';
import { useStore } from '@lib/frontend/state/hooks/useStore/useStore';
import {
  FLEX_ALIGN,
  FLEX_JUSTIFY,
} from '@lib/frontend/style/utils/styler/flexStyler/flexStyler.constants';
import { useUserResource } from '@lib/frontend/user/hooks/useUserResource/useUserResource';
import { type UserModel } from '@lib/model/user/User/User.models';

export const AuthProvider: FCModel<AuthProviderPropsModel> = ({ children }) => {
  const { get } = useUserResource();
  const [authStatus] = useStore('auth.status');
  const [, authTokenSet] = useStore('auth.token');
  const { setAuth } = useSignInResource();

  useAuth({
    onAuthenticate: async (signInToken, token) => {
      const user: Partial<UserModel> | undefined = signInToken?._id
        ? (await get({ filter: [{ field: '_id', value: signInToken._id }] }))?.result
        : undefined;
      await setAuth(token, user);
    },

    onTokenRefresh: async (token) => authTokenSet({ access: token }),
  });

  if (authStatus === AUTH_STATUS.UNKNOWN) {
    return (
      <Wrapper
        align={FLEX_ALIGN.CENTER}
        flex
        justify={FLEX_JUSTIFY.CENTER}>
        <Loading />
      </Wrapper>
    );
  }

  return <>{children}</>;
};
