-- Create payment status enum
CREATE TYPE payment_status AS ENUM ('pending', 'held', 'released', 'refunded', 'failed');

-- Create transactions table for escrow payments
CREATE TABLE public.transactions (
  id UUID NOT NULL DEFAULT gen_random_uuid() PRIMARY KEY,
  job_id UUID NOT NULL REFERENCES public.jobs(id) ON DELETE CASCADE,
  client_id UUID NOT NULL REFERENCES public.profiles(id),
  expert_id UUID NOT NULL REFERENCES public.profiles(id),
  amount NUMERIC NOT NULL,
  platform_fee NUMERIC DEFAULT 0,
  expert_amount NUMERIC NOT NULL,
  currency TEXT DEFAULT 'NGN',
  status payment_status DEFAULT 'pending',
  paystack_reference TEXT UNIQUE,
  paystack_authorization_code TEXT,
  release_reason TEXT,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
  updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Enable RLS
ALTER TABLE public.transactions ENABLE ROW LEVEL SECURITY;

-- Policies
CREATE POLICY "Participants can view their transactions"
ON public.transactions FOR SELECT
USING (auth.uid() = client_id OR auth.uid() = expert_id);

CREATE POLICY "Clients can create transactions"
ON public.transactions FOR INSERT
WITH CHECK (auth.uid() = client_id);

-- Create updated_at trigger
CREATE TRIGGER update_transactions_updated_at
BEFORE UPDATE ON public.transactions
FOR EACH ROW
EXECUTE FUNCTION public.update_updated_at_column();