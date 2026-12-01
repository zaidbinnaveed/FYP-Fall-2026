import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { authApi, currentUser, type SessionUser } from '../api/auth';
import { AuthContext, type Auth } from './context';

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    void currentUser().then((found) => {
      if (!active) return;
      setUser(found);
      setReady(true);
    });
    return () => {
      active = false;
    };
  }, []);

  const value = useMemo<Auth>(
    () => ({
      user,
      ready,
      signIn: setUser,
      signOut: async () => {
        try {
          await authApi.logout();
        } finally {
          setUser(null);
        }
      },
    }),
    [user, ready],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
