import {
  type _UseAuthModel,
  type _UseAuthParamsModel,
} from '@lib/frontend/auth/hooks/useAuth/_useAuth.models';
import { OfflineError } from '@lib/shared/http/errors/OfflineError/OfflineError';
import { getAuth, onAuthStateChanged, onIdTokenChanged } from '@react-native-firebase/auth';
import { type AuthError } from 'firebase/auth';
import { useEffect } from 'react';

type NativeAuthUserModel = {
  getIdToken(forceRefresh?: boolean): Promise<string>;
  getIdTokenResult(forceRefresh?: boolean): Promise<{
    claims: Record<string, unknown>;
    token: string;
  }>;
};

export const _auth = getAuth();

export const _useAuth = ({
  onAuthenticate,
  onError,
  onTokenRefresh,
}: _UseAuthParamsModel): _UseAuthModel =>
  useEffect(() => {
    const unsubscribeOnAuthStateChanged = onIdTokenChanged(
      _auth,
      (user: NativeAuthUserModel | null) => void user?.getIdToken(true).then(onTokenRefresh),
    );

    const unsubscribeOnIdTokenChanged = onAuthStateChanged(
      _auth,
      (user: NativeAuthUserModel | null) => {
        user
          ? user
              .getIdTokenResult(true)
              .then(({ claims, token }) => onAuthenticate(claims, token))
              .catch((e: unknown) => {
                const error =
                  (e as AuthError).code === 'auth/network-request-failed'
                    ? new OfflineError()
                    : (e as Error);
                onError(error);
              })
          : void onAuthenticate(undefined);
      },
    );
    return () => {
      unsubscribeOnAuthStateChanged();
      unsubscribeOnIdTokenChanged();
    };
  }, []);
