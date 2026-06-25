import { useQuery } from '@tanstack/react-query';
import { suqsphereApi } from '@/integrations/suqsphere/client';
import { nigerianStateOptions } from '@/lib/constants';

export function useCountries() {
  return useQuery({
    queryKey: ['locations', 'countries'],
    queryFn: () => suqsphereApi.listCountries(),
    staleTime: 1000 * 60 * 60 * 24,
  });
}

export function useStates(countryCode = 'NG') {
  return useQuery({
    queryKey: ['locations', 'states', countryCode],
    queryFn: async () => {
      try {
        const rows = await suqsphereApi.listStates(countryCode);
        if (rows.length) return rows;
        return countryCode === 'NG' ? nigerianStateOptions : [];
      } catch {
        return countryCode === 'NG' ? nigerianStateOptions : [];
      }
    },
    enabled: !!countryCode,
    staleTime: 1000 * 60 * 60,
  });
}

export function useCities(stateCode: string | undefined, countryCode = 'NG') {
  return useQuery({
    queryKey: ['locations', 'cities', countryCode, stateCode],
    queryFn: () => suqsphereApi.listCities(stateCode!, countryCode),
    enabled: !!stateCode && !!countryCode,
    staleTime: 1000 * 60 * 60,
  });
}
