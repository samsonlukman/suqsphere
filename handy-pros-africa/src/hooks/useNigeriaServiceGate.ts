import { useAuth } from '@/hooks/useAuth';
import { isNigeriaLocation, NIGERIA_ONLY_MESSAGE } from '@/lib/location';
import { toast } from 'sonner';

export function useNigeriaServiceGate() {
  const { profile } = useAuth();
  const allowed = isNigeriaLocation(profile?.country);

  const blockIfNeeded = () => {
    if (allowed) return false;
    toast.error(NIGERIA_ONLY_MESSAGE);
    return true;
  };

  return { allowed, blockIfNeeded, message: NIGERIA_ONLY_MESSAGE };
}
