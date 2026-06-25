import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { Header } from '@/components/Header';
import { Footer } from '@/components/Footer';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { OpenJobCard } from '@/components/OpenJobCard';
import { useOpenJobs } from '@/hooks/useJobs';
import { useSkills } from '@/hooks/useExperts';
import { Briefcase, Loader2, Search, X } from 'lucide-react';
import { cn } from '@/lib/utils';

const OpenJobs = () => {
  const [skillId, setSkillId] = useState('');
  const [search, setSearch] = useState('');
  const { data: skills = [] } = useSkills();
  const { data: jobs = [], isLoading, error, refetch, isFetching } = useOpenJobs(skillId || undefined);

  const filteredJobs = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return jobs;
    return jobs.filter((job) => {
      const haystack = [
        job.title,
        job.description,
        job.requiredSkillName,
        job.clientName,
        job.location.state,
        job.location.city,
        job.location.area,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [jobs, search]);

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-6 pb-24 md:pb-8 max-w-2xl">
        <div className="mb-6">
          <h1 className="text-2xl font-extrabold text-foreground mb-2">Available Jobs</h1>
          <p className="text-sm text-muted-foreground">
            Browse jobs posted by clients. Send a milestone proposal — no price shown until you quote.
          </p>
        </div>

        <div className="relative mb-4">
          <Search className="absolute left-3 top-1/2 -h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-9 pr-9"
            placeholder="Search by title, skill, or location..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {search ? (
            <button
              type="button"
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground"
              onClick={() => setSearch('')}
            >
              <X className="h-4 w-4" />
            </button>
          ) : null}
        </div>

        {skills.length > 0 && (
          <div className="mb-4">
            <p className="text-xs font-bold text-muted-foreground mb-2">Skill</p>
            <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-hide">
              <button
                type="button"
                onClick={() => setSkillId('')}
                className={cn(
                  'shrink-0 rounded-full px-3 py-1.5 text-xs font-semibold border transition-colors',
                  !skillId ? 'bg-primary text-primary-foreground border-primary' : 'bg-background',
                )}
              >
                All
              </button>
              {skills.map((s) => (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setSkillId(String(s.id))}
                  className={cn(
                    'shrink-0 rounded-full px-3 py-1.5 text-xs font-semibold border transition-colors',
                    skillId === String(s.id) ? 'bg-primary text-primary-foreground border-primary' : 'bg-background',
                  )}
                >
                  {s.name}
                </button>
              ))}
            </div>
          </div>
        )}

        <p className="text-xs font-bold text-muted-foreground mb-3">
          {filteredJobs.length} {filteredJobs.length === 1 ? 'job' : 'jobs'}
        </p>

        {isLoading ? (
          <div className="flex justify-center py-16">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </div>
        ) : error ? (
          <div className="text-center py-12 space-y-3">
            <p className="font-semibold">Could not load jobs</p>
            <p className="text-sm text-muted-foreground">Please log in to browse open jobs.</p>
            <div className="flex gap-2 justify-center">
              <Button variant="outline" onClick={() => refetch()} disabled={isFetching}>Retry</Button>
              <Button asChild><Link to="/login">Log in</Link></Button>
            </div>
          </div>
        ) : filteredJobs.length > 0 ? (
          <div className="space-y-3">
            {filteredJobs.map((job) => (
              <OpenJobCard key={job.id} job={job} />
            ))}
          </div>
        ) : (
          <div className="text-center py-16 rounded-xl border bg-muted/30">
            <Briefcase className="h-10 w-10 mx-auto text-muted-foreground mb-3" />
            <h3 className="font-bold mb-1">No open jobs right now</h3>
            <p className="text-sm text-muted-foreground mb-4">
              {search || skillId
                ? 'Try clearing filters or check back soon.'
                : 'Clients can post jobs from Post Job. Check back soon.'}
            </p>
            <Button asChild variant="outline">
              <Link to="/jobs/post">Post a job</Link>
            </Button>
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
};

export default OpenJobs;
