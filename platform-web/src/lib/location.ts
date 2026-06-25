export const NIGERIA_ONLY_MESSAGE =
  'SuqSphere Market and Artisans currently serve Nigeria only. You can still use the rest of SuqSphere from anywhere.';

export function isNigeriaLocation(country?: string | null): boolean {
  if (!country) return false;
  const normalized = country.trim().toLowerCase();
  return normalized === 'nigeria' || normalized === 'ng';
}
