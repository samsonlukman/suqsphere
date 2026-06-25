import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { suqsphereApi, MilestoneRow } from "@/integrations/suqsphere/client";
import { jobFromApi } from "@/integrations/suqsphere/adapters";
import { useAuth } from "@/hooks/useAuth";
import { toast } from "sonner";
import { Loader2, CheckCircle, XCircle, ShieldCheck, ArrowLeft } from "lucide-react";

interface Transaction {
  id: string;
  amount: number;
  expert_amount: number;
  platform_fee: number;
  status: string;
  job_id: string;
}

const ReleasePayment = () => {
  const { id: jobId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { profile } = useAuth();
  const isAdmin = profile?.user_type === "admin";
  const [transaction, setTransaction] = useState<Transaction | null>(null);
  const [pendingMilestones, setPendingMilestones] = useState<MilestoneRow[]>([]);
  const [jobTitle, setJobTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState<string | null>(null);
  const [reason, setReason] = useState("");

  useEffect(() => {
    if (!isAdmin) {
      toast.error("Only SuqSphere admin can release escrow payments");
      navigate(jobId ? `/jobs/${jobId}` : "/");
      return;
    }
    if (jobId) fetchData();
  }, [jobId, isAdmin]);

  const fetchData = async () => {
    try {
      const [jobRow, txs] = await Promise.all([
        suqsphereApi.getJob(jobId!),
        suqsphereApi.listTransactions(),
      ]);
      const job = jobFromApi(jobRow);
      setJobTitle(job.title);

      const milestones = (job.milestones || []).filter(
        (m) => m.status === "completed_pending_payout"
      );
      setPendingMilestones(milestones);

      if (milestones.length === 0) {
        const data = txs.find((t) => t.job_id === jobId && t.status === "held");
        if (!data) throw new Error("No held payment");
        setTransaction(data as Transaction);
      }
    } catch (error) {
      console.error("Error fetching release data:", error);
      toast.error("No pending payout found for this job");
      navigate(`/jobs/${jobId}`);
    } finally {
      setLoading(false);
    }
  };

  const handleMilestoneRelease = async (milestoneId: string) => {
    setProcessing(milestoneId);
    try {
      const data = await suqsphereApi.milestoneRelease(milestoneId);
      toast.success("Milestone payout released to expert");
      if ((data as { job?: { status: string } }).job?.status === "completed") {
        navigate(`/jobs/${jobId}`);
      } else {
        await fetchData();
      }
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to release milestone");
    } finally {
      setProcessing(null);
    }
  };

  const handleLegacyAction = async (action: "release" | "refund") => {
    if (!transaction) return;
    setProcessing(action);
    try {
      const data = await suqsphereApi.paystackRelease(jobId!, action);
      toast.success((data as { message?: string }).message || "Done");
      navigate(`/jobs/${jobId}`);
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to process request");
    } finally {
      setProcessing(null);
    }
  };

  if (!isAdmin || loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  const hasMilestones = pendingMilestones.length > 0;

  if (!hasMilestones && !transaction) {
    return null;
  }

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8 max-w-2xl">
        <Button
          variant="ghost"
          className="mb-6"
          onClick={() => navigate(`/jobs/${jobId}`)}
        >
          <ArrowLeft className="h-4 w-4 mr-1" />
          Back to Job
        </Button>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-primary" />
              Admin — Release escrow
            </CardTitle>
            <CardDescription>
              {hasMilestones
                ? `Release milestone payouts for "${jobTitle}".`
                : `₦${transaction!.amount.toLocaleString()} is held in escrow for this job.`}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {hasMilestones ? (
              <div className="space-y-4">
                {pendingMilestones.map((m) => (
                  <div key={m.id} className="p-4 bg-muted rounded-lg space-y-3">
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="font-medium">{m.title}</p>
                        <p className="text-sm text-muted-foreground capitalize">
                          {m.status.replace(/_/g, " ")}
                        </p>
                      </div>
                      <p className="font-bold text-primary">₦{Number(m.amount).toLocaleString()}</p>
                    </div>
                    <div className="text-xs text-muted-foreground space-y-1">
                      <div className="flex justify-between">
                        <span>Platform fee</span>
                        <span>₦{Number(m.platform_fee).toLocaleString()}</span>
                      </div>
                      <div className="flex justify-between font-medium text-foreground">
                        <span>Expert receives</span>
                        <span>₦{Number(m.amount).toLocaleString()}</span>
                      </div>
                    </div>
                    <Button
                      className="w-full"
                      onClick={() => handleMilestoneRelease(m.id)}
                      disabled={processing === m.id}
                    >
                      {processing === m.id ? (
                        <Loader2 className="h-4 w-4 animate-spin mr-2" />
                      ) : (
                        <CheckCircle className="h-4 w-4 mr-2" />
                      )}
                      Release milestone payout
                    </Button>
                  </div>
                ))}
              </div>
            ) : (
              <>
                <div className="space-y-3 p-4 bg-muted rounded-lg">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Total in escrow</span>
                    <span className="font-medium">₦{transaction!.amount.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Platform fee</span>
                    <span>₦{transaction!.platform_fee.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between border-t pt-2">
                    <span className="font-medium">Expert receives</span>
                    <span className="font-bold text-primary">₦{transaction!.expert_amount.toLocaleString()}</span>
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium">Notes (optional)</label>
                  <Textarea
                    placeholder="Admin notes about verification..."
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    rows={3}
                  />
                </div>

                <div className="flex gap-3">
                  <Button
                    className="flex-1"
                    onClick={() => handleLegacyAction("release")}
                    disabled={!!processing}
                  >
                    {processing === "release" ? (
                      <Loader2 className="h-4 w-4 animate-spin mr-2" />
                    ) : (
                      <CheckCircle className="h-4 w-4 mr-2" />
                    )}
                    Pay expert from escrow
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => handleLegacyAction("refund")}
                    disabled={!!processing}
                  >
                    <XCircle className="h-4 w-4 mr-2" />
                    Refund client
                  </Button>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </main>

      <Footer />
    </div>
  );
};

export default ReleasePayment;
