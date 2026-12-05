import { ApiError, postJson, request } from './http';
import { mockupMode } from '../mockupMode';

export interface SessionUser {
  user_id: string;
  role: string;
  full_name: string;
}

export interface MeResponse {
  user: SessionUser & { email: string; account_status: string };
}

export interface AuthConfig {
  google_client_id: string | null;
  demo_mode: boolean;
  email_delivery?: boolean;
}

let pendingRefresh: Promise<SessionUser> | null = null;

function refreshSession(): Promise<SessionUser> {
  pendingRefresh ??= request<SessionUser>('/auth/refresh', { method: 'POST' }).finally(() => {
    pendingRefresh = null;
  });
  return pendingRefresh;
}

export async function withSession<T>(action: () => Promise<T>): Promise<T> {
  try {
    return await action();
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    await refreshSession();
    return action();
  }
}

export const authApi = {
  config: () => request<AuthConfig>('/auth/config'),
  register: (body: { full_name: string; email: string; password: string }) =>
    postJson<{ user_id: string; account_status: string }>('/auth/register', {
      ...body,
      role: 'patient',
      profile: {},
    }),
  verifyEmail: (token: string) =>
    postJson<{ account_status: string }>('/auth/verify-email', { token }),
  resendVerification: (email: string) =>
    postJson<Record<string, never>>('/auth/verify-email/resend', { email }),
  login: (email: string, password: string) =>
    postJson<SessionUser>('/auth/login', { email, password }),
  google: (idToken: string) => postJson<SessionUser>('/auth/google', { id_token: idToken }),
  logout: async () => {
    await pendingRefresh?.catch(() => undefined);
    return request<undefined>('/auth/logout', { method: 'POST' });
  },
  refresh: refreshSession,
  me: () => request<MeResponse>('/users/me'),
  requestReset: (email: string) =>
    postJson<Record<string, never>>('/auth/password-reset/request', { email }),
  confirmReset: (token: string, newPassword: string) =>
    postJson<undefined>('/auth/password-reset/confirm', { token, new_password: newPassword }),
};

export async function currentUser(): Promise<SessionUser | null> {
  if (mockupMode) return null;
  try {
    return (await authApi.me()).user;
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) return null;
  }
  try {
    await authApi.refresh();
    return (await authApi.me()).user;
  } catch {
    return null;
  }
}

export type PasswordStrength = 0 | 1 | 2 | 3 | 4;

export function passwordStrength(password: string): PasswordStrength {
  if (!password) return 0;
  let score = 0;
  if (password.length >= 10) score += 1;
  if (password.length >= 14) score += 1;
  if (/[a-z]/i.test(password) && /\d/.test(password)) score += 1;
  if (/[^a-z0-9]/i.test(password) || (/[a-z]/.test(password) && /[A-Z]/.test(password))) score += 1;
  return Math.min(4, score) as PasswordStrength;
}

export function meetsPolicy(password: string): boolean {
  return (
    password.length >= 10 &&
    password.length <= 128 &&
    /[a-z]/i.test(password) &&
    /\d/.test(password)
  );
}
