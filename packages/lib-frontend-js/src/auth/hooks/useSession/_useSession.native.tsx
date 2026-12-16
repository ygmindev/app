import { _auth } from '@lib/frontend/auth/hooks/useAuth/_useAuth.native';
import { type _UseSessionModel } from '@lib/frontend/auth/hooks/useSession/_useSession.models';
import {
  signInAnonymously as fbSignInAnonymously,
  signInWithCustomToken,
  signOut as fbSignOut,
} from '@react-native-firebase/auth';

export const _useSession = (): _UseSessionModel => ({
  isAnonymous: () => Boolean(_auth.currentUser?.isAnonymous),

  refreshToken: async (): Promise<string | null> => _auth.currentUser?.getIdToken() ?? null,

  signInAnonymously: async (): Promise<void> => {
    await fbSignInAnonymously(_auth);
  },

  signInWithToken: async (token: string): Promise<void> => {
    await signInWithCustomToken(_auth, token);
  },

  signOut: async (): Promise<void> => fbSignOut(_auth),

  userId: () => _auth.currentUser?.uid ?? null,
});
