/**
 * SuqSphere Artisan API client — /api/artisan/ namespace, Token auth.
 */
const TOKEN_KEY = 'suqsphere_auth_token';

export function getStoredToken(): string | null {
  if (typeof localStorage === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof localStorage === 'undefined') return;
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

function baseUrl(): string {
  const raw =
    (typeof import.meta !== 'undefined' && (import.meta as { env?: { VITE_API_BASE_URL?: string } }).env?.VITE_API_BASE_URL) ||
    (typeof window !== 'undefined' && (window as { __SUQ_API__?: string }).__SUQ_API__) ||
    'https://suqsphere.com/api';
  return raw.replace(/\/$/, '');
}

const ARTISAN = () => `${baseUrl()}/artisan`;

type RequestOptions = RequestInit & { token?: string | null };

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { token, headers, ...rest } = options;
  const authToken = token ?? getStoredToken();
  const res = await fetch(`${ARTISAN()}${path.startsWith('/') ? path : `/${path}`}`, {
    ...rest,
    headers: {
      ...(rest.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(authToken ? { Authorization: `Token ${authToken}` } : {}),
      ...headers,
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = (data as { detail?: string; error?: string }).detail || (data as { error?: string }).error || res.statusText;
    throw new Error(msg || `HTTP ${res.status}`);
  }
  return data as T;
}

async function requestRoot<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { token, headers, ...rest } = options;
  const authToken = token ?? getStoredToken();
  const res = await fetch(`${baseUrl()}${path}`, {
    ...rest,
    headers: {
      'Content-Type': 'application/json',
      ...(authToken ? { Authorization: `Token ${authToken}` } : {}),
      ...headers,
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as { detail?: string }).detail || res.statusText);
  return data as T;
}

export function createSuqsphereApi(token?: string | null) {
  const withToken = (init?: RequestOptions) => ({ ...init, token: token ?? getStoredToken() });

  return {
    login: (username: string, password: string) =>
      requestRoot<{ token: string; user_data?: Record<string, unknown> }>('/login/', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      }),

    getCurrentUser: () => requestRoot<Record<string, unknown>>('/user/', withToken()),

    listSkills: () => request<unknown[]>('/skills/'),
    listDirectory: (params: Record<string, string> = {}) => {
      const qs = new URLSearchParams(params).toString();
      return request<unknown[]>(`/${qs ? `?${qs}` : ''}`);
    },
    listExperts: (params: Record<string, string> = {}) => {
      const qs = new URLSearchParams(params).toString();
      return request<unknown[]>(`/experts/${qs ? `?${qs}` : ''}`);
    },
    getExpert: (userId: number) => request<Record<string, unknown>>(`/experts/${userId}/`),
    getProfile: (userId?: number) =>
      request<Record<string, unknown>>(userId ? `/profile/${userId}/` : '/profile/', withToken()),
    updateProfile: (data: Record<string, unknown>) =>
      request<Record<string, unknown>>('/profile/', { ...withToken(), method: 'PUT', body: JSON.stringify(data) }),
    bookExpert: (data: Record<string, unknown>) =>
      request<Record<string, unknown>>('/book/', { ...withToken(), method: 'POST', body: JSON.stringify(data) }),
    listBookings: (role = 'all') =>
      request<unknown[]>(`/bookings/?direct_only=true&role=${role}`, withToken()),
    respondBooking: (gigId: number, action: string) =>
      request<Record<string, unknown>>(`/bookings/${gigId}/respond/`, {
        ...withToken(),
        method: 'POST',
        body: JSON.stringify({ action }),
      }),
    listRequests: (params: Record<string, string> = {}) => {
      const qs = new URLSearchParams(params).toString();
      return request<unknown[]>(`/requests/${qs ? `?${qs}` : ''}`, withToken());
    },
    createRequest: (data: Record<string, unknown>) =>
      request<Record<string, unknown>>('/requests/create/', {
        ...withToken(),
        method: 'POST',
        body: JSON.stringify(data),
      }),
    applyToRequest: (id: number) =>
      request<Record<string, unknown>>(`/requests/${id}/apply/`, { ...withToken(), method: 'POST', body: '{}' }),
  };
}
