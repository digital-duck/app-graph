// Who is signed in: restores the stored token at start, signs in and out, and ends the session on a rejected token.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

import { login, setUnauthorizedHandler } from './api';
import { clearToken, loadToken, saveToken } from './storage';

export const SESSION_ENDED = 'Your session ended. Please sign in again.';

type Status = 'loading' | 'signedOut' | 'signedIn';
type Auth = {
  status: Status;
  /** Why the user is on the sign-in screen without having asked to be, if there is a reason. */
  notice: string | null;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<Status>('loading');
  const [notice, setNotice] = useState<string | null>(null);

  const endSession = useCallback(async (why: string | null) => {
    await clearToken();
    setNotice(why);
    setStatus('signedOut');
  }, []);

  useEffect(() => {
    loadToken().then(
      (token) => setStatus(token ? 'signedIn' : 'signedOut'),
      () => setStatus('signedOut'),
    );
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => void endSession(SESSION_ENDED));
    return () => setUnauthorizedHandler(null);
  }, [endSession]);

  const value = useMemo<Auth>(
    () => ({
      status,
      notice,
      signIn: async (email, password) => {
        await saveToken(await login(email, password));
        setNotice(null);
        setStatus('signedIn');
      },
      signOut: () => endSession(null),
    }),
    [status, notice, endSession],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error('useAuth must be used inside AuthProvider');
  return auth;
}
