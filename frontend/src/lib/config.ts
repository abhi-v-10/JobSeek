// Empty origins keep production traffic on the single Vercel domain.
export const BACKEND_ORIGIN = (import.meta.env.VITE_BACKEND_ORIGIN ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')).replace(/\/$/, '');
export const API_BASE_URL = `${BACKEND_ORIGIN}/api`;
export const AI_BASE_URL = (import.meta.env.VITE_AI_BASE_URL ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8001' : '/seekbot')).replace(/\/$/, '');

export function mediaUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  return `${BACKEND_ORIGIN}${path.startsWith('/') ? path : `/media/${path}`}`;
}

export function chatSocketUrl(conversationId: number, token: string | null): string {
  const url = new URL(`/ws/chat/${conversationId}/`, BACKEND_ORIGIN || window.location.origin);
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  url.searchParams.set('token', token ?? '');
  return url.toString();
}
