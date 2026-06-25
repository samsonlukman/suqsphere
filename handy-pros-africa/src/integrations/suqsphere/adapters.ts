import type { Expert, Job, PortfolioItem, Review } from '@/lib/types';
import type { ExpertApiRow, JobRow, ReviewApiRow, SkillRow } from './client';

export function skillToCategory(skill: SkillRow) {
  return {
    id: String(skill.id),
    name: skill.name,
    description: skill.description || '',
    icon: skill.icon || 'wrench',
  };
}

export function expertFromApi(row: ExpertApiRow): Expert {
  const primary = row.primary_skill || row.skills?.[0];
  const portfolio: PortfolioItem[] = (row.work_photos || []).map((p) => ({
    id: String(p.id),
    imageUrl: p.image_url,
    description: '',
    createdAt: new Date().toISOString(),
  }));
  return {
    id: String(row.user_id),
    name: row.name,
    phone: row.phone || '',
    email: row.email,
    bio: row.bio || '',
    avatar: row.avatar,
    categoryId: primary ? String(primary.id) : '',
    categoryName: primary?.name || 'Expert',
    yearsExperience: 0,
    hourlyRate: row.hourly_rate,
    location: {
      state: row.state || '',
      city: row.city || '',
      area: '',
    },
    latitude: row.latitude ?? null,
    longitude: row.longitude ?? null,
    distanceKm: row.distance_km ?? null,
    rating: Number(row.rating) || 0,
    reviewCount: row.review_count || 0,
    completedJobs: row.completed_jobs || 0,
    isVerified: !!row.is_verified,
    isTopRated: (row.rating || 0) >= 4.5,
    availability: (row.availability as Expert['availability']) || 'available',
    portfolio,
    createdAt: new Date().toISOString(),
  };
}

export function jobFromApi(row: JobRow): Job {
  return {
    id: row.id,
    clientId: row.client_id,
    clientName: row.client_name || '',
    expertId: row.expert_id,
    expertName: row.expert_name || '',
    categoryId: row.category_id,
    title: row.title,
    description: row.description,
    status: row.status as Job['status'],
    isOpenJob: row.is_open_job,
    scheduledDate: row.scheduled_date,
    scheduledTime: row.scheduled_time,
    clientAvatarUrl: row.client_avatar_url || undefined,
    requiredSkillName: row.required_skill_name || undefined,
    location: {
      state: row.location_state || '',
      city: row.location_city || '',
      area: row.location_area || '',
      address: row.location_address || '',
    },
    price: row.agreed_price ?? row.price,
    estimatedBudget: row.estimated_budget ?? row.price,
    agreedPrice: row.agreed_price ?? null,
    isFunded: row.is_funded,
    acceptedQuote: row.accepted_quote ?? null,
    pendingQuote: row.pending_quote ?? null,
    viewerQuote: row.viewer_quote ?? null,
    pendingQuotes: row.pending_quotes ?? [],
    milestones: row.milestones ?? [],
    nextMilestone: row.next_milestone ?? null,
    paymentSummary: row.payment_summary ?? null,
    viewerIsClient: row.viewer_is_client,
    viewerIsExpert: row.viewer_is_expert,
    viewerCanQuote: row.viewer_can_quote,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

export function reviewFromApi(row: ReviewApiRow, expertId: string): Review {
  const reviewer = row.reviewer as { username?: string; first_name?: string } | undefined;
  return {
    id: String(row.id),
    expertId,
    clientId: '',
    clientName: reviewer?.username || reviewer?.first_name || 'Client',
    rating: row.rating,
    qualityRating: row.rating,
    punctualityRating: row.rating,
    pricingRating: row.rating,
    communicationRating: row.rating,
    comment: row.comment || '',
    createdAt: row.created_at,
    jobId: '',
  };
}
