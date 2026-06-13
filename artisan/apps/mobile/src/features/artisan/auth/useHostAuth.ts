import { useCallback, useMemo } from "react";
import * as SecureStore from "expo-secure-store";
import { useHostAuthContext } from "@/context/HostAuthContext";
import { HOST_AUTH_TOKEN_STORAGE_KEY } from "@/context/hostAuthTypes";

/**
 * Normalized auth shape for the Artisan feature.
 *
 * Maps from host `HostAuthContext`:
 * - `token` → `token`
 * - `user.id` → `userId` (string)
 * - `isAuthenticated` → `isAuthenticated`
 * - `refresh` → host `refresh`, or read-only SecureStore fallback
 */
export interface HostAuthResult {
  token: string | null;
  userId: string | null;
  isAuthenticated: boolean;
  refresh: () => Promise<string | null>;
}

/** Thin adapter from the host auth context to Artisan's auth contract. */
export function useHostAuth(): HostAuthResult {
  const host = useHostAuthContext();

  const refresh = useCallback(async (): Promise<string | null> => {
    if (host.refresh) {
      return host.refresh();
    }
    try {
      return await SecureStore.getItemAsync(HOST_AUTH_TOKEN_STORAGE_KEY);
    } catch {
      return null;
    }
  }, [host.refresh]);

  return useMemo(
    () => ({
      token: host.token,
      userId: host.user?.id != null ? String(host.user.id) : null,
      isAuthenticated: host.isAuthenticated,
      refresh,
    }),
    [host.token, host.user?.id, host.isAuthenticated, refresh],
  );
}
