import type { ReactNode } from "react";
import { HostAuthContext } from "@/context/HostAuthContext";
import type { HostAuthContextValue } from "@/context/hostAuthTypes";

/** Demo host session for local dev — swap for real SuqSphere AuthProvider in production. */
const demoHostAuth: HostAuthContextValue = {
  token: "demo-token",
  user: { id: 1, email: "demo@suqsphere.com", username: "demo" },
  isAuthenticated: true,
  refresh: async () => demoHostAuth.token,
};

interface DemoHostProvidersProps {
  children: ReactNode;
}

/** Minimal host provider shell used only by this reference app. */
export function DemoHostProviders({ children }: DemoHostProvidersProps) {
  return (
    <HostAuthContext.Provider value={demoHostAuth}>{children}</HostAuthContext.Provider>
  );
}
