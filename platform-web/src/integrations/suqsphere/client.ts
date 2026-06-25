/**
 * SuqSphere Django API client — replaces Supabase for handy-pros-africa.
 * All artisan/hire endpoints live under /api/artisan/
 * Auth uses the same /api/login/ and /api/register/ as the main SuqSphere app.
 */
import { formatApiError, suggestUsernameFromEmail } from '@/lib/authErrors';
const TOKEN_KEY = 'suqsphere_auth_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

function apiBase(): string {
  const env = import.meta.env.VITE_API_BASE_URL as string | undefined;
  if (env) return env.replace(/\/$/, '');
  if (typeof window !== 'undefined') {
    return `${window.location.origin}/api`;
  }
  return 'https://suqsphere.com/api';
}

function artisanBase() {
  return `${apiBase()}/artisan`;
}

type FetchOpts = RequestInit & { auth?: boolean };

function parseErrorMessage(data: unknown, statusText: string): string {
  return formatApiError(data, statusText || 'HTTP error');
}

async function request<T>(url: string, opts: FetchOpts = {}): Promise<T> {
  const { auth = true, headers, ...rest } = opts;
  const token = getToken();
  const res = await fetch(url, {
    ...rest,
    headers: {
      ...(rest.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(auth && token ? { Authorization: `Token ${token}` } : {}),
      ...headers,
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = parseErrorMessage(data, res.statusText);
    const err = new Error(msg || `HTTP ${res.status}`) as Error & { code?: string; status?: number };
    if (data && typeof data === 'object' && 'code' in data) {
      err.code = String((data as { code?: string }).code);
    }
    err.status = res.status;
    throw err;
  }
  return data as T;
}

export const suqsphereApi = {
  // Auth — same endpoints as SuqSphere mobile (/api/login/, /api/register/)
  login: (usernameOrEmail: string, password: string) =>
    request<{ token: string; user_data: Record<string, unknown> }>(`${apiBase()}/login/`, {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ username: usernameOrEmail.trim(), password }),
    }),

  register: (data: {
    username: string;
    email: string;
    password: string;
    first_name: string;
    last_name?: string;
    phone_number?: string;
    city?: string;
    state?: string;
    country?: string;
    profilePic?: File | null;
  }) => {
    const fd = new FormData();
    fd.append('username', data.username.trim());
    fd.append('email', data.email.trim());
    fd.append('password', data.password);
    fd.append('first_name', data.first_name.trim());
    fd.append('last_name', (data.last_name || '').trim());
    fd.append('phone_number', (data.phone_number || '').trim());
    fd.append('city', (data.city || '').trim());
    fd.append('state', (data.state || '').trim());
    fd.append('country', data.country || 'Nigeria');
    if (data.profilePic) fd.append('profile_pics', data.profilePic);
    return request<{ message: string; email?: string }>(`${apiBase()}/register/`, {
      method: 'POST',
      auth: false,
      body: fd,
    });
  },

  suggestUsername: suggestUsernameFromEmail,

  changePassword: (old_password: string, new_password: string, confirm_password: string) =>
    request<{ message: string }>(`${apiBase()}/change-password/`, {
      method: 'POST',
      body: JSON.stringify({ old_password, new_password, confirm_password }),
    }),

  passwordReset: (email: string) =>
    request<{ detail: string }>(`${apiBase()}/password-reset/`, {
      method: 'POST',
      auth: false,
      body: JSON.stringify({ email }),
    }),

  // Profile
  getMe: () => request<{ profile: HireProfile; expert_profile: HireExpertProfile | null }>(`${artisanBase()}/me/`),
  getArtisanProfile: () => request<ArtisanProfileRow>(`${artisanBase()}/profile/`),
  updateArtisanProfile: (data: Record<string, unknown>) =>
    request<ArtisanProfileRow>(`${artisanBase()}/profile/`, { method: 'PUT', body: JSON.stringify(data) }),
  updateExpertProfile: (data: Record<string, unknown>) =>
    request(`${artisanBase()}/expert-profile/`, { method: 'PUT', body: JSON.stringify(data) }),

  // Work portfolio
  listWorkPhotos: () => request<WorkPhotoRow[]>(`${artisanBase()}/work-photos/`),
  uploadWorkPhoto: (file: File) => {
    const fd = new FormData();
    fd.append('image', file);
    return request<WorkPhotoRow>(`${artisanBase()}/work-photos/`, { method: 'POST', body: fd });
  },
  deleteWorkPhoto: (id: number) =>
    request(`${artisanBase()}/work-photos/${id}/`, { method: 'DELETE' }),
  listWorkVideos: () => request<WorkVideoRow[]>(`${artisanBase()}/work-videos/`),
  uploadWorkVideo: (data: FormData) =>
    request<WorkVideoRow>(`${artisanBase()}/work-videos/`, { method: 'POST', body: data }),
  deleteWorkVideo: (id: number) =>
    request(`${artisanBase()}/work-videos/${id}/`, { method: 'DELETE' }),

  // Locations (global country/state/city picker)
  listCountries: () =>
    request<LocationRow[]>(`${apiBase()}/locations/countries/`, { auth: false }),
  listStates: (countryCode = 'NG') =>
    request<LocationRow[]>(`${apiBase()}/locations/states/?country_code=${countryCode}`, { auth: false }),
  listCities: (stateCode: string, countryCode = 'NG') =>
    request<LocationRow[]>(
      `${apiBase()}/locations/cities/?country_code=${countryCode}&state_code=${encodeURIComponent(stateCode)}`,
      { auth: false },
    ),

  // Bookings (direct artisan gigs — mirrors mobile listBookings)
  listBookings: (role: 'client' | 'expert' | 'all' = 'client') =>
    request<GigBookingRow[]>(`${artisanBase()}/bookings/?direct_only=true&role=${role}`),

  // Experts
  listExperts: (params: Record<string, string> = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request<ExpertApiRow[]>(`${artisanBase()}/experts/${qs ? `?${qs}` : ''}`, { auth: false });
  },
  getExpert: (userId: string | number) =>
    request<ExpertApiRow>(`${artisanBase()}/experts/${userId}/`, { auth: false }),
  listSkills: () => request<SkillRow[]>(`${artisanBase()}/skills/`, { auth: false }),
  getReviews: (userId: string | number) =>
    request<ReviewApiRow[]>(`${apiBase()}/service-reviews/${userId}/`, { auth: false }),

  // Booking
  bookExpert: (data: Record<string, unknown>) =>
    request<GigRow>(`${artisanBase()}/book/`, { method: 'POST', body: JSON.stringify(data) }),
  postOpenJob: (data: Record<string, unknown>) =>
    request<JobRow>(`${artisanBase()}/jobs/post/`, { method: 'POST', body: JSON.stringify(data) }),
  listOpenJobs: (params: Record<string, string> = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request<JobRow[]>(`${artisanBase()}/jobs/open/${qs ? `?${qs}` : ''}`);
  },

  // Jobs (handy-pros layer)
  listJobs: (role?: string) => {
    const qs = role ? `?role=${role}` : '';
    return request<JobRow[]>(`${artisanBase()}/jobs/${qs}`);
  },
  getJob: (id: string | number) => request<JobRow>(`${artisanBase()}/jobs/${id}/`),
  updateJobStatus: (id: string | number, status: string) =>
    request<JobRow>(`${artisanBase()}/jobs/${id}/status/`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  respondBooking: (gigId: number, action: string) =>
    request(`${artisanBase()}/bookings/${gigId}/respond/`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    }),

  // Messages
  getJobMessages: (jobId: string | number, otherUserId?: string | number) => {
    const qs = otherUserId ? `?other_user_id=${otherUserId}` : '';
    return request<MessageRow[]>(`${artisanBase()}/jobs/${jobId}/messages/${qs}`);
  },
  sendJobMessage: (jobId: string | number, content: string, otherUserId?: string | number) =>
    request<MessageRow>(`${artisanBase()}/jobs/${jobId}/messages/`, {
      method: 'POST',
      body: JSON.stringify({
        content,
        ...(otherUserId != null ? { other_user_id: otherUserId } : {}),
      }),
    }),

  // Quotes
  listQuotes: (jobId: string | number) => request<QuoteRow[]>(`${artisanBase()}/jobs/${jobId}/quotes/`),
  sendQuote: (
    jobId: string | number,
    data: {
      amount?: number;
      message?: string;
      quote_type?: string;
      milestones?: { title: string; amount: number; description?: string; sort_order?: number }[];
    },
  ) =>
    request<QuoteRow>(`${artisanBase()}/jobs/${jobId}/quotes/`, { method: 'POST', body: JSON.stringify(data) }),
  quoteAction: (jobId: string | number, quoteId: string | number, action: 'accept' | 'reject') =>
    request(`${artisanBase()}/jobs/${jobId}/quotes/${quoteId}/action/`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    }),

  // Payments
  listTransactions: () => request<TransactionRow[]>(`${artisanBase()}/transactions/`),
  // Wallet
  walletStatus: () => request<{ balances?: { available?: number; ledger?: number } }>(`${apiBase()}/wallet/embedly/`),

  // Payments (SuqSphere wallet)
  completeMilestone: (jobId: string | number, milestoneId: string | number) =>
    request<{ milestone: MilestoneRow; job: JobRow }>(
      `${artisanBase()}/jobs/${jobId}/milestones/${milestoneId}/`,
      { method: 'PATCH', body: JSON.stringify({}) },
    ),
  milestoneRelease: (milestoneId: string | number) =>
    request<{ success: boolean; milestone: MilestoneRow; job: JobRow }>(
      `${artisanBase()}/payments/milestone-release/`,
      { method: 'POST', body: JSON.stringify({ milestoneId }) },
    ),

  walletPay: (data: { jobId: string; amount?: number; quoteId?: string; milestoneId?: string }) =>
    request<{
      success: boolean; payment_method: string; reference: string;
      quote_amount?: number; platform_fee?: number; total_due?: number;
      transaction?: TransactionRow; job?: JobRow; milestone?: MilestoneRow;
      message?: string; error?: string;
    }>(`${artisanBase()}/payments/initialize/`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  paystackInitialize: (data: { jobId: string; amount?: number; quoteId?: string; milestoneId?: string }) =>
    request<{
      success: boolean; payment_method: string; reference: string;
      quote_amount?: number; platform_fee?: number; total_due?: number;
      message?: string; error?: string;
    }>(`${artisanBase()}/payments/initialize/`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  paystackVerify: (reference: string) =>
    request(`${artisanBase()}/payments/verify/`, {
      method: 'POST',
      body: JSON.stringify({ reference }),
    }),
  paystackRelease: (jobId: string, action: 'release' | 'refund') =>
    request(`${artisanBase()}/payments/release/`, {
      method: 'POST',
      body: JSON.stringify({ jobId, action }),
    }),

  // Reviews
  createReview: (data: Record<string, unknown>) =>
    request(`${artisanBase()}/reviews/create/`, { method: 'POST', body: JSON.stringify(data) }),

  // Admin
  adminOverview: () => request(`${artisanBase()}/admin/overview/`),
};

// API response shapes
export interface SkillRow { id: number; name: string; slug: string; icon?: string; description?: string }
export interface ExpertApiRow {
  user_id: number; name: string; avatar?: string; bio?: string;
  primary_skill?: { id: number; name: string };
  skills?: { id: number; name: string }[];
  state?: string; city?: string; phone?: string; email?: string;
  latitude?: number | null; longitude?: number | null; distance_km?: number | null;
  rating?: number; review_count?: number; hourly_rate?: number;
  availability?: string; is_verified?: boolean; completed_jobs?: number;
  work_photos?: { id: number; image_url: string }[];
  profile?: Record<string, unknown>;
}
export interface MilestoneRow {
  id: string;
  title: string;
  description?: string;
  amount: number;
  platform_fee: number;
  total_with_fee: number;
  sort_order: number;
  status: string;
  completed_at?: string | null;
  funded_at?: string | null;
  paid_out_at?: string | null;
  escrow_status?: string | null;
}
export interface LocationRow { code: string; name: string }
export interface WorkPhotoRow { id: number; image_url: string; order?: number }
export interface WorkVideoRow {
  id: number; video_url?: string; video_play_url?: string; title?: string; order?: number;
}
export interface ArtisanProfileRow {
  id: number;
  country?: string; state?: string; city?: string;
  email?: string; phone?: string;
  skills_description?: string;
  skills?: SkillRow[];
  work_photos?: WorkPhotoRow[];
  work_videos?: WorkVideoRow[];
  user?: { id: number; username: string; first_name?: string; last_name?: string; profile_pics?: string };
}
export interface GigBookingRow {
  id: number; title: string; description?: string;
  status: string; hire_status?: string; status_display?: string;
  budget?: number; created_at?: string;
}
export interface JobRow {
  id: string; client_id: string; client_name?: string; client_avatar_url?: string | null;
  expert_id: string; expert_name?: string; category_id: string;
  required_skill_name?: string | null;
  title: string; description: string; status: string;
  is_open_job?: boolean;
  scheduled_date?: string; scheduled_time?: string;
  location_state?: string; location_city?: string; location_area?: string; location_address?: string;
  estimated_budget?: number;
  agreed_price?: number | null;
  price: number; is_funded?: boolean;
  accepted_quote?: QuoteRow | null;
  pending_quote?: QuoteRow | null;
  viewer_quote?: QuoteRow | null;
  pending_quotes?: QuoteRow[];
  milestones?: MilestoneRow[];
  next_milestone?: MilestoneRow | null;
  payment_summary?: {
    quote_amount: number;
    platform_fee: number;
    total_due: number;
    fee_rate: number;
    milestone_id?: string;
    milestone_title?: string;
  } | null;
  viewer_is_client?: boolean;
  viewer_is_expert?: boolean;
  viewer_can_quote?: boolean;
  created_at: string; updated_at: string;
}
export interface QuoteRow {
  id: string; gig_id: string; expert_id: string;
  expert_name?: string; expert_username?: string;
  quote_type: string; amount: number; platform_fee: number; total_with_fee: number;
  message: string; status: string; created_at: string;
  milestones?: MilestoneRow[];
}
export interface MessageRow {
  id: string; job_id: string; sender_id: string; receiver_id: string;
  content: string; is_read: boolean; created_at: string;
}
export interface TransactionRow {
  id: string; job_id: string; amount: number; platform_fee: number;
  expert_amount: number; paystack_reference: string; status: string; created_at: string;
}
export interface GigRow { id: number; title: string; hire_status?: string; [k: string]: unknown }
export interface ReviewApiRow {
  id: number; rating: number; comment: string;
  reviewer?: { username: string }; created_at: string;
}
export interface HireProfile {
  id: string; user_type: 'client' | 'expert' | 'admin';
  full_name: string; phone: string | null; email: string | null;
  avatar_url: string | null; state: string | null; city: string | null; country: string | null; area: string | null;
}
export interface HireExpertProfile {
  id: string; category_id: string | null; bio: string | null;
  years_experience: number; hourly_rate: number | null;
  availability: 'available' | 'busy' | 'unavailable';
  is_verified: boolean; is_top_rated: boolean;
  avg_rating: number; review_count: number; completed_jobs: number;
}
