// Type definitions for SuqSphere Hire

export interface Expert {
  id: string;
  name: string;
  phone: string;
  email?: string;
  bio: string;
  avatar?: string;
  categoryId: string;
  categoryName: string;
  yearsExperience: number;
  hourlyRate?: number;
  location: {
    state: string;
    city: string;
    area: string;
  };
  rating: number;
  reviewCount: number;
  completedJobs: number;
  isVerified: boolean;
  isTopRated: boolean;
  availability: 'available' | 'busy' | 'unavailable';
  portfolio: PortfolioItem[];
  createdAt: string;
}

export interface PortfolioItem {
  id: string;
  imageUrl: string;
  description: string;
  createdAt: string;
}

export interface Review {
  id: string;
  expertId: string;
  clientId: string;
  clientName: string;
  clientAvatar?: string;
  rating: number;
  qualityRating: number;
  punctualityRating: number;
  pricingRating: number;
  communicationRating: number;
  comment: string;
  images?: string[];
  expertResponse?: string;
  createdAt: string;
  jobId: string;
}

export interface Client {
  id: string;
  name: string;
  phone: string;
  email?: string;
  avatar?: string;
  location: {
    state: string;
    city: string;
    area: string;
  };
  createdAt: string;
}

export interface Job {
  id: string;
  clientId: string;
  clientName: string;
  expertId: string;
  expertName: string;
  categoryId: string;
  title: string;
  description: string;
  status: 'requested' | 'confirmed' | 'in_progress' | 'completed' | 'cancelled';
  scheduledDate?: string;
  scheduledTime?: string;
  location: {
    state: string;
    city: string;
    area: string;
    address: string;
  };
  price?: number;
  createdAt: string;
  updatedAt: string;
}

export interface Message {
  id: string;
  senderId: string;
  receiverId: string;
  jobId?: string;
  content: string;
  isRead: boolean;
  createdAt: string;
}
