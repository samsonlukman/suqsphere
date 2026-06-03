-- Step 1: Create a security definer function to check if user is admin
-- This avoids infinite recursion when checking admin status within profiles policies
CREATE OR REPLACE FUNCTION public.is_admin(_user_id uuid)
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1
    FROM public.profiles
    WHERE id = _user_id
      AND user_type = 'admin'::user_type
  )
$$;

-- Step 2: Drop the problematic policies that cause infinite recursion
DROP POLICY IF EXISTS "Admins can view all profiles" ON public.profiles;
DROP POLICY IF EXISTS "Admins can update all profiles" ON public.profiles;
DROP POLICY IF EXISTS "Users can view allowed profiles" ON public.profiles;

-- Step 3: Recreate profiles SELECT policy without self-referencing admin check
-- Experts are publicly viewable, own profile is viewable, job participants can see each other
CREATE POLICY "Users can view allowed profiles" 
ON public.profiles 
FOR SELECT 
USING (
  id = auth.uid() 
  OR user_type = 'expert'::user_type
  OR public.is_admin(auth.uid())
  OR EXISTS (
    SELECT 1 FROM jobs 
    WHERE (jobs.client_id = auth.uid() AND jobs.expert_id = profiles.id)
       OR (jobs.expert_id = auth.uid() AND jobs.client_id = profiles.id)
  )
);

-- Step 4: Recreate admin update policy using the security definer function
CREATE POLICY "Admins can update all profiles" 
ON public.profiles 
FOR UPDATE 
USING (public.is_admin(auth.uid()));

-- Step 5: Fix admin policies on other tables to use the function too
-- Jobs table
DROP POLICY IF EXISTS "Admins can view all jobs" ON public.jobs;
DROP POLICY IF EXISTS "Admins can update all jobs" ON public.jobs;

CREATE POLICY "Admins can view all jobs" 
ON public.jobs 
FOR SELECT 
USING (public.is_admin(auth.uid()));

CREATE POLICY "Admins can update all jobs" 
ON public.jobs 
FOR UPDATE 
USING (public.is_admin(auth.uid()));

-- Messages table
DROP POLICY IF EXISTS "Admins can view all messages" ON public.messages;

CREATE POLICY "Admins can view all messages" 
ON public.messages 
FOR SELECT 
USING (public.is_admin(auth.uid()));

-- Transactions table
DROP POLICY IF EXISTS "Admins can view all transactions" ON public.transactions;
DROP POLICY IF EXISTS "Admins can update transactions" ON public.transactions;

CREATE POLICY "Admins can view all transactions" 
ON public.transactions 
FOR SELECT 
USING (public.is_admin(auth.uid()));

CREATE POLICY "Admins can update transactions" 
ON public.transactions 
FOR UPDATE 
USING (public.is_admin(auth.uid()));