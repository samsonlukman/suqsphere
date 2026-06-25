import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { useAuth } from "@/hooks/useAuth";
import { useJobs, useUpdateJobStatus } from "@/hooks/useJobs";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { RatingStars } from "@/components/RatingStars";
import { VerificationBadge, AvailabilityBadge } from "@/components/Badges";
import { toast } from "sonner";
import { 
  Briefcase, MessageSquare, Star, 
  CheckCircle, Clock, AlertCircle, Settings,
  Calendar, Loader2
} from "lucide-react";
import { HIRE_STATUS_LABELS, PENDING_QUOTE_STATUSES } from "@/lib/hireStatus";

interface Job {
  id: string;
  title: string;
  description: string;
  status: string;
  created_at: string;
  scheduled_date: string | null;
  client_id: string;
  price: number | null;
}

const ExpertDashboard = () => {
  const { user, profile, expertProfile, refreshProfile } = useAuth();
  const { data: jobList = [], isLoading: loading, refetch } = useJobs('expert');
  const updateStatus = useUpdateJobStatus();
  const [updating, setUpdating] = useState<string | null>(null);

  const jobs = jobList.map((j) => ({
    id: j.id,
    title: j.title,
    description: j.description,
    status: j.status,
    created_at: j.createdAt,
    scheduled_date: j.scheduledDate || null,
    client_id: j.clientId,
    price: j.price,
  }));

  const updateJobStatus = async (jobId: string, newStatus: "confirmed" | "cancelled") => {
    setUpdating(jobId);
    try {
      if (newStatus === 'confirmed') {
        await suqsphereApi.respondBooking(Number(jobId), 'accept');
      } else {
        await suqsphereApi.respondBooking(Number(jobId), 'decline');
      }
      await refetch();
      toast.success(newStatus === "confirmed" ? "Job accepted!" : "Job declined");
    } catch (error: unknown) {
      const msg = error instanceof Error ? error.message : "Failed to update job";
      toast.error(msg);
    } finally {
      setUpdating(null);
    }
  };

  const pendingJobs = jobs.filter(j => (PENDING_QUOTE_STATUSES as readonly string[]).includes(j.status));
  const activeJobs = jobs.filter(j => ["confirmed", "in_progress", "pending_payout"].includes(j.status));
  const completedJobs = jobs.filter(j => j.status === "completed");

  const profileCompletion = calculateProfileCompletion();

  function calculateProfileCompletion() {
    let score = 0;
    if (profile?.full_name) score += 20;
    if (profile?.phone) score += 15;
    if (profile?.avatar_url) score += 15;
    if (profile?.state && profile?.area) score += 15;
    if (expertProfile?.bio) score += 20;
    if (expertProfile?.years_experience && expertProfile.years_experience > 0) score += 15;
    return score;
  }

  const getStatusBadge = (status: string) => {
    const expertLabels: Record<string, string> = {
      requested: "Send quote",
      quoted: "Awaiting client",
      awaiting_payment: "Awaiting payment",
      confirmed: "Paid — start job",
      in_progress: "In Progress",
      pending_payout: "Awaiting payout",
      completed: "Completed & paid",
      cancelled: "Cancelled",
    };
    const label = expertLabels[status] || HIRE_STATUS_LABELS[status] || status;
    const variantMap: Record<string, "default" | "secondary" | "outline" | "destructive"> = {
      requested: "destructive",
      quoted: "secondary",
      awaiting_payment: "secondary",
      confirmed: "default",
      in_progress: "default",
      pending_payout: "secondary",
      completed: "outline",
      cancelled: "secondary",
    };
    const variant = variantMap[status] || "secondary";
    return <Badge variant={variant}>{label}</Badge>;
  };

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8">
        {/* Welcome */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
          <div>
            <h1 className="text-3xl font-bold text-foreground mb-2">
              Welcome, {profile?.full_name?.split(" ")[0]}!
            </h1>
            <div className="flex items-center gap-3">
              {expertProfile?.is_verified && <VerificationBadge type="verified" />}
              {expertProfile?.is_top_rated && <VerificationBadge type="top-rated" />}
              <AvailabilityBadge status={expertProfile?.availability || "available"} />
            </div>
          </div>
          <Button variant="outline" asChild>
            <Link to="/expert/profile">
              <Settings className="mr-2 h-4 w-4" />
              Edit Profile
            </Link>
          </Button>
        </div>

        {/* Profile Completion Alert */}
        {profileCompletion < 100 && (
          <Card className="mb-8 border-warning/50 bg-warning/5">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-5 w-5 text-warning" />
                  <span className="font-medium">Complete Your Profile</span>
                </div>
                <span className="text-sm text-muted-foreground">{profileCompletion}% complete</span>
              </div>
              <Progress value={profileCompletion} className="h-2 mb-3" />
              <p className="text-sm text-muted-foreground mb-3">
                A complete profile helps you get more job requests and builds trust with clients.
              </p>
              <Button size="sm" asChild>
                <Link to="/expert/profile">Complete Profile</Link>
              </Button>
            </CardContent>
          </Card>
        )}

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
          <Card>
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-foreground">{pendingJobs.length}</div>
              <div className="text-xs text-muted-foreground">New Requests</div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-foreground">{activeJobs.length}</div>
              <div className="text-xs text-muted-foreground">Active Jobs</div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-foreground">{expertProfile?.completed_jobs || 0}</div>
              <div className="text-xs text-muted-foreground">Completed</div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <div className="flex items-center justify-center gap-1">
                <Star className="h-4 w-4 text-warning fill-warning" />
                <span className="text-2xl font-bold text-foreground">
                  {Number(expertProfile?.avg_rating || 0).toFixed(1)}
                </span>
              </div>
              <div className="text-xs text-muted-foreground">Rating</div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4 text-center">
              <div className="text-2xl font-bold text-foreground">{expertProfile?.review_count || 0}</div>
              <div className="text-xs text-muted-foreground">Reviews</div>
            </CardContent>
          </Card>
        </div>

        {/* Quick link for experts */}
        <Card className="mb-8">
          <CardContent className="p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div>
              <p className="font-medium">Open jobs from clients</p>
              <p className="text-sm text-muted-foreground">
                Browse posted jobs and send milestone proposals
              </p>
            </div>
            <Button asChild>
              <Link to="/jobs/open">Browse open jobs</Link>
            </Button>
          </CardContent>
        </Card>

        {/* Jobs Tabs */}
        <Tabs defaultValue="requests">
          <TabsList>
            <TabsTrigger value="requests" className="gap-2">
              New Requests
              {pendingJobs.length > 0 && (
                <Badge variant="destructive" className="h-5 w-5 p-0 flex items-center justify-center">
                  {pendingJobs.length}
                </Badge>
              )}
            </TabsTrigger>
            <TabsTrigger value="active">Active ({activeJobs.length})</TabsTrigger>
            <TabsTrigger value="completed">Completed ({completedJobs.length})</TabsTrigger>
          </TabsList>

          <TabsContent value="requests" className="mt-6">
            {pendingJobs.length > 0 ? (
              <div className="space-y-4">
                {pendingJobs.map((job) => (
                  <Card key={job.id}>
                    <CardContent className="p-6">
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            {getStatusBadge(job.status)}
                            <span className="text-sm text-muted-foreground">
                              {new Date(job.created_at).toLocaleDateString()}
                            </span>
                          </div>
                          <h3 className="font-semibold text-foreground mb-1">{job.title}</h3>
                          <p className="text-sm text-muted-foreground mb-3">{job.description}</p>
                          {job.scheduled_date && (
                            <div className="flex items-center gap-1 text-sm text-muted-foreground">
                              <Calendar className="h-4 w-4" />
                              Requested for: {new Date(job.scheduled_date).toLocaleDateString()}
                            </div>
                          )}
                        </div>
                        <div className="flex flex-col gap-2">
                          <Button size="sm" asChild>
                            <Link to={`/jobs/${job.id}`}>
                              {job.status === "requested" ? "Review & quote" : "View job"}
                            </Link>
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <div className="h-16 w-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <Briefcase className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="font-semibold text-foreground mb-2">No New Requests</h3>
                  <p className="text-muted-foreground">
                    New job requests from clients will appear here
                  </p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="active" className="mt-6">
            {activeJobs.length > 0 ? (
              <div className="space-y-4">
                {activeJobs.map((job) => (
                  <Card key={job.id}>
                    <CardContent className="p-6">
                      <div className="flex items-start justify-between">
                        <div>
                          <div className="flex items-center gap-2 mb-2">
                            {getStatusBadge(job.status)}
                          </div>
                          <h3 className="font-semibold text-foreground mb-1">{job.title}</h3>
                          <p className="text-sm text-muted-foreground">{job.description}</p>
                        </div>
                        <div className="flex flex-col gap-2">
                          <Button size="sm" asChild>
                            <Link to={`/jobs/${job.id}`}>Manage Job</Link>
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <div className="h-16 w-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <Clock className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="font-semibold text-foreground mb-2">No Active Jobs</h3>
                  <p className="text-muted-foreground">
                    Jobs you're currently working on will appear here
                  </p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="completed" className="mt-6">
            {completedJobs.length > 0 ? (
              <div className="space-y-4">
                {completedJobs.map((job) => (
                  <Card key={job.id}>
                    <CardContent className="p-6">
                      <div className="flex items-start justify-between">
                        <div>
                          <h3 className="font-semibold text-foreground mb-1">{job.title}</h3>
                          <p className="text-sm text-muted-foreground">{job.description}</p>
                          {job.price && (
                            <p className="text-sm font-medium text-primary mt-2">
                              ₦{job.price.toLocaleString()}
                            </p>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          {getStatusBadge(job.status)}
                          <Button variant="outline" size="sm" asChild>
                            <Link to={`/jobs/${job.id}`}>View</Link>
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <div className="h-16 w-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <CheckCircle className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="font-semibold text-foreground mb-2">No Completed Jobs Yet</h3>
                  <p className="text-muted-foreground">
                    Your completed jobs will appear here
                  </p>
                </CardContent>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      </main>

      <Footer />
    </div>
  );
};

export default ExpertDashboard;
