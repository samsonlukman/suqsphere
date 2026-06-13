/** OpenAPI-aligned Artisan API types (stub). */
export type BookingStatus =
  | "draft"
  | "pending_payment"
  | "confirmed"
  | "in_progress"
  | "completed"
  | "cancelled"
  | "disputed";

export interface ArtisanSkill {
  id: number;
  name: string;
}

export interface ArtisanExpertListItem {
  id: number;
  user_id: number;
  name: string;
}

export interface ArtisanMeProfile {
  id: number;
  full_name: string;
}

export interface ArtisanBooking {
  id: number;
  status: BookingStatus;
}
