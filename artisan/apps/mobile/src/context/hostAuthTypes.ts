/** Host session shape consumed by the Artisan module adapter. */
export interface HostAuthUser {
  id: number;
  email?: string;
  username?: string;
}

/**
 * SecureStore key used by the SuqSphere host for the session token.
 * Artisan reads this key only — never writes a separate copy.
 */
export const HOST_AUTH_TOKEN_STORAGE_KEY = "suqsphere_auth_token";

/** Host auth context contract — implemented by the SuqSphere app shell. */
export interface HostAuthContextValue {
  token: string | null;
  user: HostAuthUser | null;
  isAuthenticated: boolean;
  /**
   * Optional host token refresh (e.g. JWT rotation).
   * When provided, `useHostAuth().refresh` delegates here instead of SecureStore.
   */
  refresh?: () => Promise<string | null>;
}
