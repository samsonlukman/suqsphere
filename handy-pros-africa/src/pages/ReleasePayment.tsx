import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { supabase } from "@/integrations/supabase/client";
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
  const { user } = useAuth();
  const [transaction, setTransaction] = useState<Transaction | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [reason, setReason] = useState("");

  useEffect(() => {
    if (jobId) fetchTransaction();
  }, [jobId]);

  const fetchTransaction = async () => {
    try {
      const { data, error } = await supabase
        .from("transactions")
        .select("*")
        .eq("job_id", jobId)
        .eq("status", "held")
        .single();

      if (error) throw error;
      setTransaction(data);
    } catch (error) {
      console.error("Error fetching transaction:", error);
      toast.error("No held payment found for this job");
      navigate(`/jobs/${jobId}`);
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (action: 'release' | 'refund') => {
    if (!transaction) return;
    setProcessing(true);

    try {
      const { data, error } = await supabase.functions.invoke('paystack-release', {
        body: {
          transactionId: transaction.id,
          action,
          reason: reason || undefined,
        },
      });

      if (error) throw error;

      toast.success(data.message);
      navigate(`/jobs/${jobId}`);
    } catch (error: any) {
      console.error("Error:", error);
      toast.error(error.message || "Failed to process request");
    } finally {
      setProcessing(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!transaction) {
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
              Release Payment
            </CardTitle>
            <CardDescription>
              Your payment of ₦{transaction.amount.toLocaleString()} is being held securely.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-3 p-4 bg-muted rounded-lg">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Total paid</span>
                <span className="font-medium">₦{transaction.amount.toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Platform fee</span>
                <span>₦{transaction.platform_fee.toLocaleString()}</span>
              </div>
              <div className="flex justify-between border-t pt-2">
                <span className="font-medium">Expert receives</span>
                <span className="font-bold text-primary">₦{transaction.expert_amount.toLocaleString()}</span>
              </div>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Notes (optional)</label>
              <Textarea
                placeholder="Add any notes about the job completion..."
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                rows={3}
              />
            </div>

            <div className="flex gap-3">
              <Button 
                className="flex-1" 
                onClick={() => handleAction('release')}
                disabled={processing}
              >
                {processing ? (
                  <Loader2 className="h-4 w-4 animate-spin mr-2" />
                ) : (
                  <CheckCircle className="h-4 w-4 mr-2" />
                )}
                Release Payment
              </Button>
              <Button 
                variant="outline" 
                onClick={() => handleAction('refund')}
                disabled={processing}
              >
                <XCircle className="h-4 w-4 mr-2" />
                Request Refund
              </Button>
            </div>

            <p className="text-xs text-muted-foreground text-center">
              By releasing payment, you confirm the job was completed satisfactorily.
            </p>
          </CardContent>
        </Card>
      </main>

      <Footer />
    </div>
  );
};

export default ReleasePayment;
