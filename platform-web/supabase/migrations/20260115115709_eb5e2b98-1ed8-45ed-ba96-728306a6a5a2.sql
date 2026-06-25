-- =============================================
-- SuqSphere Hire Database Schema
-- =============================================

-- 1. Create ENUM types
CREATE TYPE user_type AS ENUM ('client', 'expert');
CREATE TYPE job_status AS ENUM ('requested', 'confirmed', 'in_progress', 'completed', 'cancelled');
CREATE TYPE availability_status AS ENUM ('available', 'busy', 'unavailable');

-- 2. Create categories table (reference data)
CREATE TABLE public.categories (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  icon TEXT NOT NULL,
  description TEXT NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Insert default categories
INSERT INTO public.categories (id, name, icon, description) VALUES
  ('plumber', 'Plumber', 'Wrench', 'Pipe repairs, installations, and water systems'),
  ('electrician', 'Electrician', 'Zap', 'Electrical wiring, repairs, and installations'),
  ('carpenter', 'Carpenter', 'Hammer', 'Woodwork, furniture, and fixtures'),
  ('mechanic', 'Mechanic', 'Car', 'Vehicle repairs and maintenance'),
  ('ac-technician', 'AC Technician', 'Wind', 'Air conditioning installation and repairs'),
  ('generator-repair', 'Generator Repair', 'Power', 'Generator servicing and repairs'),
  ('painter', 'Painter', 'Paintbrush', 'Interior and exterior painting'),
  ('welder', 'Welder', 'Flame', 'Metal fabrication and welding'),
  ('tailor', 'Tailor', 'Scissors', 'Custom clothing and alterations'),
  ('vulcanizer', 'Vulcanizer', 'Circle', 'Tire repairs and replacement'),
  ('phone-repair', 'Phone Repair', 'Smartphone', 'Mobile device repairs'),
  ('computer-repair', 'Computer Repair', 'Laptop', 'PC and laptop repairs'),
  ('mason', 'Mason', 'Box', 'Bricklaying and construction'),
  ('tiler', 'Tiler', 'Grid3X3', 'Floor and wall tiling'),
  ('pop-ceiling', 'POP & Ceiling', 'Square', 'Plaster of Paris and ceiling work'),
  ('aluminium-fitter', 'Aluminium Fitter', 'Frame', 'Aluminium doors and windows');

-- 3. Create profiles table (base user profile for both clients and experts)
CREATE TABLE public.profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  user_type user_type NOT NULL DEFAULT 'client',
  full_name TEXT NOT NULL,
  phone TEXT,
  email TEXT,
  avatar_url TEXT,
  state TEXT,
  city TEXT,
  area TEXT,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- 4. Create expert_profiles table (additional info for experts only)
CREATE TABLE public.expert_profiles (
  id UUID PRIMARY KEY REFERENCES public.profiles(id) ON DELETE CASCADE,
  category_id TEXT REFERENCES public.categories(id),
  bio TEXT,
  years_experience INTEGER DEFAULT 0,
  availability availability_status DEFAULT 'available',
  is_verified BOOLEAN DEFAULT false,
  is_top_rated BOOLEAN DEFAULT false,
  avg_rating NUMERIC(3,2) DEFAULT 0,
  review_count INTEGER DEFAULT 0,
  completed_jobs INTEGER DEFAULT 0,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- 5. Create portfolio_items table
CREATE TABLE public.portfolio_items (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  expert_id UUID NOT NULL REFERENCES public.expert_profiles(id) ON DELETE CASCADE,
  image_url TEXT NOT NULL,
  description TEXT,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- 6. Create jobs table
CREATE TABLE public.jobs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  client_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  expert_id UUID NOT NULL REFERENCES public.expert_profiles(id) ON DELETE CASCADE,
  category_id TEXT REFERENCES public.categories(id),
  title TEXT NOT NULL,
  description TEXT,
  status job_status NOT NULL DEFAULT 'requested',
  scheduled_date DATE,
  scheduled_time TIME,
  location_state TEXT,
  location_city TEXT,
  location_area TEXT,
  location_address TEXT,
  price NUMERIC(12,2),
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- 7. Create messages table
CREATE TABLE public.messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id UUID REFERENCES public.jobs(id) ON DELETE CASCADE,
  sender_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  receiver_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  is_read BOOLEAN DEFAULT false,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- 8. Create reviews table
CREATE TABLE public.reviews (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id UUID UNIQUE REFERENCES public.jobs(id) ON DELETE CASCADE,
  expert_id UUID NOT NULL REFERENCES public.expert_profiles(id) ON DELETE CASCADE,
  client_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
  quality_rating INTEGER CHECK (quality_rating >= 1 AND quality_rating <= 5),
  punctuality_rating INTEGER CHECK (punctuality_rating >= 1 AND punctuality_rating <= 5),
  pricing_rating INTEGER CHECK (pricing_rating >= 1 AND pricing_rating <= 5),
  communication_rating INTEGER CHECK (communication_rating >= 1 AND communication_rating <= 5),
  comment TEXT,
  expert_response TEXT,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- =============================================
-- Helper Functions
-- =============================================

-- Check if current user is a participant in a job
CREATE OR REPLACE FUNCTION public.is_job_participant(job_uuid UUID)
RETURNS BOOLEAN
LANGUAGE sql
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.jobs
    WHERE id = job_uuid
    AND auth.uid() IN (client_id, expert_id)
  );
$$;

-- Update timestamp trigger function
CREATE OR REPLACE FUNCTION public.update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SET search_path = public;

-- Auto-create profile on user signup
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.profiles (id, full_name, email, user_type)
  VALUES (
    NEW.id,
    COALESCE(NEW.raw_user_meta_data ->> 'full_name', 'User'),
    NEW.email,
    COALESCE((NEW.raw_user_meta_data ->> 'user_type')::user_type, 'client')
  );
  
  -- If user is an expert, also create expert_profile
  IF COALESCE(NEW.raw_user_meta_data ->> 'user_type', 'client') = 'expert' THEN
    INSERT INTO public.expert_profiles (id, category_id)
    VALUES (
      NEW.id,
      NEW.raw_user_meta_data ->> 'category_id'
    );
  END IF;
  
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

-- Update expert rating when a review is added
CREATE OR REPLACE FUNCTION public.update_expert_rating()
RETURNS TRIGGER AS $$
BEGIN
  UPDATE public.expert_profiles
  SET 
    avg_rating = (
      SELECT ROUND(AVG(rating)::numeric, 2) 
      FROM public.reviews 
      WHERE expert_id = NEW.expert_id
    ),
    review_count = (
      SELECT COUNT(*) 
      FROM public.reviews 
      WHERE expert_id = NEW.expert_id
    )
  WHERE id = NEW.expert_id;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

-- Update expert completed jobs count
CREATE OR REPLACE FUNCTION public.update_completed_jobs()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.status = 'completed' AND OLD.status != 'completed' THEN
    UPDATE public.expert_profiles
    SET completed_jobs = completed_jobs + 1
    WHERE id = NEW.expert_id;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

-- =============================================
-- Triggers
-- =============================================

-- Trigger to create profile on signup
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

-- Update timestamps triggers
CREATE TRIGGER update_profiles_updated_at
  BEFORE UPDATE ON public.profiles
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_expert_profiles_updated_at
  BEFORE UPDATE ON public.expert_profiles
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

CREATE TRIGGER update_jobs_updated_at
  BEFORE UPDATE ON public.jobs
  FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();

-- Update expert rating when review is inserted
CREATE TRIGGER on_review_created
  AFTER INSERT ON public.reviews
  FOR EACH ROW EXECUTE FUNCTION public.update_expert_rating();

-- Update completed jobs count
CREATE TRIGGER on_job_completed
  AFTER UPDATE ON public.jobs
  FOR EACH ROW EXECUTE FUNCTION public.update_completed_jobs();

-- =============================================
-- Row Level Security (RLS)
-- =============================================

-- Enable RLS on all tables
ALTER TABLE public.categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.expert_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.portfolio_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;

-- Categories policies (public read)
CREATE POLICY "Categories are publicly readable" ON public.categories
  FOR SELECT USING (true);

-- Profiles policies
CREATE POLICY "Users can view own profile or expert profiles" ON public.profiles
  FOR SELECT USING (
    id = auth.uid() 
    OR user_type = 'expert'
  );

CREATE POLICY "Users can insert own profile" ON public.profiles
  FOR INSERT WITH CHECK (id = auth.uid());

CREATE POLICY "Users can update own profile" ON public.profiles
  FOR UPDATE USING (id = auth.uid());

-- Expert profiles policies (public read, owner write)
CREATE POLICY "Expert profiles are publicly readable" ON public.expert_profiles
  FOR SELECT USING (true);

CREATE POLICY "Experts can insert own expert profile" ON public.expert_profiles
  FOR INSERT WITH CHECK (
    id = auth.uid() 
    AND EXISTS (
      SELECT 1 FROM public.profiles 
      WHERE id = auth.uid() AND user_type = 'expert'
    )
  );

CREATE POLICY "Experts can update own expert profile" ON public.expert_profiles
  FOR UPDATE USING (id = auth.uid());

-- Portfolio items policies
CREATE POLICY "Portfolio items are publicly readable" ON public.portfolio_items
  FOR SELECT USING (true);

CREATE POLICY "Experts can manage own portfolio" ON public.portfolio_items
  FOR INSERT WITH CHECK (expert_id = auth.uid());

CREATE POLICY "Experts can update own portfolio" ON public.portfolio_items
  FOR UPDATE USING (expert_id = auth.uid());

CREATE POLICY "Experts can delete own portfolio" ON public.portfolio_items
  FOR DELETE USING (expert_id = auth.uid());

-- Jobs policies
CREATE POLICY "Job participants can view jobs" ON public.jobs
  FOR SELECT USING (auth.uid() IN (client_id, expert_id));

CREATE POLICY "Clients can create jobs" ON public.jobs
  FOR INSERT WITH CHECK (auth.uid() = client_id);

CREATE POLICY "Participants can update jobs" ON public.jobs
  FOR UPDATE USING (auth.uid() IN (client_id, expert_id));

-- Messages policies
CREATE POLICY "Job participants can view messages" ON public.messages
  FOR SELECT USING (public.is_job_participant(job_id));

CREATE POLICY "Job participants can send messages" ON public.messages
  FOR INSERT WITH CHECK (
    public.is_job_participant(job_id) 
    AND auth.uid() = sender_id
  );

CREATE POLICY "Users can mark own received messages as read" ON public.messages
  FOR UPDATE USING (receiver_id = auth.uid());

-- Reviews policies
CREATE POLICY "Reviews are publicly readable" ON public.reviews
  FOR SELECT USING (true);

CREATE POLICY "Clients can create reviews for completed jobs" ON public.reviews
  FOR INSERT WITH CHECK (
    auth.uid() = client_id 
    AND EXISTS (
      SELECT 1 FROM public.jobs 
      WHERE id = job_id AND status = 'completed'
    )
  );

-- =============================================
-- Enable Realtime for messages
-- =============================================
ALTER PUBLICATION supabase_realtime ADD TABLE public.messages;
ALTER PUBLICATION supabase_realtime ADD TABLE public.jobs;