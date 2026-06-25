import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { useAuth } from '@/hooks/useAuth';
import { useJobs } from '@/hooks/useJobs';
import { useQuery } from '@tanstack/react-query';
import { suqsphereApi } from '@/integrations/suqsphere/client';
import { Briefcase, Loader2, Search } from 'lucide-react';
import { HIRE_STATUS_LABELS } from '@/lib/hireStatus';
import type { Job } from '@/lib/types';
import { cn } from '@/lib/utils';

const ACTIVE_STATUSES = ['requested', 'quoted', 'awaiting_payment', 'confirmed', 'in_progress', 'pending_payout'];
const COMPLETED_STATUSES = ['completed'];

function BookingCard({ job }: { job: Job }) {
  const label = HIRE_STATUS_LABELS[job.status] || job.status;
  return (
    <Card>
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <h3 className="font-semibold truncate">{job.title}</h3>
            <Badge variant="secondary" className="mt-1">{label}</Badge>
            {job.agreedPrice != null && job.agreedPrice > 0 ? (
              <p className="text-sm font-bold mt-2">₦{Number(job.agreedPrice).toLocaleString()}</p>
            ) : null}
          </div>
          <Button size="sm" variant="outline" asChild>
            <Link to={`/jobs/${job.id}`}>View</Link>
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

const Dashboard = () => {
  const { user } = useAuth();
  const [tab, setTab] = useState<'client' | 'expert'>('client');
  const { data: clientJobs = [], isLoading: clientLoading } = useJobs('client');
  const { data: expertJobs = [], isLoading: expertLoading } = useJobs('expert');
  const { data: artisanProfile } = useQuery({
    queryKey: ['artisanProfile'],
    queryFn: () => suqsphereApi.getArtisanProfile(),
    enabled: !!user,
    retry: false,
  });

  const loading = tab === 'client' ? clientLoading : expertLoading;
  const jobs = tab === 'client' ? clientJobs : expertJobs;
  const active = jobs.filter((j) => ACTIVE_STATUSES.includes(j.status));
  const completed = jobs.filter((j) => COMPLETED_STATUSES.includes(j.status));
  const hasArtisanProfile = (artisanProfile?.skills?.length || 0) > 0 || !!artisanProfile?.skills_description;

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-6 pb-24 md:pb-8 max-w-2xl">
        <h1 className="text-2xl font-extrabold mb-4">My Bookings</h1>

        <div className="flex gap-2 mb-6 p-1 bg-muted rounded-lg">
          <button
            type="button"
            onClick={() => setTab('client')}
            className={cn(
              'flex-1 py-2.5 rounded-md text-sm font-bold transition-colors',
              tab === 'client' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground',
            )}
          >
            As Client
          </button>
          <button
            type="button"
            onClick={() => setTab('expert')}
            className={cn(
              'flex-1 py-2.5 rounded-md text-sm font-bold transition-colors',
              tab === 'expert' ? 'bg-primary text-primary-foreground' : 'text-muted-foreground',
            )}
          >
            As Expert
          </button>
        </div>

        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </div>
        ) : (
          <div className="space-y-6">
            {tab === 'expert' && !hasArtisanProfile && (
              <Link to="/profile" className="block rounded-xl bg-primary/10 border border-primary/20 p-4">
                <p className="font-bold text-primary">Become an expert</p>
                <p className="text-sm text-muted-foreground mt-1">Set up your profile to receive bookings</p>
              </Link>
            )}

            <section>
              <h2 className="font-bold mb-3">Active ({active.length})</h2>
              {active.length === 0 ? (
                <p className="text-sm text-muted-foreground italic">No active bookings</p>
              ) : (
                <div className="space-y-2">
                  {active.map((job) => <BookingCard key={job.id} job={job} />)}
                </div>
              )}
            </section>

            <section>
              <h2 className="font-bold mb-3">Completed ({completed.length})</h2>
              {completed.length === 0 ? (
                <p className="text-sm text-muted-foreground italic">No completed bookings yet</p>
              ) : (
                <div className="space-y-2">
                  {completed.map((job) => <BookingCard key={job.id} job={job} />)}
                </div>
              )}
            </section>

            {tab === 'client' && (
              <div className="space-y-2 pt-2">
                <Button className="w-full" asChild>
                  <Link to="/experts">
                    <Search className="h-4 w-4 mr-2" />
                    Find an expert
                  </Link>
                </Button>
                <Button variant="outline" className="w-full" asChild>
                  <Link to="/jobs/post">
                    <Briefcase className="h-4 w-4 mr-2" />
                    Post an open job for experts
                  </Link>
                </Button>
              </div>
            )}

            {tab === 'expert' && (
              <Button variant="outline" className="w-full" asChild>
                <Link to="/jobs/open">Browse available jobs</Link>
              </Button>
            )}
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
};

export default Dashboard;
