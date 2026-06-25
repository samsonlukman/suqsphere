/** Format Django REST / SuqSphere API error payloads for display. */
export function formatApiError(data: unknown, fallback = 'Something went wrong'): string {
  if (data == null) return fallback;
  if (typeof data === 'string') return data.trim() || fallback;

  if (typeof data === 'object' && !Array.isArray(data)) {
    const obj = data as Record<string, unknown>;
    const lines: string[] = [];

    const append = (key: string, val: unknown) => {
      if (val == null) return;
      if (Array.isArray(val)) {
        val.forEach((v) => append(key, v));
        return;
      }
      const msg = String(val).trim();
      if (!msg) return;
      if (key === 'detail' || key === 'error' || key === 'message' || key === 'non_field_errors') {
        lines.push(msg);
      } else {
        const label = key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
        lines.push(`${label}: ${msg}`);
      }
    };

    if (obj.errors && typeof obj.errors === 'object') {
      Object.entries(obj.errors as Record<string, unknown>).forEach(([k, v]) => append(k, v));
    }
    append('detail', obj.detail);
    append('message', obj.message);
    append('error', obj.error);

    const joined = lines.filter(Boolean).join('\n');
    if (joined) return joined;
  }

  return fallback;
}

export function suggestUsernameFromEmail(email: string): string {
  const local = (email.split('@')[0] || 'user').toLowerCase().replace(/[^a-z0-9_]/g, '');
  const base = local.slice(0, 20) || 'user';
  return `${base}${Math.floor(Math.random() * 9000) + 1000}`;
}

export function generateUsernameSuggestions(firstName: string, lastName: string): string[] {
  const clean = (str: string) => (str || '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const fname = clean(firstName);
  const lname = clean(lastName);
  const suggestions: string[] = [];
  if (fname && lname) {
    suggestions.push(`${fname}.${lname}`, `${fname}${lname}`, `${fname}_${lname}`, `${fname}${lname.charAt(0)}`, `${fname.charAt(0)}${lname}`);
  }
  if (fname) suggestions.push(`${fname}${Math.floor(Math.random() * 1000)}`);
  return [...new Set(suggestions)].slice(0, 3);
}

export function passwordMeetsRules(password: string): { ok: boolean; message?: string } {
  if (password.length < 8) return { ok: false, message: 'Password must be at least 8 characters' };
  if (!/[A-Z]/.test(password)) return { ok: false, message: 'Include at least one uppercase letter' };
  if (!/[a-z]/.test(password)) return { ok: false, message: 'Include at least one lowercase letter' };
  if (!/\d/.test(password)) return { ok: false, message: 'Include at least one number' };
  return { ok: true };
}
