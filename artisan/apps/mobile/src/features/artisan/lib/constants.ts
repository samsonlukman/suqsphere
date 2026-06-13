import type { BookingStatus } from "../api/types";

/** Categories, status enums, and colors (stub). */
export const ARTISAN_COLORS = {
  primary: "#354b32",
  accent: "#fee367",
} as const;

export const BOOKING_STATUS_ORDER: readonly BookingStatus[] = ["draft", "confirmed", "completed"];

export const DEFAULT_NEARBY_RADIUS_KM = 15;
