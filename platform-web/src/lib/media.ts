export function apiOrigin(): string {
  const env = import.meta.env.VITE_API_BASE_URL as string | undefined;
  if (env) return env.replace(/\/api\/?$/, "");
  if (typeof window !== "undefined") return window.location.origin;
  return "https://suqsphere.com";
}

export function mediaUrl(path?: string | null): string {
  if (!path) return "/media/post_image/nodp.jpg";
  if (path.startsWith("http://") || path.startsWith("https://")) return path;
  const base = apiOrigin();
  return `${base}${path.startsWith("/") ? path : `/${path}`}`;
}

export function formatPrice(amount: number | string, currency = "NGN"): string {
  const n = typeof amount === "string" ? parseFloat(amount) : amount;
  if (Number.isNaN(n)) return `${currency} 0`;
  return `${currency === "NGN" ? "₦" : currency} ${n.toLocaleString()}`;
}

export function formatRelativeTime(dateString?: string): string {
  if (!dateString) return "";
  const date = new Date(dateString);
  const diff = Date.now() - date.getTime();
  const seconds = Math.floor(diff / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  if (seconds < 60) return "just now";
  if (minutes < 60) return `${minutes}m`;
  if (hours < 24) return `${hours}h`;
  if (days < 7) return `${days}d`;
  return date.toLocaleDateString();
}
