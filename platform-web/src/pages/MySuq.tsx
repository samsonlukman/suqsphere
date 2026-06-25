import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Package, Tag, ShoppingBag } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { mediaUrl, formatPrice, formatRelativeTime } from "@/lib/media";
import type { Order, ProductSummary } from "@/lib/types";

function MySuqHub() {
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [sales, setSales] = useState<Order[]>([]);

  useEffect(() => {
    Promise.all([
      api.getMyProducts().catch(() => []),
      api.getOrders().catch(() => []),
      api.getSales().catch(() => []),
    ]).then(([p, o, s]) => {
      setProducts(p);
      setOrders(o);
      setSales(s);
    });
  }, []);

  const links = [
    { to: "/market/sell", icon: Tag, label: "Add listing", desc: "List a new product" },
    { to: "/market/listings", icon: Package, label: "My listings", desc: `${products.length} active` },
    { to: "/market/orders", icon: ShoppingBag, label: "My orders", desc: `${orders.length} orders` },
    { to: "/market/sales", icon: ShoppingBag, label: "My sales", desc: `${sales.length} sales` },
  ];

  return (
    <div className="grid sm:grid-cols-2 gap-4">
      {links.map(({ to, icon: Icon, label, desc }) => (
        <Link
          key={to}
          to={to}
          className="flex items-center gap-4 suq-card p-5 hover:shadow-md hover:border-suq-green/25 transition-all"
        >
          <div className="h-12 w-12 rounded-xl bg-suq-green flex items-center justify-center">
            <Icon className="h-6 w-6 text-suq-yellow" />
          </div>
          <div>
            <p className="font-semibold text-suq-foreground">{label}</p>
            <p className="text-sm suq-muted-text">{desc}</p>
          </div>
        </Link>
      ))}
    </div>
  );
}

function OrdersList({ type }: { type: "orders" | "sales" }) {
  const [items, setItems] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (type === "orders" ? api.getOrders() : api.getSales())
      .then(setItems)
      .finally(() => setLoading(false));
  }, [type]);

  if (loading) return <div className="h-48 animate-pulse suq-card" />;

  if (items.length === 0) {
    return (
      <p className="text-center suq-muted-text py-12 suq-card border">
        No {type} yet
      </p>
    );
  }

  return (
    <div className="space-y-3">
      {items.map((order) => (
        <div key={order.id} className="suq-card p-4">
          <div className="flex justify-between items-start">
            <div>
              <p className="font-medium text-suq-foreground">Order #{order.id}</p>
              <p className="text-xs suq-muted-text">{formatRelativeTime(order.created_at)}</p>
            </div>
            <span className="text-xs font-semibold px-2 py-1 rounded-full bg-suq-yellow/50 text-suq-foreground capitalize">
              {order.status}
            </span>
          </div>
          {order.total_amount != null && (
            <p className="text-suq-foreground font-bold mt-2">{formatPrice(order.total_amount)}</p>
          )}
        </div>
      ))}
    </div>
  );
}

export function MySuqPage() {
  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">My Suq</h1>
        <MySuqHub />
      </AppShell>
    </RequireAuth>
  );
}

export function MyOrdersPage() {
  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">My orders</h1>
        <OrdersList type="orders" />
      </AppShell>
    </RequireAuth>
  );
}

export function MySalesPage() {
  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">My sales</h1>
        <OrdersList type="sales" />
      </AppShell>
    </RequireAuth>
  );
}

export function MyListingsPage() {
  const [products, setProducts] = useState<ProductSummary[]>([]);

  useEffect(() => {
    api.getMyProducts().then(setProducts);
  }, []);

  return (
    <RequireAuth>
      <AppShell>
        <div className="flex items-center justify-between mb-4">
          <h1 className="suq-page-title">My listings</h1>
          <Link to="/market/sell" className="text-sm font-semibold text-suq-foreground underline">
            + Add new
          </Link>
        </div>
        {products.length === 0 ? (
          <p className="text-center py-12 suq-muted-text suq-card border">No listings yet</p>
        ) : (
          <div className="space-y-3">
            {products.map((p) => (
              <Link
                key={p.id}
                to={`/market/product/${p.id}`}
                className="flex gap-3 suq-card border p-4 hover:shadow-sm"
              >
                {p.images?.[0] && (
                  <img src={mediaUrl(p.images[0].image)} alt="" className="h-16 w-16 rounded-lg object-cover" />
                )}
                <div>
                  <p className="font-medium text-suq-foreground">{p.title}</p>
                  <p className="text-sm suq-muted-text capitalize">{p.status || "active"}</p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </AppShell>
    </RequireAuth>
  );
}
