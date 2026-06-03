import { useState, useEffect } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ChatWindow } from "@/components/ChatWindow";
import { PaymentModal } from "@/components/PaymentModal";
import { SafetyTips } from "@/components/SafetyTips";
import { BookingStatusTimeline } from "@/components/BookingStatusTimeline";
import { useAuth } from "@/hooks/useAuth";
import { supabase } from "@/integrations/supabase/client";
import { toast } from "sonner";
import { 
  ChevronLeft, Calendar, MapPin, Clock, User, 
  CheckCircle, XCircle, Loader2, MessageSquare, CreditCard
} from "lucide-react";
import { format } from "date-fns";

interface Job {
  id: string;
  title: string;
  description: string;
  status: string;
  scheduled_date: string | null;
  scheduled_time: string | null;
  location_state: string | null;
  location_area: string | null;
  location_address: string | null;
  price: number | null;
  created_at: string;
  updated_at: string;
  client_id: string;
  expert_id: string;
  category_id: string;
}

interface Profile {
  id: string;
  full_name: string;
  phone: string | null;
  avatar_url: string | null;
}

const JobDetails = () => {
  const { id } = useParams<{ id: string }>();
  const { user, profile } = useAuth();
  const navigate = useNavigate();
  const [job, setJob] = useState<Job | null>(null);
  const [otherUser, setOtherUser] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [paymentModalOpen, setPaymentModalOpen] = useState(false);

  useEffect(() => {
    if (id) fetchJob();
  }, [id]);

  const fetchJob = async () => {
    try {
      const { data: jobData, error: jobError } = await supabase
        .from("jobs")
        .select("*")
        .eq("id", id)
        .single();

      if (jobError) throw jobError;
      setJob(jobData);

      // Fetch the other user's profile
      const otherUserId = jobData.client_id === user?.id 
        ? jobData.expert_id 
        : jobData.client_id;

      const { data: userData, error: userError } = await supabase
        .from("profiles")
        .select("id, full_name, phone, avatar_url")
        .eq("id", otherUserId)
        .single();

      if (!userError && userData) {
        setOtherUser(userData);
      }
    } catch (error) {
      console.error("Error fetching job:", error);
      toast.error("Job not found");
      navigate("/dashboard");
    } finally {
      setLoading(false);
    }
  };

  const updateJobStatus = async (newStatus: "requested" | "confirmed" | "in_progress" | "completed" | "cancelled") => {
    if (!job) return;
    setUpdating(true);

    try {
      const { error } = await supabase
        .from("jobs")
        .update({ status: newStatus })
        .eq("id", job.id);

      if (error) throw error;

      setJob({ ...job, status: newStatus });
      toast.success(`Job ${newStatus === "confirmed" ? "accepted" : newStatus}`);
    } catch (error: any) {
      toast.error(error.message || "Failed to update job");
    } finally {
      setUpdating(false);
    }
  };

  const isExpert = profile?.user_type === "expert";
  const isClient = profile?.user_type === "client";

  const getStatusBadge = (status: string) => {
    const config: Record<string, { label: string; variant: "default" | "secondary" | "outline" | "destructive" }> = {
      requested: { label: "Pending Approval", variant: "secondary" },
      confirmed: { label: "Confirmed", variant: "default" },
      in_progress: { label: "In Progress", variant: "default" },
      completed: { label: "Completed", variant: "outline" },
      cancelled: { label: "Cancelled", variant: "destructive" },
    };
    const { label, variant } = config[status] || { label: status, variant: "secondary" };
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
          {/* Job Details */}
          <div className="lg:col-span-2 space-y-6">
            <Card>
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-2xl mb-2">{job.title}</CardTitle>
                    {getStatusBadge(job.status)}
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* Booking Status Timeline */}
                <BookingStatusTimeline status={job.status} />
                <div>
                  <h4 className="font-medium mb-2">Description</h4>
                  <p className="text-muted-foreground">{job.description}</p>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  {job.scheduled_date && (
                    <div className="flex items-center gap-2 text-sm">
                      <Calendar className="h-4 w-4 text-muted-foreground" />
                      <span>{format(new Date(job.scheduled_date), "PPP")}</span>
                    </div>
                  )}
                  {job.scheduled_time && (
                    <div className="flex items-center gap-2 text-sm">
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <span>{job.scheduled_time}</span>
                    </div>
                  )}
                </div>

                {(job.location_state || job.location_area) && (
                  <div className="flex items-start gap-2 text-sm">
                    <MapPin className="h-4 w-4 text-muted-foreground mt-0.5" />
                    <span>
                      {[job.location_address, job.location_area, job.location_state]
                        .filter(Boolean)
                        .join(", ")}
                    </span>
                  </div>
                )}

                {job.price && (
                  <div className="text-lg font-semibold text-primary">
                    ₦{job.price.toLocaleString()}
                  </div>
                )}

                {/* Expert Actions */}
                {isExpert && job.status === "requested" && (
                  <div className="flex gap-3 pt-4 border-t">
                    <Button 
                      onClick={() => updateJobStatus("confirmed")} 
                      disabled={updating}
                      className="flex-1"
                    >
                      {updating ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <CheckCircle className="h-4 w-4 mr-2" />}
                      Accept Job
                    </Button>
                    <Button 
                      variant="outline" 
                      onClick={() => updateJobStatus("cancelled")}
                      disabled={updating}
                      className="flex-1"
                    >
                      <XCircle className="h-4 w-4 mr-2" />
                      Decline
                    </Button>
                  </div>
                )}

                {isExpert && job.status === "confirmed" && (
                  <div className="pt-4 border-t">
                    <Button 
                      onClick={() => updateJobStatus("in_progress")} 
                      disabled={updating}
                    >
                      {updating && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                      Start Job
                    </Button>
                  </div>
                )}

                {isExpert && job.status === "in_progress" && (
                  <div className="pt-4 border-t">
                    <Button 
                      onClick={() => updateJobStatus("completed")} 
                      disabled={updating}
                    >
                      {updating && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                      Mark as Completed
                    </Button>
                  </div>
                )}

                {/* Client Actions */}
                {isClient && job.status === "requested" && (
                  <div className="flex gap-3 pt-4 border-t">
                    <Button 
                      onClick={() => setPaymentModalOpen(true)}
                      className="flex-1"
                    >
                      <CreditCard className="h-4 w-4 mr-2" />
                      Pay & Confirm
                    </Button>
                    <Button 
                      variant="outline" 
                      onClick={() => updateJobStatus("cancelled")}
                      disabled={updating}
                    >
                      {updating && <Loader2 className="h-4 w-4 animate-spin mr-2" />}
                      Cancel Request
                    </Button>
                  </div>
                )}

                {isClient && (job.status === "confirmed" || job.status === "in_progress") && (
                  <div className="pt-4 border-t space-y-2">
                    <p className="text-sm text-muted-foreground">
                      💰 Payment is held in escrow. Release when job is completed.
                    </p>
                    <Button 
                      onClick={() => navigate(`/jobs/${job.id}/release-payment`)}
                      variant="outline"
                    >
                      <CreditCard className="h-4 w-4 mr-2" />
                      Release Payment
                    </Button>
                  </div>
                )}

                {isClient && job.status === "completed" && (
                  <div className="pt-4 border-t">
                    <Button asChild>
                      <Link to={`/review/${job.id}`}>Leave a Review</Link>
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Other User Info */}
            {otherUser && (
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center gap-4">
                    <div className="h-12 w-12 rounded-full bg-primary/10 flex items-center justify-center">
                      <User className="h-6 w-6 text-primary" />
                    </div>
                    <div>
                      <p className="font-semibold">{otherUser.full_name}</p>
                      <p className="text-sm text-muted-foreground">
                        {isExpert ? "Client" : "Expert"}
                      </p>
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

          {/* Chat Sidebar */}
          <div className="lg:col-span-1 space-y-6">
            <Card className="h-[500px] flex flex-col">
              <CardHeader className="pb-0">
                <CardTitle className="text-lg flex items-center gap-2">
                  <MessageSquare className="h-5 w-5" />
                  Messages
                </CardTitle>
              </CardHeader>
              <CardContent className="flex-1 p-0 overflow-hidden">
                {otherUser && (
                  <ChatWindow
                    jobId={job.id}
                    otherUser={{
                      id: otherUser.id,
                      name: otherUser.full_name,
                      avatar: otherUser.avatar_url || undefined,
                    }}
                  />
                )}
              </CardContent>
            </Card>

            {/* Safety Tips */}
            <SafetyTips variant="full" />
          </div>
        </div>
      </main>

      <Footer />

      {/* Payment Modal */}
      {job && (
        <PaymentModal
          open={paymentModalOpen}
          onOpenChange={setPaymentModalOpen}
          job={{
            id: job.id,
            title: job.title,
            expert_id: job.expert_id,
          }}
        />
      )}
    </div>
  );
};

export default JobDetails;
