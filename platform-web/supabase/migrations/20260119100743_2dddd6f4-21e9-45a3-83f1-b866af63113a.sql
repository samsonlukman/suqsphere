-- Fix profiles RLS: Allow job participants to view each other's profiles
DROP POLICY IF EXISTS "Users can view own profile or expert profiles" ON profiles;

CREATE POLICY "Users can view allowed profiles" 
ON profiles FOR SELECT
USING (
  id = auth.uid() 
  OR user_type = 'expert'::user_type
  OR user_type = 'admin'::user_type
  OR EXISTS (
    SELECT 1 FROM jobs 
    WHERE (jobs.client_id = auth.uid() AND jobs.expert_id = profiles.id)
       OR (jobs.expert_id = auth.uid() AND jobs.client_id = profiles.id)
  )
);

-- Admin RLS policies for transactions
CREATE POLICY "Admins can view all transactions"
ON transactions FOR SELECT
USING (
  EXISTS (
    SELECT 1 FROM profiles 
    WHERE profiles.id = auth.uid() 
    AND profiles.user_type = 'admin'::user_type
  )
);

CREATE POLICY "Admins can update all transactions"
ON transactions FOR UPDATE
USING (
  EXISTS (
    SELECT 1 FROM profiles 
    WHERE profiles.id = auth.uid() 
    AND profiles.user_type = 'admin'::user_type
  )
);

-- Admin RLS policies for jobs
CREATE POLICY "Admins can view all jobs"
ON jobs FOR SELECT
USING (
  EXISTS (
    SELECT 1 FROM profiles 
    WHERE profiles.id = auth.uid() 
    AND profiles.user_type = 'admin'::user_type
  )
);

CREATE POLICY "Admins can update all jobs"
ON jobs FOR UPDATE
USING (
  EXISTS (
    SELECT 1 FROM profiles 
    WHERE profiles.id = auth.uid() 
    AND profiles.user_type = 'admin'::user_type
  )
);

-- Admin RLS policies for profiles
CREATE POLICY "Admins can view all profiles"
ON profiles FOR SELECT
USING (
  EXISTS (
    SELECT 1 FROM profiles AS admin_check 
    WHERE admin_check.id = auth.uid() 
    AND admin_check.user_type = 'admin'::user_type
  )
);

CREATE POLICY "Admins can update all profiles"
ON profiles FOR UPDATE
USING (
  EXISTS (
    SELECT 1 FROM profiles AS admin_check 
    WHERE admin_check.id = auth.uid() 
    AND admin_check.user_type = 'admin'::user_type
  )
);

-- Admin RLS policies for messages
CREATE POLICY "Admins can view all messages"
ON messages FOR SELECT
USING (
  EXISTS (
    SELECT 1 FROM profiles 
    WHERE profiles.id = auth.uid() 
    AND profiles.user_type = 'admin'::user_type
  )
);