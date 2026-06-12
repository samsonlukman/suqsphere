import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { supabase } from "@/integrations/supabase/client";
import { useAuth } from "@/hooks/useAuth";
import { toast } from "@/hooks/use-toast";
import { Loader2, ShieldCheck, CreditCard } from "lucide-react";

interface PaymentModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  job: {
    id: string;
    title: string;
    expert_id: string;
  };
}

export const PaymentModal = ({ open, onOpenChange, job }: PaymentModalProps) => {
  const { user, profile } = useAuth();
  const navigate = useNavigate();
  const [amount, setAmount] = useState("");
  const [loading, setLoading] = useState(false);

  const handlePayment = async () => {
    if (!user || !profile?.email) {
      toast({
        title: "Authentication required",
        description: "Please log in to make a payment",
        variant: "destructive",
      });
      return;
    }

    const amountNum = parseFloat(amount);
    if (isNaN(amountNum) || amountNum < 100) {
      toast({
        title: "Invalid amount",
        description: "Please enter an amount of at least ₦100",
        variant: "destructive",
      });
      return;
    }

    setLoading(true);

    try {
      const { data, error } = await supabase.functions.invoke('paystack-initialize', {
        body: {
          jobId: job.id,
          amount: amountNum,
          email: profile.email,
          callbackUrl: `${window.location.origin}/payment-callback`,
        },
      });

      if (error) throw error;

      if (data.authorization_url) {
        // Redirect to Paystack checkout
        window.location.href = data.authorization_url;
      } else {
        throw new Error('No authorization URL received');
      }
    } catch (error: any) {
      console.error('Payment error:', error);
      toast({
        title: "Payment failed",
        description: error.message || "Could not initialize payment",
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  const platformFee = parseFloat(amount) ? Math.round(parseFloat(amount) * 0.05) : 0;
  const expertReceives = parseFloat(amount) ? parseFloat(amount) - platformFee : 0;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <CreditCard className="h-5 w-5 text-primary" />
            Make Payment
          </DialogTitle>
          <DialogDescription>
            Pay for "{job.title}" - funds will be held securely until you release them.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="flex items-center gap-2 p-3 bg-primary/10 rounded-lg text-sm">
            <ShieldCheck className="h-4 w-4 text-primary" />
            <span>Your payment is protected with escrow</span>
          </div>

          <div className="space-y-2">
            <Label htmlFor="amount">Amount (₦)</Label>
            <Input
              id="amount"
              type="number"
              placeholder="Enter amount"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              min={100}
            />
          </div>

          {parseFloat(amount) > 0 && (
            <div className="space-y-2 p-3 bg-muted rounded-lg text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Amount</span>
                <span>₦{parseFloat(amount).toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Platform fee (5%)</span>
                <span>₦{platformFee.toLocaleString()}</span>
              </div>
              <div className="flex justify-between font-medium border-t pt-2">
                <span>Expert receives</span>
                <span className="text-primary">₦{expertReceives.toLocaleString()}</span>
              </div>
            </div>
          )}

          <div className="text-xs text-muted-foreground">
            <p className="font-medium mb-1">How escrow works:</p>
            <ol className="list-decimal list-inside space-y-1">
              <li>You pay and funds are held securely</li>
              <li>Expert completes the job</li>
              <li>You release payment when satisfied</li>
            </ol>
          </div>
        </div>

        <div className="flex gap-3 justify-end">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={handlePayment} disabled={loading || !amount}>
            {loading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Processing...
              </>
            ) : (
              <>Pay ₦{parseFloat(amount) ? parseFloat(amount).toLocaleString() : '0'}</>
            )}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};
