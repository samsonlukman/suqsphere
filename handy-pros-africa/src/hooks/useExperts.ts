import { useQuery } from "@tanstack/react-query";
import { supabase } from "@/integrations/supabase/client";
import { Expert } from "@/lib/types";
import { mockExperts, mockReviews } from "@/lib/mockData";

// Set to true to show mock data alongside real data for demo purposes
const INCLUDE_DEMO_DATA = true;

export interface ExpertFilters {
  searchQuery?: string;
  categoryId?: string;
  state?: string;
  area?: string;
  verifiedOnly?: boolean;
  availableOnly?: boolean;
  minPrice?: number;
  maxPrice?: number;
  sortBy?: "rating" | "reviews" | "experience" | "jobs" | "price_low" | "price_high";
  limit?: number;
  topRatedOnly?: boolean;
}

interface DatabaseExpert {
  id: string;
  bio: string | null;
  category_id: string | null;
  years_experience: number | null;
  availability: "available" | "busy" | "unavailable" | null;
  is_verified: boolean | null;
  is_top_rated: boolean | null;
  avg_rating: number | null;
  review_count: number | null;
  completed_jobs: number | null;
  hourly_rate: number | null;
  profiles: {
    id: string;
    full_name: string;
    phone: string | null;
    email: string | null;
    avatar_url: string | null;
    state: string | null;
    city: string | null;
    area: string | null;
  };
  categories: {
    id: string;
    name: string;
    description: string;
    icon: string;
  } | null;
}

function transformDatabaseExpert(data: DatabaseExpert): Expert {
  return {
    id: data.id,
    name: data.profiles.full_name,
    phone: data.profiles.phone || "",
    email: data.profiles.email || undefined,
    bio: data.bio || "",
    avatar: data.profiles.avatar_url || undefined,
    categoryId: data.category_id || "",
    categoryName: data.categories?.name || "Expert",
    yearsExperience: data.years_experience || 0,
    hourlyRate: data.hourly_rate || undefined,
    location: {
      state: data.profiles.state || "",
      city: data.profiles.city || "",
      area: data.profiles.area || "",
    },
    rating: Number(data.avg_rating) || 0,
    reviewCount: data.review_count || 0,
    completedJobs: data.completed_jobs || 0,
    isVerified: data.is_verified || false,
    isTopRated: data.is_top_rated || false,
    availability: data.availability || "unavailable",
    portfolio: [],
    createdAt: new Date().toISOString(),
  };
}

export function useExperts(filters: ExpertFilters = {}) {
  return useQuery({
    queryKey: ["experts", filters],
    queryFn: async () => {
      let query = supabase
        .from("expert_profiles")
        .select(`
          *,
          profiles!inner(*),
          categories(*)
        `);

      // Filter by category
      if (filters.categoryId && filters.categoryId !== "all") {
        query = query.eq("category_id", filters.categoryId);
      }

      // Filter by state
      if (filters.state && filters.state !== "all") {
        query = query.eq("profiles.state", filters.state);
      }

      // Filter by area
      if (filters.area && filters.area !== "all") {
        query = query.eq("profiles.area", filters.area);
      }

      // Filter verified only
      if (filters.verifiedOnly) {
        query = query.eq("is_verified", true);
      }

      // Filter available only
      if (filters.availableOnly) {
        query = query.eq("availability", "available");
      }

      // Filter top rated only
      if (filters.topRatedOnly) {
        query = query.or("is_top_rated.eq.true,avg_rating.gte.4.5");
      }

      // Filter by price range
      if (filters.minPrice) {
        query = query.gte("hourly_rate", filters.minPrice);
      }
      if (filters.maxPrice) {
        query = query.lte("hourly_rate", filters.maxPrice);
      }

      // Apply sorting
      switch (filters.sortBy) {
        case "rating":
          query = query.order("avg_rating", { ascending: false });
          break;
        case "reviews":
          query = query.order("review_count", { ascending: false });
          break;
        case "experience":
          query = query.order("years_experience", { ascending: false });
          break;
        case "jobs":
          query = query.order("completed_jobs", { ascending: false });
          break;
        case "price_low":
          query = query.order("hourly_rate", { ascending: true, nullsFirst: false });
          break;
        case "price_high":
          query = query.order("hourly_rate", { ascending: false });
          break;
        default:
          query = query.order("avg_rating", { ascending: false });
      }

      // Apply limit
      if (filters.limit) {
        query = query.limit(filters.limit);
      }

      const { data, error } = await query;

      if (error) {
        console.error("Error fetching experts:", error);
        throw error;
      }

      let experts = (data as unknown as DatabaseExpert[]).map(transformDatabaseExpert);

      // Merge with mock data for demo purposes if enabled
      if (INCLUDE_DEMO_DATA) {
        // Filter mock experts that don't conflict with real ones
        const realIds = new Set(experts.map(e => e.id));
        const demoExperts = mockExperts.filter(e => !realIds.has(e.id));
        
        // Apply same filters to demo data
        let filteredDemo = [...demoExperts];
        
        if (filters.categoryId && filters.categoryId !== "all") {
          filteredDemo = filteredDemo.filter(e => e.categoryId === filters.categoryId);
        }
        if (filters.state && filters.state !== "all") {
          filteredDemo = filteredDemo.filter(e => e.location.state === filters.state);
        }
        if (filters.area && filters.area !== "all") {
          filteredDemo = filteredDemo.filter(e => e.location.area === filters.area);
        }
        if (filters.verifiedOnly) {
          filteredDemo = filteredDemo.filter(e => e.isVerified);
        }
        if (filters.availableOnly) {
          filteredDemo = filteredDemo.filter(e => e.availability === "available");
        }
        if (filters.topRatedOnly) {
          filteredDemo = filteredDemo.filter(e => e.isTopRated || e.rating >= 4.5);
        }
        if (filters.minPrice) {
          filteredDemo = filteredDemo.filter(e => (e.hourlyRate || 0) >= filters.minPrice!);
        }
        if (filters.maxPrice) {
          filteredDemo = filteredDemo.filter(e => (e.hourlyRate || Infinity) <= filters.maxPrice!);
        }
        
        experts = [...experts, ...filteredDemo];
      }

      // Client-side search filter (for name, bio, category)
      if (filters.searchQuery) {
        const searchLower = filters.searchQuery.toLowerCase();
        experts = experts.filter(
          (e) =>
            e.name.toLowerCase().includes(searchLower) ||
            e.categoryName.toLowerCase().includes(searchLower) ||
            e.bio.toLowerCase().includes(searchLower)
        );
      }

      // Sort combined results
      switch (filters.sortBy) {
        case "rating":
          experts.sort((a, b) => b.rating - a.rating);
          break;
        case "reviews":
          experts.sort((a, b) => b.reviewCount - a.reviewCount);
          break;
        case "experience":
          experts.sort((a, b) => b.yearsExperience - a.yearsExperience);
          break;
        case "jobs":
          experts.sort((a, b) => b.completedJobs - a.completedJobs);
          break;
        case "price_low":
          experts.sort((a, b) => (a.hourlyRate || Infinity) - (b.hourlyRate || Infinity));
          break;
        case "price_high":
          experts.sort((a, b) => (b.hourlyRate || 0) - (a.hourlyRate || 0));
          break;
      }

      // Apply limit after merging
      if (filters.limit) {
        experts = experts.slice(0, filters.limit);
      }

      return experts;
    },
  });
}

