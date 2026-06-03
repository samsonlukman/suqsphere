-- Add hourly_rate column to expert_profiles table
ALTER TABLE public.expert_profiles 
ADD COLUMN IF NOT EXISTS hourly_rate numeric DEFAULT NULL;