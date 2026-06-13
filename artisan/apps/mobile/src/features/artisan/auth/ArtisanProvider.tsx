import { type ReactNode } from "react";
import type { ArtisanApi } from "../api/client";

/** Artisan API context hook result (stub). */
export interface ArtisanApiContextResult {}

/** Returns the shared Artisan API client (stub). */
export function useArtisanApi(): ArtisanApiContextResult {
  return {};
}

interface ArtisanProviderProps {
  children: ReactNode;
}

/** QueryClient + Zustand hydration provider (stub). */
export function ArtisanProvider({ children }: ArtisanProviderProps) {
  return children;
}

export type { ArtisanApi };
