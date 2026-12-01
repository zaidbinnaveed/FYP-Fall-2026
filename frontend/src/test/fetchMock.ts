import { vi } from 'vitest';

export type Handler = (init: RequestInit | undefined, url: string) => Response | Promise<Response>;

export function json(
  status: number,
  body: unknown,
  headers: Record<string, string> = {},
): Response {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', ...headers },
  });
}

export function envelope(status: number, code: string, details: unknown = null): Response {
  return json(status, { error_code: code, message: code, details, request_id: 'r' });
}

export function mockFetch(routes: Record<string, Handler>) {
  const calls: { url: string; init: RequestInit | undefined }[] = [];
  const fn = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
    calls.push({ url, init });
    const method = (init?.method ?? 'GET').toUpperCase();
    const key = Object.keys(routes).find((k) => {
      const [m, p] = k.includes(' ') ? k.split(' ') : ['GET', k];
      return m === method && (url === p || url.endsWith(p ?? ''));
    });
    if (key) {
      const handler = routes[key];
      if (handler) return handler(init, url);
    }
    if (url.endsWith('/users/me') || url.endsWith('/auth/refresh'))
      return envelope(401, 'UNAUTHENTICATED');
    if (url.endsWith('/auth/config')) return json(200, { google_client_id: null, demo_mode: true });
    return new Response('not found', { status: 404 });
  });
  vi.stubGlobal('fetch', fn);
  return calls;
}

export function sse(events: { event: string; data: unknown }[]): Response {
  const text = events
    .map((e) => `event: ${e.event}\r\ndata: ${JSON.stringify(e.data)}\r\n\r\n`)
    .join('');
  return new Response(text, { status: 200, headers: { 'content-type': 'text/event-stream' } });
}

export const SIGNED_IN = {
  user: {
    user_id: 'u1',
    role: 'patient',
    full_name: 'Amna Khan',
    email: 'amna@example.com',
    account_status: 'active',
  },
};
