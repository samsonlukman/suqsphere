import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trash2, Minus, Plus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { mediaUrl, formatPrice } from "@/lib/media";
import type { CartGroup, CartItem } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

function CartContent() {
  const [groups, setGroups] = useState<CartGroup[]>([]);
  const [items, setItems] = useState<CartItem[]>([]);
  const [grandTotal, setGrandTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const cart = await api.getCart();
      setGroups(cart.groups || []);
      setItems(cart.items || []);
      setGrandTotal(cart.grand_total ?? 0);
    } catch {
      toast.error("Failed to load cart");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const updateQty = async (itemId: number, quantity: number) => {
    if (quantity < 1) return;
    try {
      await api.updateCartItem(itemId, quantity);
      await load();
    } catch {
      toast.error("Could not update quantity");
    }
  };

  const remove = async (itemId: number) => {
    try {
      await api.removeCartItem(itemId);
      await load();
      toast.success("Removed from cart");
    } catch {
      toast.error("Could not remove item");
    }
  };

  const displayGroups = groups.length > 0 ? groups : items.length ? [{ seller_id: 0, items }] : [];

  if (loading) {
    return <div className="suq-card h-64 animate-pulse" />;
  }

  if (displayGroups.length === 0) {
    return (
      <div className="text-center py-16 suq-card">
        <p className="suq-muted-text mb-4">Your cart is empty</p>
        <Link to="/market">
          <Button className="suq-btn-primary">Browse marketplace</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {displayGroups.map((group, gi) => (
        <div key={gi} className="suq-card overflow-hidden">
          {group.seller_name && (
            <div className="px-4 py-2 bg-suq-green/5 text-sm font-medium text-suq-foreground">
              Seller: {group.seller_name}
            </div>
          )}
          {group.items.map((item) => {
            const p = item.product;
            const img = p.images?.[0]?.image;
            const currency = p.currency?.currencyName || "NGN";
            return (
              <div key={item.id} className="flex gap-3 p-4 border-t border-suq-green/5">
                {img && (
                  <img src={mediaUrl(img)} alt="" className="h-20 w-20 rounded-lg object-cover shrink-0" />
                )}
                <div className="flex-1 min-w-0">
                  <Link to={`/market/product/${p.id}`} className="font-medium text-suq-foreground hover:underline line-clamp-2">
                    {p.title}
                  </Link>
                  <p className="text-suq-foreground font-bold mt-1">
                    {formatPrice(p.price, currency)}
                  </p>
                  <div className="flex items-center gap-2 mt-2">
                    <button
                      onClick={() => updateQty(item.id, item.quantity - 1)}
                      className="p-1 rounded border border-suq-green/20 dark:border-suq-green/40"
                    >
                      <Minus className="h-4 w-4" />
                    </button>
                    <span className="w-8 text-center text-sm">{item.quantity}</span>
                    <button
                      onClick={() => updateQty(item.id, item.quantity + 1)}
                      className="p-1 rounded border border-suq-green/20 dark:border-suq-green/40"
                    >
                      <Plus className="h-4 w-4" />
                    </button>
                    <button onClick={() => remove(item.id)} className="ml-auto p-1 text-red-500">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
          {group.delivery_fee != null && group.delivery_fee > 0 && (
            <div className="px-4 py-2 text-xs suq-muted-text border-t">
              Delivery fee: {formatPrice(group.delivery_fee)}
            </div>
          )}
        </div>
      ))}

      <div className="suq-card p-4 flex items-center justify-between">
        <span className="font-semibold text-suq-foreground">Total</span>
        <span className="text-xl font-bold text-suq-foreground">{formatPrice(grandTotal)}</span>
      </div>

      <Link to="/market/checkout">
        <Button className="w-full h-12 suq-btn-primary text-base">Proceed to checkout</Button>
      </Link>
    </div>
  );
}

export default function CartPage() {
  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">Cart</h1>
        <CartContent />
      </AppShell>
    </RequireAuth>
  );
}
