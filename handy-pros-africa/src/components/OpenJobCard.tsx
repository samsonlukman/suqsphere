import { useNavigate } from 'react-router-dom';
import { Calendar, MapPin } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { ShareMenu } from '@/components/ShareMenu';
import { useAuth } from '@/hooks/useAuth';
import { useNigeriaServiceGate } from '@/hooks/useNigeriaServiceGate';
import type { Job } from '@/lib/types';
import { buildArtisanUrl } from '@/lib/share';

function formatLocation(job: Job) {
  return [job.location.area, job.location.city, job.location.state].filter(Boolean).join(', ');
}

function formatPostedDate(iso: string) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const today = new Date();
  if (
    d.getFullYear() === today.getFullYear()
    && d.getMonth() === today.getMonth()
    && d.getDate() === today.getDate()
  ) {
    return 'Today';
  }
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

function buildShareUrl(jobId: string) {
  return buildArtisanUrl(`/jobs/${jobId}`);
}

interface OpenJobCardProps {
  job: Job;
}

export function OpenJobCard({ job }: OpenJobCardProps) {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { blockIfNeeded } = useNigeriaServiceGate();
  const skill = job.requiredSkillName || 'General';
  const location = formatLocation(job);
  const posted = formatPostedDate(job.createdAt);
  const initials = (job.clientName || '?').trim().charAt(0).toUpperCase();
  const shareUrl = buildShareUrl(job.id);
  const isOwnJob = job.viewerIsClient === true
    || (!!user && String(job.clientId) === String(user.id));

  const goToJob = () => navigate(`/jobs/${job.id}`);

  const shareText = `${job.title}${location ? ` in ${location}` : ''} — open job on SuqSphere.`;

  const handleApply = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (blockIfNeeded()) return;
    goToJob();
  };

  return (
    <article
      role="button"
      tabIndex={0}
      onClick={goToJob}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          goToJob();
        }
      }}
      className="rounded-xl bg-card p-4 shadow-sm border border-border/60 cursor-pointer transition-shadow hover:shadow-md hover:border-primary/30"
    >
      <div className="flex gap-3 mb-3">
        <Avatar className="h-11 w-11">
          <AvatarImage src={job.clientAvatarUrl} />
          <AvatarFallback className="bg-muted font-bold text-primary">{initials}</AvatarFallback>
        </Avatar>
        <div className="flex-1 min-w-0">
          <h3 className="font-bold text-foreground leading-snug line-clamp-2">{job.title}</h3>
          <p className="text-sm text-muted-foreground truncate">{job.clientName || 'Client'}</p>
        </div>
      </div>

      {job.description ? (
        <p className="text-sm text-muted-foreground line-clamp-3 mb-3">{job.description}</p>
      ) : null}

      <span className="inline-block rounded-full bg-primary/15 px-3 py-1 text-xs font-bold text-primary mb-3">
        {skill}
      </span>

      <div className="space-y-1 mb-4 text-sm text-muted-foreground">
        {location ? (
          <p className="flex items-center gap-1.5">
            <MapPin className="h-3.5 w-3.5 shrink-0" />
            {location}
          </p>
        ) : null}
        {posted ? (
          <p className="flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5 shrink-0" />
            {posted}
          </p>
        ) : null}
      </div>

      <div className="flex items-center justify-end gap-2">
        <ShareMenu
          url={shareUrl}
          title={job.title}
          text={shareText}
          stopPropagation
        />
        {isOwnJob ? (
          <span className="text-xs font-semibold text-muted-foreground px-3">Your job</span>
        ) : (
          <Button type="button" className="rounded-full px-6" onClick={handleApply}>
            Apply
          </Button>
        )}
      </div>
    </article>
  );
}
