import { useState, useEffect } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { useAuth } from "@/hooks/useAuth";
import { toast } from "@/hooks/use-toast";
import { Loader2, ShieldCheck, Wallet } from "lucide-react";

interface PaymentModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess?: () => void;
  job: {
    id: string;
    title: string;
    expert_id: string;
    acceptedQuote?: { id: string; amount: number; platform_fee: number; total_with_fee: number } | null;
    paymentSummary?: {
      quote_amount: number;
      platform_fee: number;
      total_due: number;
      milestone_id?: string;
      milestone_title?: string;
    } | null;
    nextMilestone?: { id: string; title: string } | null;
  };
}

export const PaymentModal = ({ open, onOpenChange, onSuccess, job }: PaymentModalProps) => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(false);
  const [walletBalance, setWalletBalance] = useState<number | null>(null);
  const [balanceLoading, setBalanceLoading] = useState(false);

  const summary = job.paymentSummary;
  const quote = job.acceptedQuote;
  const quoteAmount = summary?.quote_amount ?? quote?.amount ?? 0;
  const platformFee = summary?.platform_fee ?? quote?.platform_fee ?? Math.round(quoteAmount * 0.05);
  const totalDue = summary?.total_due ?? quote?.total_with_fee ?? quoteAmount + platformFee;
  const quoteId = quote?.id;
  const milestoneId = summary?.milestone_id ?? job.nextMilestone?.id;
  const milestoneTitle = summary?.milestone_title ?? job.nextMilestone?.title;

  useEffect(() => {
    if (!open || !user) return;
    setBalanceLoading(true);
    suqsphereApi.walletStatus()
      .then((data) => {
        const av = data?.balances?.available;
        setWalletBalance(av != null ? Number(av) : null);
      })
      .catch(() => setWalletBalance(null))
      .finally(() => setBalanceLoading(false));
  }, [open, user]);

  const insufficient = walletBalance != null && walletBalance + 1e-6 < totalDue;

  const handlePayment = async () => {
    if (!user) {
      toast({
        title: "Authentication required",
        description: "Please log in to pay",
        variant: "destructive",
      });
      return;
    }

    if (!quoteId && !summary) {
      toast({
        title: "No accepted quote",
        description: "Accept the expert's quote before paying",
        variant: "destructive",
      });
      return;
    }

    if (insufficient) {
      toast({
        title: "Insufficient balance",
        description: "Add funds to your SuqSphere wallet and try again.",
        variant: "destructive",
      });
      return;
    }

    setLoading(true);

    try {
      const data = await suqsphereApi.walletPay({
        jobId: job.id,
        amount: totalDue,
        quoteId,
        milestoneId,
      }) as { success?: boolean; error?: string; message?: string };

      if (data.success) {
        toast({
          title: "Payment successful",
          description: data.message || "Funds held in escrow from your wallet.",
        });
        onOpenChange(false);
        onSuccess?.();
      } else {
        throw new Error(data.error || "Payment failed");
      }
    } catch (error: unknown) {
      toast({
        title: "Payment failed",
        description: error instanceof Error ? error.message : "Could not pay from wallet",
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Wallet className="h-5 w-5 text-primary" />
            Pay from wallet
          </DialogTitle>
          <DialogDescription>
            Pay for "{job.title}" from your SuqSphere wallet.
            {milestoneTitle ? ` Funding milestone: ${milestoneTitle}.` : " Amount is locked to the accepted quote."}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="flex items-center gap-2 p-3 bg-primary/10 rounded-lg text-sm">
            <ShieldCheck className="h-4 w-4 text-primary" />
            <span>Funds move to escrow until SuqSphere admin pays the expert after job verification</span>
          </div>

          <div className="p-3 bg-muted rounded-lg text-sm space-y-1">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Wallet balance</span>
              <span className="font-medium">
                {balanceLoading ? "…" : walletBalance != null ? `₦${walletBalance.toLocaleString()}` : "Unavailable"}
              </span>
            </div>
            {insufficient && (
              <p className="text-destructive text-xs pt-1">
                Insufficient balance. Open Wallet to add funds.
              </p>
            )}
          </div>

          <div className="space-y-2 p-3 bg-muted rounded-lg text-sm">
            {milestoneTitle && (
              <div className="flex justify-between">
                <span className="text-muted-foreground">Milestone</span>
                <span className="font-medium">{milestoneTitle}</span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-muted-foreground">Agreed job price</span>
              <span>₦{quoteAmount.toLocaleString()}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">Platform fee (5%)</span>
              <span>₦{platformFee.toLocaleString()}</span>
            </div>
            <div className="flex justify-between font-medium border-t pt-2 text-base">
              <span>Total from wallet</span>
              <span className="text-primary">₦{totalDue.toLocaleString()}</span>
            </div>
          </div>
        </div>

        <div className="flex gap-3 justify-end">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={handlePayment} disabled={loading || !quoteAmount || insufficient}>
            {loading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Processing...
              </>
            ) : (
              <>Pay ₦{totalDue.toLocaleString()}</>
            )}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};
