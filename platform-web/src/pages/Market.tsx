import { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { ProductCard, ProductGrid } from "@/components/market/ProductCard";
import { api } from "@/lib/api/client";
import { useAuth } from "@/hooks/useAuth";
import type { ProductSummary } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { Search } from "lucide-react";

export default function MarketPage() {
  const { isAuthenticated } = useAuth();
  const [tab, setTab] = useState<"shop" | "friends">("shop");
  const [products, setProducts] = useState<ProductSummary[]>([]);
  const [featured, setFeatured] = useState<ProductSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  useEffect(() => {
    setLoading(true);
    const load = async () => {
      try {
        if (tab === "friends" && isAuthenticated) {
          setProducts(await api.getFriendsProducts());
        } else {
          const all = await api.getProducts(search ? { search } : undefined);
          setProducts(all);
          setFeatured(all.slice(0, 8));
        }
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [tab, isAuthenticated, search]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <h1 className="suq-page-title">Marketplace</h1>
          <div className="relative flex-1 max-w-xs">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 suq-muted-text" />
            <Input
              placeholder="Search products…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-9 border-suq-green/20 dark:border-suq-green/40"
            />
          </div>
        </div>

        <div className="bg-suq-green rounded-2xl p-1 flex max-w-xs">
          <button
            onClick={() => setTab("shop")}
            className={cn(
              "flex-1 py-2 rounded-xl text-sm font-semibold",
              tab === "shop" ? "bg-suq-yellow text-suq-foreground" : "text-suq-yellow/70"
            )}
          >
            Shop
          </button>
          {isAuthenticated && (
            <button
              onClick={() => setTab("friends")}
              className={cn(
                "flex-1 py-2 rounded-xl text-sm font-semibold",
                tab === "friends" ? "bg-suq-yellow text-suq-foreground" : "text-suq-yellow/70"
              )}
            >
              Friends
            </button>
          )}
        </div>

        {tab === "shop" && featured.length > 0 && !search && (
          <section>
            <h2 className="font-semibold text-suq-foreground mb-3">Featured</h2>
            <div className="flex gap-3 overflow-x-auto pb-2 -mx-1 px-1">
              {featured.map((p) => (
                <ProductCard key={p.id} product={p} variant="featured" />
              ))}
            </div>
          </section>
        )}

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="aspect-square suq-card animate-pulse border" />
            ))}
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-16 suq-card">
            <p className="suq-muted-text">No products found</p>
          </div>
        ) : (
          <ProductGrid products={products} showSeller={tab === "friends"} />
        )}
      </div>
    </AppShell>
  );
}
