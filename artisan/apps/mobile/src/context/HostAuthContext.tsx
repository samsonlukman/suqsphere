import { createContext, useContext } from "react";
import type { HostAuthContextValue } from "./hostAuthTypes";

/** Host app auth context — Artisan reads tokens from here only. */
export const HostAuthContext = createContext<HostAuthContextValue>({
  token: null,
  user: null,
  isAuthenticated: false,
});

/** Returns the host auth context value. */
export function useHostAuthContext(): HostAuthContextValue {
  return useContext(HostAuthContext);
}
