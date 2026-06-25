export interface UserSummary {
  id: number;
  username: string;
  first_name?: string;
  last_name?: string;
  profile_pics?: string;
  is_verified?: boolean;
}

export interface PostImage {
  id: number;
  post_image: string;
}

export interface Post {
  id: number;
  postContent?: string;
  timestamp?: string;
  author?: UserSummary;
  images?: PostImage[];
  total_reactions?: number;
  total_comments?: number;
  user_reaction?: string | null;
  reaction_counts?: Record<string, number>;
  market_listing?: ProductSummary | null;
}

export interface Comment {
  id: number;
  content: string;
  timestamp?: string;
  author?: UserSummary;
  likes_count?: number;
  user_liked?: boolean;
}

export interface ProductImage {
  id: number;
  image: string;
}

export interface ProductSummary {
  id: number;
  title: string;
  price: number | string;
  currency?: { currencyName?: string };
  images?: ProductImage[];
  seller_id?: number;
  seller_username?: string;
  seller_profile_pics?: string;
  category?: { id: number; name: string };
  description?: string;
  status?: string;
  state?: string;
}

export interface CartItem {
  id: number;
  product: ProductSummary;
  quantity: number;
  subtotal?: number;
}

export interface CartGroup {
  seller_id: number;
  seller_name?: string;
  items: CartItem[];
  delivery_fee?: number;
  subtotal?: number;
}

export interface CartResponse {
  items?: CartItem[];
  groups?: CartGroup[];
  grand_total?: number;
  items_subtotal?: number;
}

export interface Order {
  id: number;
  status: string;
  total_amount?: number;
  created_at?: string;
  items?: { product_title?: string; quantity?: number; price?: number }[];
}

export interface Gig {
  id: number;
  title: string;
  description?: string;
  budget?: number | string;
  status?: string;
  listing_type?: "hire" | "offer";
  category?: { id: number; name: string };
  currency?: { currencyName?: string };
  poster?: UserSummary;
  created_at?: string;
  location?: string;
  deadline?: string;
}

export interface GigApplication {
  id: number;
  gig: number;
  applicant?: UserSummary;
  cover_letter?: string;
  proposed_amount?: number;
  status?: string;
  created_at?: string;
}

export interface Conversation {
  id: number;
  other_user?: UserSummary;
  last_message?: { content?: string; timestamp?: string };
  unread_count?: number;
}

export interface Message {
  id: number;
  content: string;
  timestamp?: string;
  sender?: UserSummary;
  is_mine?: boolean;
}

export interface Notification {
  id: number;
  message?: string;
  is_read?: boolean;
  timestamp?: string;
  notification_type?: string;
  link?: string;
}

export interface UserProfile extends UserSummary {
  email?: string;
  bio?: string;
  city?: string;
  state?: string;
  country?: string;
  phone_number?: string;
  followers_count?: number;
  following_count?: number;
  posts_count?: number;
  is_following?: boolean;
  is_friend?: boolean;
}

export interface Paginated<T> {
  results?: T[];
  count?: number;
  next?: string | null;
  previous?: string | null;
}
