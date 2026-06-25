import { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ChatWindow } from "@/components/ChatWindow";
import { PaymentModal } from "@/components/PaymentModal";
import { QuotePanel } from "@/components/QuotePanel";
import { SafetyTips } from "@/components/SafetyTips";
import { BookingStatusTimeline } from "@/components/BookingStatusTimeline";
import { useAuth } from "@/hooks/useAuth";
import { useJob, useUpdateJobStatus, useCompleteMilestone } from "@/hooks/useJobs";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { toast } from "sonner";
import {
  ChevronLeft, Calendar, MapPin, Clock, User,
  Loader2, MessageSquare, CreditCard, Play, CheckCircle, ShieldCheck,
} from "lucide-react";
import { HIRE_STATUS_LABELS, jobRoleForUser } from "@/lib/hireStatus";
import { format } from "date-fns";

const JobDetails = () => {
  const { id } = useParams<{ id: string }>();
  const { user, profile } = useAuth();
  const { data: jobData, isLoading: loading, refetch } = useJob(id);
  const updateStatus = useUpdateJobStatus();
  const completeMilestone = useCompleteMilestone();
  const [updating, setUpdating] = useState(false);
  const [paymentModalOpen, setPaymentModalOpen] = useState(false);
  const [chatExpertId, setChatExpertId] = useState<string | null>(null);
  const [otherUser, setOtherUser] = useState<{
    id: string;
    full_name: string;
    phone: string | null;
    avatar_url: string | null;
  } | null>(null);

  const job = jobData;

  const { isExpert, isClient } = job && user
    ? jobRoleForUser(job, user.id)
    : { isExpert: false, isClient: false };

  const isAdmin = profile?.user_type === "admin";

  const chatOtherUserId = (() => {
    if (!job) return null;
    if (job.expertId) return job.expertId;
    if (isClient && job.isOpenJob) {
      const pick = chatExpertId || job.pendingQuotes?.[0]?.expert_id;
      return pick ? String(pick) : null;
    }
    if (isExpert) return job.clientId;
    return null;
  })();

  useEffect(() => {
    if (!job || !user || !chatOtherUserId) {
      setOtherUser(null);
      return;
    }

    const isChattingWithClient = isExpert || (isClient && job.isOpenJob && chatOtherUserId === job.clientId);
    if (isChattingWithClient && chatOtherUserId === job.clientId) {
      setOtherUser({
        id: job.clientId,
        full_name: job.clientName || "Client",
        phone: null,
        avatar_url: null,
      });
      return;
    }

    suqsphereApi.getExpert(chatOtherUserId).then((expert) => {
      setOtherUser({
        id: String(expert.user_id),
        full_name: expert.name,
        phone: expert.phone || null,
        avatar_url: expert.avatar || null,
      });
    }).catch(() => {
      const fromQuote = job.pendingQuotes?.find((q) => String(q.expert_id) === chatOtherUserId);
      setOtherUser({
        id: chatOtherUserId,
        full_name: fromQuote?.expert_name || "User",
        phone: null,
        avatar_url: null,
      });
    });
  }, [job, user, chatOtherUserId, isExpert, isClient]);

  const updateJobStatus = async (newStatus: string) => {
    if (!job) return;
    setUpdating(true);
    try {
      await updateStatus.mutateAsync({ id: job.id, status: newStatus });
      await refetch();
      toast.success("Job updated");
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to update job");
    } finally {
      setUpdating(false);
    }
  };

  const handleCompleteMilestone = async (milestoneId: string, title: string) => {
    if (!job) return;
    setUpdating(true);
    try {
      await completeMilestone.mutateAsync({ jobId: job.id, milestoneId });
      await refetch();
      toast.success(`"${title}" marked complete. Admin will be notified to release payment.`);
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to mark milestone complete");
    } finally {
      setUpdating(false);
    }
  };

  const getStatusBadge = (status: string) => {
    const label = HIRE_STATUS_LABELS[status] || status;
    const variantMap: Record<string, "default" | "secondary" | "outline" | "destructive"> = {
      requested: "secondary",
      quoted: "secondary",
      awaiting_payment: "default",
      confirmed: "default",
      in_progress: "default",
      pending_payout: "secondary",
      completed: "outline",
      cancelled: "destructive",
    };
    const variant = variantMap[status] || "secondary";
    return <Badge variant={variant} className="text-sm">{label}</Badge>;
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!job) {
    return null;
  }

  const fundableMilestones = (job.milestones || []).filter(
    (m) => m.status === "funded" || m.status === "in_progress"
  );
  const allMilestonesPaidOut = (job.milestones || []).length > 0
    && (job.milestones || []).every((m) => m.status === "paid_out");
  const canCloseJob = isExpert && job.status === "in_progress"
    && !fundableMilestones.length
    && (allMilestonesPaidOut || !(job.milestones || []).length);

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8">
        <Button variant="ghost" className="mb-6" asChild>
          <Link to="/dashboard">
            <ChevronLeft className="h-4 w-4 mr-1" />
            Back to Dashboard
          </Link>
        </Button>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 space-y-6">
            <Card>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-2xl mb-2">{job.title}</CardTitle>
                    <div className="flex items-center gap-2">
                      {getStatusBadge(job.status)}
                      {job.isOpenJob && <Badge variant="outline">Open job</Badge>}
                    </div>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-6">
                <BookingStatusTimeline status={job.status} />

                <div>
                  <h4 className="font-medium mb-2">Description</h4>
                  <p className="text-muted-foreground">{job.description}</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  {job.scheduledDate && (
                    <div className="flex items-center gap-2 text-sm">
                      <Calendar className="h-4 w-4 text-muted-foreground" />
                      <span>{format(new Date(job.scheduledDate), "PPP")}</span>
                    </div>
                  )}
                  {job.scheduledTime && (
                    <div className="flex items-center gap-2 text-sm">
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <span>{job.scheduledTime}</span>
                    </div>
                  )}
                </div>

                {(job.location.state || job.location.area) && (
                  <div className="flex items-start gap-2 text-sm">
                    <MapPin className="h-4 w-4 text-muted-foreground mt-0.5" />
                    <span>
                      {[job.location.address, job.location.area, job.location.state]
                        .filter(Boolean)
                        .join(", ")}
                    </span>
                  </div>
                )}

                {job.estimatedBudget != null && job.estimatedBudget > 0 && (
                  <p className="text-sm text-muted-foreground">
                    Client estimate: ₦{job.estimatedBudget.toLocaleString()} (not final price)
                  </p>
                )}

                {isExpert && fundableMilestones.map((m) => (
                  <div key={m.id} className="pt-2">
                    <Button
                      onClick={() => handleCompleteMilestone(m.id, m.title)}
                      disabled={updating}
                      className="w-full sm:w-auto"
                    >
                      <CheckCircle className="h-4 w-4 mr-2" />
                      Mark "{m.title}" complete
                    </Button>
                  </div>
                ))}

                {isExpert && job.status === "confirmed" && (
                  <div className="pt-4 border-t">
                    <Button onClick={() => updateJobStatus("in_progress")} disabled={updating}>
                      {updating ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Play className="h-4 w-4 mr-2" />}
                      Start job
                    </Button>
                    <p className="text-xs text-muted-foreground mt-2">
                      Payment is in escrow — start when you arrive on-site.
                    </p>
                  </div>
                )}

                {canCloseJob && (
                  <div className="pt-4 border-t">
                    <Button onClick={() => updateJobStatus("completed")} disabled={updating}>
                      {updating && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                      Mark job as complete
                    </Button>
                    <p className="text-xs text-muted-foreground mt-2">
                      All milestones are done. Close the job so the client can leave a review.
                    </p>
                  </div>
                )}

                {job.status === "pending_payout" && (
                  <div className="pt-4 border-t space-y-3">
                    <div className="rounded-lg border border-primary/30 bg-primary/5 p-4 text-sm">
                      <p className="font-medium text-foreground">Milestone awaiting payout</p>
                      <p className="text-muted-foreground mt-1">
                        {isExpert
                          ? "SuqSphere admin will release this milestone to your wallet. The client will fund the next phase after payout."
                          : isClient
                            ? "Your payment for this milestone stays in escrow until admin verifies completion and pays the expert. You will fund the next milestone after that."
                            : "Funds are held until SuqSphere admin releases payment to the expert."}
                      </p>
                    </div>
                    {isAdmin && (
                      <Button asChild>
                        <Link to={`/jobs/${job.id}/release-payment`}>
                          <ShieldCheck className="h-4 w-4 mr-2" />
                          Release payout to expert
                        </Link>
                      </Button>
                    )}
                  </div>
                )}

                {isClient && job.status === "awaiting_payment" && (
                  <div className="flex gap-3 pt-4 border-t">
                    <Button onClick={() => setPaymentModalOpen(true)} className="flex-1">
                      <CreditCard className="h-4 w-4 mr-2" />
                      Pay ₦{(job.paymentSummary?.total_due ?? 0).toLocaleString()}
                      {job.paymentSummary?.milestone_title ? ` — ${job.paymentSummary.milestone_title}` : ""}
                    </Button>
                    <Button variant="outline" onClick={() => updateJobStatus("cancelled")} disabled={updating}>
                      Cancel
                    </Button>
                  </div>
                )}

                {isClient && job.status === "completed" && (
                  <div className="pt-4 border-t">
                    <Button asChild>
                      <Link to={`/review/${job.id}`}>Leave a review</Link>
                    </Button>
                  </div>
                )}

                {isClient && ["requested", "quoted", "awaiting_payment"].includes(job.status) && (
                  <div className="pt-4 border-t">
                    <Button variant="outline" onClick={() => updateJobStatus("cancelled")} disabled={updating}>
                      Cancel request
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>

            <QuotePanel
              jobId={job.id}
              isExpert={isExpert}
              isClient={isClient}
              isOpenJob={job.isOpenJob}
              status={job.status}
              pendingQuote={job.pendingQuote}
              viewerQuote={job.viewerQuote}
              viewerCanQuote={job.viewerCanQuote}
              pendingQuotes={job.pendingQuotes}
              acceptedQuote={job.acceptedQuote}
              milestones={job.milestones}
              paymentSummary={job.paymentSummary}
              onUpdated={() => refetch()}
            />

            {otherUser && !job.isOpenJob && (
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center gap-4">
                    <div className="h-12 w-12 rounded-full bg-primary/10 flex items-center justify-center">
                      <User className="h-6 w-6 text-primary" />
                    </div>
                    <div>
                      <p className="font-semibold">{otherUser.full_name}</p>
                      <p className="text-sm text-muted-foreground">{isExpert ? "Client" : "Expert"}</p>
                    </div>
                    {otherUser.phone && (
                      <Button variant="outline" size="sm" className="ml-auto">
                        Call {otherUser.phone}
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>

          <div className="lg:col-span-1 space-y-6">
            <Card className="h-[500px] flex flex-col">
              <CardHeader className="pb-0">
                <CardTitle className="text-lg flex items-center gap-2">
                  <MessageSquare className="h-5 w-5" />
                  Job chat
                </CardTitle>
                <p className="text-xs text-muted-foreground mt-1">
                  Start the conversation about this job
                </p>
                {isClient && job.isOpenJob && (job.pendingQuotes?.length ?? 0) > 0 && (
                  <div className="flex flex-wrap gap-2 mt-3">
                    {job.pendingQuotes!.map((q) => (
                      <Button
                        key={q.id}
                        type="button"
                        size="sm"
                        variant={
                          String(chatExpertId || job.pendingQuotes![0]?.expert_id) === q.expert_id
                            ? "default"
                            : "outline"
                        }
                        onClick={() => setChatExpertId(q.expert_id)}
                      >
                        {q.expert_name || `Expert #${q.expert_id}`}
                      </Button>
                    ))}
                  </div>
                )}
              </CardHeader>
              <CardContent className="flex-1 p-0 overflow-hidden">
                {otherUser && chatOtherUserId ? (
                  <ChatWindow
                    jobId={job.id}
                    otherUserId={chatOtherUserId}
                    otherUser={{
                      id: otherUser.id,
                      name: otherUser.full_name,
                      avatar: otherUser.avatar_url || undefined,
                    }}
                  />
                ) : (
                  <div className="flex items-center justify-center h-full text-sm text-muted-foreground p-4 text-center">
                    {job.isOpenJob && isClient
                      ? "Chat opens when experts send proposals"
                      : "Chat unavailable"}
                  </div>
                )}
              </CardContent>
            </Card>
            <SafetyTips variant="full" />
          </div>
        </div>
      </main>

      <Footer />

      {job && (
        <PaymentModal
          open={paymentModalOpen}
          onOpenChange={setPaymentModalOpen}
          onSuccess={() => refetch()}
          job={{
            id: job.id,
            title: job.title,
            expert_id: job.expertId,
            acceptedQuote: job.acceptedQuote,
            paymentSummary: job.paymentSummary,
            nextMilestone: job.nextMilestone,
          }}
        />
      )}
    </div>
  );
};

export default JobDetails;
