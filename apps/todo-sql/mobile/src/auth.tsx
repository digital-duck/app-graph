// src/AuthState.tsx
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { getMe, login } from './authApi';
import { setUnauthorizedHandler } from './http';
import { clearToken, loadToken, saveToken } from './storage';

export const SESSION_ENDED = 'Your session has ended. Please sign in again.';

type AuthStatus = 'loading' | 'signedOut' | 'signedIn';

type AuthValue = {
  status: AuthStatus;
  notice: string | null;
  email: string | null;
  signIn(email: string, password: string): Promise<void>;
  signOut(): Promise<void>;
};

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [notice, setNotice] = useState<string | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const mounted = useRef(true);

  const fetchEmail = useCallback(async () => {
    try {
      const me = await getMe();
      if (mounted.current) {
        setEmail(me.email);
      }
    } catch {
      // email stays null
    }
  }, []);

  useEffect(() => {
    mounted.current = true;
    loadToken()
      .then((token) => {
        if (!mounted.current) return;
        if (token) {
          setStatus('signedIn');
          void fetchEmail();
        } else {
          setStatus('signedOut');
        }
      })
      .catch(() => {
        if (mounted.current) setStatus('signedOut');
      });
    return () => {
      mounted.current = false;
    };
  }, [fetchEmail]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setEmail(null);
      setNotice(SESSION_ENDED);
      setStatus('signedOut');
      void clearToken();
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  const signIn = useCallback(
    async (emailInput: string, password: string) => {
      const token = await login(emailInput, password);
      await saveToken(token);
      setNotice(null);
      setStatus('signedIn');
      void fetchEmail();
    },
    [fetchEmail],
  );

  const signOut = useCallback(async () => {
    await clearToken();
    setEmail(null);
    setNotice(null);
    setStatus('signedOut');
  }, []);

  const value = useMemo<AuthValue>(
    () => ({ status, notice, email, signIn, signOut }),
    [status, notice, email, signIn, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return value;
}