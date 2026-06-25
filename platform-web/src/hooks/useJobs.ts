import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { suqsphereApi } from '@/integrations/suqsphere/client';
import { jobFromApi } from '@/integrations/suqsphere/adapters';

export function useJobs(role?: 'client' | 'expert') {
  return useQuery({
    queryKey: ['jobs', role],
    queryFn: async () => {
      const rows = await suqsphereApi.listJobs(role);
      return rows.map(jobFromApi);
    },
  });
}

export function useJob(id: string | undefined) {
  return useQuery({
    queryKey: ['job', id],
    queryFn: async () => {
      if (!id) return null;
      const row = await suqsphereApi.getJob(id);
      return jobFromApi(row);
    },
    enabled: !!id,
    refetchInterval: 10000,
  });
}

export function useUpdateJobStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      suqsphereApi.updateJobStatus(id, status),
    onSuccess: (_, { id }) => {
      qc.invalidateQueries({ queryKey: ['job', id] });
      qc.invalidateQueries({ queryKey: ['jobs'] });
    },
  });
}

export function useTransactions() {
  return useQuery({
    queryKey: ['transactions'],
    queryFn: () => suqsphereApi.listTransactions(),
  });
}

export function useOpenJobs(skillId?: string) {
  return useQuery({
    queryKey: ['openJobs', skillId],
    queryFn: async () => {
      const rows = await suqsphereApi.listOpenJobs(skillId ? { skill_id: skillId } : {});
      return rows.map(jobFromApi);
    },
  });
}

export function useCompleteMilestone() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ jobId, milestoneId }: { jobId: string; milestoneId: string }) =>
      suqsphereApi.completeMilestone(jobId, milestoneId),
    onSuccess: (_, { jobId }) => {
      qc.invalidateQueries({ queryKey: ['job', jobId] });
      qc.invalidateQueries({ queryKey: ['jobs'] });
    },
  });
}
