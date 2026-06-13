/**
 * SuqSphere API client for the Artisan feature.
 * Uses Token auth — same as the React Native mobile app.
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
    (typeof process !== 'undefined' && process.env?.VITE_API_BASE_URL) ||
    'https://suqsphere.com/api';
  return raw.replace(/\/$/, '');
}

type RequestOptions = RequestInit & { token?: string | null };

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { token, headers, ...rest } = options;
  const authToken = token ?? getStoredToken();
  const res = await fetch(`${baseUrl()}${path.startsWith('/') ? path : `/${path}`}`, {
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

export interface LoginResponse {
  token: string;
  user_id: number;
}

export interface ArtisanSkill {
  id: number;
  name: string;
  slug: string;
  description: string;
  icon: string;
}

export interface ArtisanListItem {
  id: number;
  user_id: number;
  name: string;
  avatar: string | null;
  country: string;
  state: string;
  city: string;
  skills_description: string;
  skills: ArtisanSkill[];
  primary_skill: ArtisanSkill | null;
  is_active: boolean;
  portfolio_preview: { id: number; image_url: string | null }[];
}

export interface ArtisanProfile extends ArtisanListItem {
  user: Record<string, unknown>;
  email: string;
  phone: string;
  work_photos: { id: number; image_url: string | null; order: number }[];
  work_videos: { id: number; video_url: string; order: number }[];
  created_at: string;
  updated_at: string;
}

export interface ClientRequest {
  id: number;
  country: string;
  state: string;
  city: string;
  skill: ArtisanSkill;
  client_name: string;
  client_email: string;
  client_phone: string;
  message: string;
  status: 'open' | 'contacted' | 'closed';
  applied_by_me: boolean;
  applications_count: number;
  created_at: string;
}

export function createSuqsphereApi(token?: string | null) {
  const withToken = (init?: RequestOptions) => ({ ...init, token: token ?? getStoredToken() });

  return {
    // —— Auth ——
    login: (username: string, password: string) =>
      request<LoginResponse>('/login/', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      }),

    getCurrentUser: () => request<Record<string, unknown>>('/user/', withToken()),

    // —— Artisans ——
    listArtisanSkills: () => request<ArtisanSkill[]>('/artisan-skills/'),

    listArtisans: (params: Record<string, string | number | undefined> = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== '') qs.set(k, String(v));
      });
      const q = qs.toString();
      return request<ArtisanListItem[]>(`/artisans/${q ? `?${q}` : ''}`);
    },

    getArtisanProfile: (userId?: number) =>
      request<ArtisanProfile>(userId ? `/artisan-profile/${userId}/` : '/artisan-profile/', withToken()),

    updateArtisanProfile: (data: Record<string, unknown>) =>
      request<ArtisanProfile>('/artisan-profile/', {
        ...withToken(),
        method: 'PUT',
        body: JSON.stringify(data),
      }),

    uploadWorkPhoto: (file: File, order = 0) => {
      const form = new FormData();
      form.append('image', file);
      form.append('order', String(order));
      return request<{ id: number; image_url: string }>('/artisan-work-photos/', {
        ...withToken(),
        method: 'POST',
        body: form,
      });
    },

    deleteWorkPhoto: (id: number) =>
      request<void>(`/artisan-work-photos/${id}/`, { ...withToken(), method: 'DELETE' }),

    // —— Client requests ——
    listClientRequests: (params: Record<string, string | boolean | undefined> = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== '') qs.set(k, v === true ? 'true' : String(v));
      });
      const q = qs.toString();
      return request<ClientRequest[]>(`/client-requests/${q ? `?${q}` : ''}`, withToken());
    },

    createClientRequest: (data: {
      country: string;
      state: string;
      city: string;
      skill_id: number;
      client_name: string;
      client_email: string;
      client_phone: string;
      message?: string;
    }) =>
      request<{ request: ClientRequest; suggested_artisans: ArtisanListItem[] }>('/client-requests/create/', {
        ...withToken(),
        method: 'POST',
        body: JSON.stringify(data),
      }),

    getClientRequest: (id: number) =>
      request<ClientRequest>(`/client-requests/${id}/`, withToken()),

    applyToClientRequest: (id: number) =>
      request<{ detail: string; application_id: number }>(`/client-requests/${id}/apply/`, {
        ...withToken(),
        method: 'POST',
        body: JSON.stringify({}),
      }),

    matchArtisans: (params: { request_id?: number; skill?: number; state?: string; country?: string }) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== '') qs.set(k, String(v));
      });
      return request<ArtisanListItem[]>(`/artisan-match/?${qs}`, withToken());
    },
  };
}
