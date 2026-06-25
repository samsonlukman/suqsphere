import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { MapPin, Calendar, User } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth, useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { mediaUrl, formatPrice, formatRelativeTime } from "@/lib/media";
import type { Gig, GigApplication } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

export default function GigDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user, isAuthenticated } = useAuth();
  const [gig, setGig] = useState<Gig | null>(null);
  const [applications, setApplications] = useState<GigApplication[]>([]);
  const [coverLetter, setCoverLetter] = useState("");
  const [proposedAmount, setProposedAmount] = useState("");
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);

  const load = async () => {
    if (!id) return;
    const g = await api.getGig(Number(id));
    setGig(g);
    if (user && g.poster?.id === user.id) {
      setApplications(await api.getGigApplications(Number(id)));
    }
  };

  useEffect(() => {
    load().finally(() => setLoading(false));
  }, [id, user?.id]);

  const apply = async () => {
    if (!coverLetter.trim()) {
      toast.error("Write a cover letter");
      return;
    }
    setApplying(true);
    try {
      await api.applyGig(Number(id), coverLetter.trim(), proposedAmount ? parseFloat(proposedAmount) : undefined);
      toast.success("Application submitted!");
      setCoverLetter("");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Application failed");
    } finally {
      setApplying(false);
    }
  };

  const handleAccept = async (appId: number) => {
    try {
      await api.acceptApplication(appId);
      toast.success("Application accepted");
      await load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  };

  const handleReject = async (appId: number) => {
    try {
      await api.rejectApplication(appId);
      toast.success("Application rejected");
      await load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  };

  if (loading || !gig) {
    return (
      <AppShell>
        <div className="suq-card h-64 animate-pulse" />
      </AppShell>
    );
  }

  const currency = gig.currency?.currencyName || "NGN";
  const isOwner = user?.id === gig.poster?.id;

  return (
    <AppShell>
      <div className="space-y-4">
        <div className="suq-card p-6">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-xs font-bold uppercase px-2 py-1 rounded-full suq-btn-primary">
              {gig.listing_type === "offer" ? "Service offered" : "Hiring"}
            </span>
            {gig.category && <span className="text-xs suq-muted-text">{gig.category.name}</span>}
          </div>
          <h1 className="suq-page-title">{gig.title}</h1>
          {gig.budget != null && (
            <p className="text-xl font-bold text-suq-foreground mt-2">{formatPrice(gig.budget, currency)}</p>
          )}
          <div className="flex flex-wrap gap-4 mt-4 text-sm suq-muted-text">
            {gig.location && (
              <span className="flex items-center gap-1">
                <MapPin className="h-4 w-4" /> {gig.location}
              </span>
            )}
            {gig.deadline && (
              <span className="flex items-center gap-1">
                <Calendar className="h-4 w-4" /> {gig.deadline}
              </span>
            )}
            {gig.created_at && <span>{formatRelativeTime(gig.created_at)}</span>}
          </div>
          {gig.description && (
            <p className="mt-4 text-suq-foreground/80 leading-relaxed whitespace-pre-wrap">{gig.description}</p>
          )}
          {gig.poster && (
            <Link
              to={`/profile/${gig.poster.id}`}
              className="flex items-center gap-3 mt-6 p-3 rounded-xl border border-suq-green/10 dark:border-suq-green/40 hover:bg-suq-yellow/10"
            >
              <img src={mediaUrl(gig.poster.profile_pics)} alt="" className="h-10 w-10 rounded-full object-cover" />
              <div>
                <p className="font-medium text-suq-foreground flex items-center gap-1">
                  <User className="h-4 w-4" />
                  {gig.poster.first_name || gig.poster.username}
                </p>
                <p className="text-xs suq-muted-text">View profile</p>
              </div>
            </Link>
          )}
        </div>

        {!isOwner && isAuthenticated && gig.listing_type === "hire" && (
          <div className="suq-card p-6 space-y-4">
            <h2 className="font-semibold text-suq-foreground">Apply for this gig</h2>
            <div>
              <Label>Cover letter</Label>
              <Textarea
                value={coverLetter}
                onChange={(e) => setCoverLetter(e.target.value)}
                className="mt-1 min-h-[120px]"
                placeholder="Tell them why you're a great fit…"
              />
            </div>
            <div>
              <Label>Proposed amount (optional)</Label>
              <Input
                type="number"
                value={proposedAmount}
                onChange={(e) => setProposedAmount(e.target.value)}
                className="mt-1"
              />
            </div>
            <Button onClick={apply} disabled={applying} className="w-full suq-btn-primary">
              {applying ? "Submitting…" : "Submit application"}
            </Button>
          </div>
        )}

        {!isAuthenticated && (
          <div className="text-center py-6 suq-card border">
            <Link to="/login" className="text-suq-foreground font-semibold underline">
              Sign in to apply
            </Link>
          </div>
        )}

        {isOwner && applications.length > 0 && (
          <div className="suq-card p-6">
            <h2 className="font-semibold text-suq-foreground mb-4">Applications ({applications.length})</h2>
            <div className="space-y-4">
              {applications.map((app) => (
                <div key={app.id} className="border border-suq-green/10 dark:border-suq-green/40 rounded-xl p-4">
                  <div className="flex items-center gap-3 mb-2">
                    <img
                      src={mediaUrl(app.applicant?.profile_pics)}
                      alt=""
                      className="h-9 w-9 rounded-full object-cover"
                    />
                    <div>
                      <p className="font-medium text-suq-foreground">{app.applicant?.username}</p>
                      <p className="text-xs suq-muted-text capitalize">{app.status}</p>
                    </div>
                  </div>
                  {app.cover_letter && <p className="text-sm text-suq-foreground/80">{app.cover_letter}</p>}
                  {app.status === "pending" && (
                    <div className="flex gap-2 mt-3">
                      <Button size="sm" onClick={() => handleAccept(app.id)} className="suq-btn-primary">
                        Accept
                      </Button>
                      <Button size="sm" variant="outline" onClick={() => handleReject(app.id)}>
                        Reject
                      </Button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export function MyGigsPage() {
  const [gigs, setGigs] = useState<Gig[]>([]);

  useEffect(() => {
    api.getMyGigs().then(setGigs);
  }, []);

  return (
    <RequireAuth>
      <AppShell>
        <div className="flex items-center justify-between mb-4">
          <h1 className="suq-page-title">My gigs</h1>
          <Link to="/gigs/create">
            <Button className="suq-btn-primary">Post new</Button>
          </Link>
        </div>
        {gigs.length === 0 ? (
          <p className="text-center py-12 suq-muted-text suq-card border">No gigs yet</p>
        ) : (
          <div className="space-y-3">
            {gigs.map((g) => (
              <Link key={g.id} to={`/gigs/${g.id}`} className="block">
                <div className="suq-card border p-4 hover:shadow-sm">
                  <p className="font-semibold text-suq-foreground">{g.title}</p>
                  <p className="text-xs suq-muted-text capitalize mt-1">{g.status}</p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </AppShell>
    </RequireAuth>
  );
}
