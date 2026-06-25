import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Loader2, CheckCircle, Wallet } from "lucide-react";
import { Button } from "@/components/ui/button";

/** Legacy route — artisan payments use wallet inline; redirect to dashboard. */
const PaymentCallback = () => {
  const navigate = useNavigate();
  const [done, setDone] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => setDone(true), 800);
    return () => clearTimeout(t);
  }, []);

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="max-w-md w-full mx-auto p-8 text-center space-y-6">
        {done ? (
          <>
            <Wallet className="h-16 w-16 mx-auto text-primary" />
            <h1 className="text-2xl font-bold">Wallet payments</h1>
            <p className="text-muted-foreground">
              Artisan bookings are paid from your SuqSphere wallet on the job page — no card redirect needed.
            </p>
            <Button onClick={() => navigate('/dashboard')} className="mt-4">
              Go to Dashboard
            </Button>
          </>
        ) : (
          <>
            <Loader2 className="h-16 w-16 animate-spin mx-auto text-primary" />
            <p className="text-muted-foreground">Loading…</p>
          </>
        )}
      </div>
    </div>
  );
};

export default PaymentCallback;
