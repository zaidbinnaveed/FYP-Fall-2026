import { createContext, useContext } from 'react';
import type { SessionUser } from '../api/auth';

export interface Auth {
  user: SessionUser | null;
  ready: boolean;
  signIn(user: SessionUser): void;
  signOut(): Promise<void>;
}

export const AuthContext = createContext<Auth>({
  user: null,
  ready: true,
  signIn: () => undefined,
  signOut: () => Promise.resolve(),
});

export function useAuth(): Auth {
  return useContext(AuthContext);
}
