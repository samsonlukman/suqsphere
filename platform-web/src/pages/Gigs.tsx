import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { GigCard } from "@/components/gigs/GigCard";
import { api } from "@/lib/api/client";
import { useAuth } from "@/hooks/useAuth";
import type { Gig } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export default function GigsPage() {
  const { isAuthenticated } = useAuth();
  const [tab, setTab] = useState<"hire" | "offer">("hire");
  const [gigs, setGigs] = useState<Gig[]>([]);
  const [categories, setCategories] = useState<{ id: number; name: string }[]>([]);
  const [category, setCategory] = useState<number | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getServiceCategories().then(setCategories).catch(() => {});
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = {
        status: "open",
        listing_type: tab === "hire" ? "hire" : "offer",
      };
      if (category) params.category = category;
      if (search.trim()) params.search = search.trim();
      setGigs(await api.getGigs(params));
    } finally {
      setLoading(false);
    }
  }, [tab, category, search]);

  useEffect(() => {
    const t = setTimeout(load, search ? 400 : 0);
    return () => clearTimeout(t);
  }, [load, search]);

  return (
    <AppShell>
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <h1 className="suq-page-title">Gigs & Services</h1>
          {isAuthenticated && (
            <Link to="/gigs/create">
              <Button className="suq-btn-primary gap-2">
                <Plus className="h-4 w-4" /> Post gig
              </Button>
            </Link>
          )}
        </div>

        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 suq-muted-text" />
          <Input
            placeholder="Search gigs…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 border-suq-green/20 dark:border-suq-green/40"
          />
        </div>

        <div className="bg-suq-green rounded-2xl p-1 flex">
          <button
            onClick={() => setTab("hire")}
            className={cn(
              "flex-1 py-2.5 rounded-xl text-sm font-semibold",
              tab === "hire" ? "bg-suq-yellow text-suq-foreground" : "text-suq-yellow/70"
            )}
          >
            Hire talent
          </button>
          <button
            onClick={() => setTab("offer")}
            className={cn(
              "flex-1 py-2.5 rounded-xl text-sm font-semibold",
              tab === "offer" ? "bg-suq-yellow text-suq-foreground" : "text-suq-yellow/70"
            )}
          >
            Services offered
          </button>
        </div>

        {categories.length > 0 && (
          <div className="flex gap-2 overflow-x-auto pb-1">
            <button
              onClick={() => setCategory(null)}
              className={cn(
                "shrink-0 px-3 py-1.5 rounded-full text-xs font-medium border",
                !category ? "suq-btn-primary border-suq-green" : "border-suq-green/20 dark:border-suq-green/40 text-suq-foreground"
              )}
            >
              All
            </button>
            {categories.map((c) => (
              <button
                key={c.id}
                onClick={() => setCategory(c.id)}
                className={cn(
                  "shrink-0 px-3 py-1.5 rounded-full text-xs font-medium border",
                  category === c.id ? "suq-btn-primary border-suq-green" : "border-suq-green/20 dark:border-suq-green/40 text-suq-foreground"
                )}
              >
                {c.name}
              </button>
            ))}
          </div>
        )}

        {isAuthenticated && (
          <Link to="/gigs/mine" className="text-sm font-medium text-suq-foreground underline">
            My gigs →
          </Link>
        )}

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-32 suq-card animate-pulse border" />
            ))}
          </div>
        ) : gigs.length === 0 ? (
          <div className="text-center py-16 suq-card">
            <p className="suq-muted-text">No gigs found</p>
          </div>
        ) : (
          <div className="space-y-3">
            {gigs.map((gig) => (
              <GigCard key={gig.id} gig={gig} />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