export function useExpert(id: string | undefined) {
  return useQuery({
    queryKey: ["expert", id],
    queryFn: async () => {
      if (!id) return null;

      // Check if it's a mock expert first
      if (INCLUDE_DEMO_DATA) {
        const mockExpert = mockExperts.find(e => e.id === id);
        if (mockExpert) return mockExpert;
      }

      const { data, error } = await supabase
        .from("expert_profiles")
        .select(`
          *,
          profiles!inner(*),
          categories(*)
        `)
        .eq("id", id)
        .single();

      if (error) {
        console.error("Error fetching expert:", error);
        throw error;
      }

      return transformDatabaseExpert(data as unknown as DatabaseExpert);
    },
    enabled: !!id,
  });
}

export function useExpertReviews(expertId: string | undefined) {
  return useQuery({
    queryKey: ["expert-reviews", expertId],
    queryFn: async () => {
      if (!expertId) return [];

      // Check if it's a mock expert first
      if (INCLUDE_DEMO_DATA) {
        const mockExpert = mockExperts.find(e => e.id === expertId);
        if (mockExpert) {
          // Return mock reviews for demo experts
          return mockReviews
            .filter(r => r.expertId === expertId)
            .map(r => ({
              ...r,
              clientAvatar: undefined,
            }));
        }
      }

      const { data, error } = await supabase
        .from("reviews")
        .select(`
          *,
          profiles:client_id(full_name, avatar_url)
        `)
        .eq("expert_id", expertId)
        .order("created_at", { ascending: false });

      if (error) {
        console.error("Error fetching reviews:", error);
        throw error;
      }

      return data.map((review) => ({
        id: review.id,
        expertId: review.expert_id,
        clientId: review.client_id,
        clientName: (review.profiles as any)?.full_name || "Anonymous",
        clientAvatar: (review.profiles as any)?.avatar_url,
        rating: review.rating,
        qualityRating: review.quality_rating || review.rating,
        punctualityRating: review.punctuality_rating || review.rating,
        pricingRating: review.pricing_rating || review.rating,
        communicationRating: review.communication_rating || review.rating,
        comment: review.comment || "",
        expertResponse: review.expert_response,
        createdAt: new Date(review.created_at).toLocaleDateString(),
        jobId: review.job_id || "",
      }));
    },
    enabled: !!expertId,
  });
}

export function useExpertPortfolio(expertId: string | undefined) {
  return useQuery({
    queryKey: ["expert-portfolio", expertId],
    queryFn: async () => {
      if (!expertId) return [];

      // Check if it's a mock expert first
      if (INCLUDE_DEMO_DATA) {
        const mockExpert = mockExperts.find(e => e.id === expertId);
        if (mockExpert) {
          return mockExpert.portfolio || [];
        }
      }

      const { data, error } = await supabase
        .from("portfolio_items")
        .select("*")
        .eq("expert_id", expertId)
        .order("created_at", { ascending: false });

      if (error) {
        console.error("Error fetching portfolio:", error);
        throw error;
      }

      return data.map((item) => ({
        id: item.id,
        imageUrl: item.image_url,
        description: item.description || "",
        createdAt: item.created_at,
      }));
    },
    enabled: !!expertId,
  });
}
