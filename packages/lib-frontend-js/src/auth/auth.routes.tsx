import { OAuthRedirectPage } from '@lib/frontend/auth/pages/OAuthRedirectPage/OAuthRedirectPage';
import { SignInPage } from '@lib/frontend/auth/pages/SignInPage/SignInPage';
import { REDIRECT } from '@lib/frontend/core/core.constants';
import { type RouteModel } from '@lib/frontend/route/route.models';
import { AUTH, SIGN_IN } from '@lib/shared/auth/auth.constants';
import { FORM_MODE } from '@lib/shared/data/data.constants';
import { USER } from '@lib/shared/user/user.constants';

export const authRoutes: Array<RouteModel> = [
  {
    element: <SignInPage mode={FORM_MODE.NEW} />,
    namespaces: [AUTH, USER],
    pathname: `#${SIGN_IN}`,
    title: ({ t }) => t('auth:signIn'),
  },

  {
    element: <OAuthRedirectPage />,
    pathname: REDIRECT,
  },
];
