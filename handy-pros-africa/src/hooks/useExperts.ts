import { useQuery } from '@tanstack/react-query';
import { suqsphereApi } from '@/integrations/suqsphere/client';
import { expertFromApi, reviewFromApi } from '@/integrations/suqsphere/adapters';
import { Expert } from '@/lib/types';

export interface ExpertFilters {
  searchQuery?: string;
  categoryId?: string;
  state?: string;
  area?: string;
  verifiedOnly?: boolean;
  availableOnly?: boolean;
  minPrice?: number;
  maxPrice?: number;
  lat?: number;
  lng?: number;
  radiusKm?: number;
  sortBy?: 'rating' | 'reviews' | 'experience' | 'jobs' | 'price_low' | 'price_high' | 'distance';
  limit?: number;
  topRatedOnly?: boolean;
}

function buildParams(filters: ExpertFilters): Record<string, string> {
  const p: Record<string, string> = {};
  if (filters.categoryId && filters.categoryId !== 'all') p.skill = filters.categoryId;
  if (filters.state && filters.state !== 'all') p.state = filters.state;
  if (filters.searchQuery) p.search = filters.searchQuery;
  if (filters.verifiedOnly) p.verified = 'true';
  if (filters.availableOnly) p.available = 'true';
  if (filters.minPrice) p.min_rate = String(filters.minPrice);
  if (filters.maxPrice) p.max_rate = String(filters.maxPrice);
  if (filters.lat != null) p.lat = String(filters.lat);
  if (filters.lng != null) p.lng = String(filters.lng);
  if (filters.radiusKm) p.radius_km = String(filters.radiusKm);
  if (filters.topRatedOnly) p.verified = 'true';
  const sortMap: Record<string, string> = {
    rating: 'rating',
    reviews: 'reviews',
    experience: 'experience',
    jobs: 'jobs',
    price_low: 'price_low',
    price_high: 'price_high',
    distance: 'distance',
  };
  p.sort = sortMap[filters.sortBy || 'rating'] || 'rating';
  return p;
}

export function useExperts(filters: ExpertFilters = {}) {
  return useQuery({
    queryKey: ['experts', filters],
    queryFn: async () => {
      const rows = await suqsphereApi.listExperts(buildParams(filters));
      let experts: Expert[] = rows.map(expertFromApi);
      if (filters.area && filters.area !== 'all') {
        experts = experts.filter((e) => e.location.area === filters.area || e.location.city === filters.area);
      }
      if (filters.topRatedOnly) {
        experts = experts.filter((e) => e.isTopRated || e.rating >= 4.5);
      }
      if (filters.limit) experts = experts.slice(0, filters.limit);
      return experts;
    },
  });
}

export function useExpert(id: string | undefined) {
  return useQuery({
    queryKey: ['expert', id],
    queryFn: async () => {
      if (!id) return null;
      const row = await suqsphereApi.getExpert(id);
      return expertFromApi(row);
    },
    enabled: !!id,
  });
}

export function useExpertReviews(expertId: string | undefined) {
  return useQuery({
    queryKey: ['expert-reviews', expertId],
    queryFn: async () => {
      if (!expertId) return [];
      const rows = await suqsphereApi.getReviews(expertId);
      return rows.map((r) => reviewFromApi(r, expertId));
    },
    enabled: !!expertId,
  });
}

export function useExpertPortfolio(expertId: string | undefined) {
  return useQuery({
    queryKey: ['expert-portfolio', expertId],
    queryFn: async () => {
      if (!expertId) return [];
      const row = await suqsphereApi.getExpert(expertId);
      return (row.work_photos || []).map((p) => ({
        id: String(p.id),
        imageUrl: p.image_url,
        description: '',
        createdAt: new Date().toISOString(),
      }));
    },
    enabled: !!expertId,
  });
}

export function useSkills() {
  return useQuery({
    queryKey: ['skills'],
    queryFn: () => suqsphereApi.listSkills(),
  });
}
