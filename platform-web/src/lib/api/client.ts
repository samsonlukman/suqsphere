import { formatApiError, suggestUsernameFromEmail } from "@/lib/authErrors";
import { extractPosts, normalizePost, normalizeUserProfile } from "@/lib/api/adapters";
import type {
  CartResponse,
  Comment,
  Conversation,
  Gig,
  GigApplication,
  Message,
  Notification,
  Order,
  Paginated,
  Post,
  ProductSummary,
  UserProfile,
  UserSummary,
} from "@/lib/types";

export const TOKEN_KEY = "suqsphere_auth_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

function apiBase(): string {
  const env = import.meta.env.VITE_API_BASE_URL as string | undefined;
  if (env) return env.replace(/\/$/, "");
  if (typeof window !== "undefined") return `${window.location.origin}/api`;
  return "https://suqsphere.com/api";
}

type FetchOpts = RequestInit & { auth?: boolean };

async function request<T>(url: string, opts: FetchOpts = {}): Promise<T> {
  const { auth = true, headers, ...rest } = opts;
  const token = getToken();
  const res = await fetch(url, {
    ...rest,
    headers: {
      ...(rest.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(auth && token ? { Authorization: `Token ${token}` } : {}),
      ...headers,
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const msg = formatApiError(data, res.statusText);
    const err = new Error(msg || `HTTP ${res.status}`) as Error & { status?: number };
    err.status = res.status;
    throw err;
  }
  return data as T;
}

function unwrapList<T>(data: T[] | Paginated<T>): T[] {
  if (Array.isArray(data)) return data;
  return data.results ?? [];
}

export const api = {
  // Auth
  login: (username: string, password: string) =>
    request<{ token: string; user_data: Record<string, unknown> }>(`${apiBase()}/login/`, {
      method: "POST",
      auth: false,
      body: JSON.stringify({ username: username.trim(), password }),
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
    fd.append("username", data.username.trim());
    fd.append("email", data.email.trim());
    fd.append("password", data.password);
    fd.append("first_name", data.first_name.trim());
    fd.append("last_name", (data.last_name || "").trim());
    fd.append("phone_number", (data.phone_number || "").trim());
    fd.append("city", (data.city || "").trim());
    fd.append("state", (data.state || "").trim());
    fd.append("country", data.country || "Nigeria");
    if (data.profilePic) fd.append("profile_pics", data.profilePic);
    return request<{ message: string }>(`${apiBase()}/register/`, { method: "POST", auth: false, body: fd });
  },

  suggestUsername: suggestUsernameFromEmail,

  passwordReset: (email: string) =>
    request<{ detail: string }>(`${apiBase()}/password-reset/`, {
      method: "POST",
      auth: false,
      body: JSON.stringify({ email }),
    }),

  getCurrentUser: () =>
    request<Record<string, unknown>>(`${apiBase()}/user/`).then(normalizeUserProfile),

  // Social feed
  getFriendsFeed: (page = 1) =>
    request<unknown>(`${apiBase()}/index?page=${page}`).then(extractPosts),

  getPublicFeed: (page = 1) =>
    request<unknown>(`${apiBase()}/random-posts?page=${page}`).then(extractPosts),

  getPost: (id: number) =>
    request<Record<string, unknown>>(`${apiBase()}/post/${id}/`).then(normalizePost),

  createPost: (content: string, images?: File[]) => {
    const fd = new FormData();
    fd.append("postContent", content);
    images?.forEach((f) => fd.append("images", f));
    return request<Post>(`${apiBase()}/posts/create/`, { method: "POST", body: fd });
  },

  toggleReaction: (postId: number, reactionType: string) =>
    request<{ total_reactions: number; has_reacted: boolean }>(
      `${apiBase()}/posts/${postId}/add-remove-reaction/${reactionType}/`,
      { method: "POST" }
    ),

  getComments: (postId: number) =>
    request<Comment[] | Paginated<Comment>>(`${apiBase()}/comments/?post=${postId}`).then(unwrapList),

  addComment: (postId: number, content: string) =>
    request<Comment>(`${apiBase()}/comments/`, {
      method: "POST",
      body: JSON.stringify({ post: postId, content }),
    }),

  likeComment: (commentId: number) =>
    request<{ likes_count: number; user_liked: boolean }>(
      `${apiBase()}/comments/${commentId}/like_toggle/`,
      { method: "POST" }
    ),

  // Profile
  getProfile: (userId: number) =>
    request<unknown>(`${apiBase()}/profile/${userId}/`).then(normalizeUserProfile),

  getUserPosts: (userId: number) =>
    request<unknown>(`${apiBase()}/profile/${userId}/`).then(extractPosts),

  editProfile: (data: FormData) =>
    request<UserProfile>(`${apiBase()}/profile/edit/`, { method: "POST", body: data }),

  follow: (userId: number) => request(`${apiBase()}/follow/${userId}/`, { method: "POST" }),

  unfriend: (userId: number) => request(`${apiBase()}/unfriend/${userId}/`, { method: "POST" }),

  getFriends: () => request<UserSummary[] | Paginated<UserSummary>>(`${apiBase()}/friends/`).then(unwrapList),

  // Search
  search: (q: string) => request<Record<string, unknown>>(`${apiBase()}/search/?q=${encodeURIComponent(q)}`),

  // Messages
  getConversations: () =>
    request<Conversation[] | Paginated<Conversation>>(`${apiBase()}/conversations/`).then(unwrapList),

  getMessages: (conversationId: number) =>
    request<Message[] | Paginated<Message>>(`${apiBase()}/conversations/${conversationId}/messages/`).then(
      unwrapList
    ),

  sendMessage: (conversationId: number, content: string) =>
    request<Message>(`${apiBase()}/conversations/${conversationId}/messages/`, {
      method: "POST",
      body: JSON.stringify({ content }),
    }),

  startConversation: (userId: number) =>
    request<Conversation>(`${apiBase()}/conversations/start/`, {
      method: "POST",
      body: JSON.stringify({ user_id: userId }),
    }),

  // Notifications
  getNotifications: () =>
    request<Notification[] | Paginated<Notification>>(`${apiBase()}/notifications`).then(unwrapList),

  // Marketplace
  getProducts: (params?: Record<string, string | number>) => {
    const qs = params ? "?" + new URLSearchParams(params as Record<string, string>).toString() : "";
    return request<ProductSummary[] | Paginated<ProductSummary>>(`${apiBase()}/products/${qs}`).then(unwrapList);
  },

  getFriendsProducts: () =>
    request<ProductSummary[] | Paginated<ProductSummary>>(`${apiBase()}/products/friends/`).then(unwrapList),

  getProduct: (id: number) => request<ProductSummary>(`${apiBase()}/products/${id}/`),

  getCategories: () => request<{ id: number; name: string }[]>(`${apiBase()}/categories/`),

  getMyProducts: () =>
    request<ProductSummary[] | Paginated<ProductSummary>>(`${apiBase()}/my-products/`).then(unwrapList),

  addProduct: (data: FormData) =>
    request<ProductSummary>(`${apiBase()}/products/add/`, { method: "POST", body: data }),

  updateProductStatus: (id: number, status: string) =>
    request(`${apiBase()}/products/${id}/update-status/`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  deleteProduct: (id: number) => request(`${apiBase()}/products/${id}/delete/`, { method: "DELETE" }),

  getCart: () => request<CartResponse>(`${apiBase()}/cart/`),

  addToCart: (productId: number, quantity = 1) =>
    request(`${apiBase()}/cart/`, {
      method: "POST",
      body: JSON.stringify({ product_id: productId, quantity }),
    }),

  updateCartItem: (itemId: number, quantity: number) =>
    request(`${apiBase()}/cart/update-item/`, {
      method: "PATCH",
      body: JSON.stringify({ item_id: itemId, quantity }),
    }),

  removeCartItem: (itemId: number) =>
    request(`${apiBase()}/cart/`, { method: "DELETE", body: JSON.stringify({ item_id: itemId }) }),

  checkoutWallet: (payload: { buyer_email: string; buyer_phone: string }) =>
    request<{ message: string; order_ids?: number[] }>(`${apiBase()}/market/checkout-wallet/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getWallet: () => request<{ balance?: number; available?: number }>(`${apiBase()}/wallet/embedly/`),

  getOrders: () => request<Order[] | Paginated<Order>>(`${apiBase()}/orders/`).then(unwrapList),

  getSales: () => request<Order[] | Paginated<Order>>(`${apiBase()}/sales/`).then(unwrapList),

  // Gigs
  getServiceCategories: () => request<{ id: number; name: string }[]>(`${apiBase()}/service-categories/`),

  getGigs: (params?: Record<string, string | number>) => {
    const qs = params ? "?" + new URLSearchParams(params as Record<string, string>).toString() : "";
    return request<Gig[] | Paginated<Gig>>(`${apiBase()}/gigs/${qs}`).then(unwrapList);
  },

  getGig: (id: number) => request<Gig>(`${apiBase()}/gigs/${id}/`),

  getMyGigs: () => request<Gig[] | Paginated<Gig>>(`${apiBase()}/gigs/my-gigs/`).then(unwrapList),

  createGig: (data: Record<string, unknown>) =>
    request<Gig>(`${apiBase()}/gigs/create/`, { method: "POST", body: JSON.stringify(data) }),

  applyGig: (gigId: number, coverLetter: string, proposedAmount?: number) =>
    request<GigApplication>(`${apiBase()}/gig-applications/create/`, {
      method: "POST",
      body: JSON.stringify({
        gig: gigId,
        cover_letter: coverLetter,
        proposed_amount: proposedAmount,
      }),
    }),

  getGigApplications: (gigId: number) =>
    request<GigApplication[] | Paginated<GigApplication>>(
      `${apiBase()}/gig-applications/?gig=${gigId}`
    ).then(unwrapList),

  acceptApplication: (appId: number) =>
    request(`${apiBase()}/gig-applications/${appId}/accept/`, { method: "POST" }),

  rejectApplication: (appId: number) =>
    request(`${apiBase()}/gig-applications/${appId}/reject/`, { method: "POST" }),

  completeGig: (gigId: number) => request(`${apiBase()}/gigs/${gigId}/complete/`, { method: "POST" }),

  // Locations
  getCountries: () => request<{ code: string; name: string }[]>(`${apiBase()}/locations/countries/`),
  getStates: (country: string) =>
    request<{ code: string; name: string }[]>(`${apiBase()}/locations/states/?country=${encodeURIComponent(country)}`),
  getCities: (country: string, state: string) =>
    request<string[]>(
      `${apiBase()}/locations/cities/?country=${encodeURIComponent(country)}&state=${encodeURIComponent(state)}`
    ),
};
