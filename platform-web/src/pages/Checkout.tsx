import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth, useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { formatPrice } from "@/lib/media";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";
import { CheckCircle } from "lucide-react";

function CheckoutContent() {
  const { user } = useAuth();
  const [email, setEmail] = useState(user?.email || "");
  const [phone, setPhone] = useState(user?.phone_number || "");
  const [walletBalance, setWalletBalance] = useState<number | null>(null);
  const [grandTotal, setGrandTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [checkingOut, setCheckingOut] = useState(false);
  const [success, setSuccess] = useState(false);

  useEffect(() => {
    Promise.all([api.getCart(), api.getWallet().catch(() => ({ balance: 0 }))])
      .then(([cart, wallet]) => {
        setGrandTotal(cart.grand_total ?? 0);
        setWalletBalance(wallet.balance ?? wallet.available ?? 0);
      })
      .finally(() => setLoading(false));
  }, []);

  const checkout = async () => {
    if (!email.trim() || !phone.trim()) {
      toast.error("Email and phone are required");
      return;
    }
    setCheckingOut(true);
    try {
      await api.checkoutWallet({ buyer_email: email.trim(), buyer_phone: phone.trim() });
      setSuccess(true);
      toast.success("Order placed successfully!");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Checkout failed");
    } finally {
      setCheckingOut(false);
    }
  };

  if (loading) return <div className="suq-card h-64 animate-pulse" />;

  if (success) {
    return (
      <div className="text-center py-12 suq-card">
        <CheckCircle className="h-16 w-16 text-suq-foreground mx-auto mb-4" />
        <h2 className="text-xl font-bold text-suq-foreground">Order confirmed!</h2>
        <p className="suq-muted-text mt-2 mb-6">Thank you for your purchase.</p>
        <div className="flex gap-3 justify-center">
          <Link to="/market/orders">
            <Button variant="outline" className="border-suq-green">My orders</Button>
          </Link>
          <Link to="/market">
            <Button className="suq-btn-primary">Continue shopping</Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="suq-card p-6 space-y-4">
        <h2 className="font-semibold text-suq-foreground">Contact details</h2>
        <div>
          <Label>Email</Label>
          <Input value={email} onChange={(e) => setEmail(e.target.value)} type="email" className="mt-1" required />
        </div>
        <div>
          <Label>Phone</Label>
          <Input value={phone} onChange={(e) => setPhone(e.target.value)} className="mt-1" required />
        </div>
      </div>

      <div className="suq-card p-6">
        <div className="flex justify-between mb-2">
          <span className="text-suq-muted dark:text-suq-muted">Order total</span>
          <span className="font-bold text-suq-foreground">{formatPrice(grandTotal)}</span>
        </div>
        {walletBalance != null && (
          <div className="flex justify-between text-sm">
            <span className="text-suq-muted dark:text-suq-muted">Wallet balance</span>
            <span className={walletBalance >= grandTotal ? "text-green-700" : "text-red-600"}>
              {formatPrice(walletBalance)}
            </span>
          </div>
        )}
        <p className="text-xs suq-muted-text mt-4">
          Pay with your SuqSphere wallet. Delivery fees apply per seller group when applicable.
        </p>
      </div>

      <Button
        onClick={checkout}
        disabled={checkingOut || grandTotal <= 0}
        className="w-full h-12 suq-btn-primary"
      >
        {checkingOut ? "Processing…" : `Pay ${formatPrice(grandTotal)} with wallet`}
      </Button>
      <Link to="/market/cart" className="block text-center text-sm suq-muted-text hover:text-suq-foreground">
        ← Back to cart
      </Link>
    </div>
  );
}

export default function CheckoutPage() {
  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">Checkout</h1>
        <CheckoutContent />
      </AppShell>
    </RequireAuth>
  );
}
