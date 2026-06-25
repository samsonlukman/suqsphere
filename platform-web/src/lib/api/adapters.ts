import type { Post, UserProfile, UserSummary } from "@/lib/types";

/** Django PostSerializer uses `user` and `post_images`; UI uses `author` and `images`. */
export function normalizePost(raw: Record<string, unknown>): Post {
  const userRaw = (raw.user ?? raw.author) as Record<string, unknown> | undefined;
  const author: UserSummary | undefined = userRaw
    ? {
        id: userRaw.id as number,
        username: (userRaw.username as string) || "",
        first_name: userRaw.first_name as string | undefined,
        last_name: userRaw.last_name as string | undefined,
        profile_pics: userRaw.profile_pics as string | undefined,
        is_verified: (userRaw.verified as boolean) ?? false,
      }
    : undefined;

  const imgs = (raw.post_images ?? raw.images ?? []) as { id: number; post_image: string }[];

  return {
    id: raw.id as number,
    postContent: raw.postContent as string | undefined,
    timestamp: raw.timestamp as string | undefined,
    author,
    images: imgs.map((img) => ({ id: img.id, post_image: img.post_image })),
    total_reactions: (raw.total_reactions as number) ?? 0,
    total_comments: (raw.total_comments as number) ?? 0,
    user_reaction: (raw.user_reaction as string | null) ?? null,
  };
}

/** Extract posts from index, random-posts, or profile API shapes. */
export function extractPosts(data: unknown): Post[] {
  if (!data) return [];
  if (Array.isArray(data)) {
    return data.map((item) => normalizePost(item as Record<string, unknown>));
  }
  if (typeof data !== "object") return [];

  const obj = data as Record<string, unknown>;

  if (Array.isArray(obj.posts)) {
    return obj.posts.map((item) => normalizePost(item as Record<string, unknown>));
  }

  const results = obj.results;
  if (Array.isArray(results)) {
    return results.map((item) => normalizePost(item as Record<string, unknown>));
  }
  if (results && typeof results === "object") {
    const nested = results as Record<string, unknown>;
    if (Array.isArray(nested.posts)) {
      return nested.posts.map((item) => normalizePost(item as Record<string, unknown>));
    }
  }

  return [];
}

export function normalizeUserProfile(data: unknown): UserProfile {
  if (!data || typeof data !== "object") {
    throw new Error("Invalid profile response");
  }

  const obj = data as Record<string, unknown>;

  // Paginated profile: { results: { user, posts, is_following, ... } }
  if (obj.results && typeof obj.results === "object" && !Array.isArray(obj.results)) {
    const results = obj.results as Record<string, unknown>;
    const user = results.user as Record<string, unknown>;
    const followers = results.followers_count;
    const following = results.following_count;
    return {
      id: user.id as number,
      username: user.username as string,
      first_name: user.first_name as string | undefined,
      last_name: user.last_name as string | undefined,
      profile_pics: user.profile_pics as string | undefined,
      bio: (user.about as string) || (user.bio as string),
      city: user.city as string | undefined,
      state: user.state as string | undefined,
      country: user.country as string | undefined,
      phone_number: user.phone_number as string | undefined,
      email: user.email as string | undefined,
      is_following: results.is_following as boolean | undefined,
      is_friend: results.is_friend as boolean | undefined,
      followers_count: Array.isArray(followers) ? followers.length : undefined,
      following_count: Array.isArray(following) ? following.length : undefined,
      posts_count: Array.isArray(results.posts) ? (results.posts as unknown[]).length : undefined,
    };
  }

  // /api/user/ direct user object
  return {
    id: obj.id as number,
    username: obj.username as string,
    first_name: obj.first_name as string | undefined,
    last_name: obj.last_name as string | undefined,
    profile_pics: obj.profile_pics as string | undefined,
    bio: (obj.about as string) || (obj.bio as string),
    city: obj.city as string | undefined,
    state: obj.state as string | undefined,
    country: obj.country as string | undefined,
    phone_number: obj.phone_number as string | undefined,
    email: obj.email as string | undefined,
  };
}
