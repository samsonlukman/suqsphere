/** Build absolute URL for an artisan app route (respects /artisan basename in prod). */
export function buildArtisanUrl(path: string): string {
  const base = (import.meta.env.BASE_URL || '/').replace(/\/$/, '');
  const segment = path.startsWith('/') ? path : `/${path}`;
  const fullPath = `${base}${segment}`.replace(/\/{2,}/g, '/');
  return `${window.location.origin}${fullPath}`;
}

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      return true;
    } catch {
      return false;
    }
  }
}

export function canNativeShare(data?: ShareData): boolean {
  if (typeof navigator.share !== 'function') return false;
  if (data && typeof navigator.canShare === 'function') {
    try {
      return navigator.canShare(data);
    } catch {
      return true;
    }
  }
  return true;
}
