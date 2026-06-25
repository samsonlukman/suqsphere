import { useState } from "react";
import { Link } from "react-router-dom";
import { Search as SearchIcon, User, FileText, Store, Briefcase } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api/client";
import { mediaUrl } from "@/lib/media";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Record<string, unknown[]> | null>(null);
  const [loading, setLoading] = useState(false);

  const search = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const data = await api.search(query.trim());
      setResults(data as Record<string, unknown[]>);
    } finally {
      setLoading(false);
    }
  };

  const users = (results?.users || results?.profiles || []) as {
    id: number;
    username: string;
    first_name?: string;
    profile_pics?: string;
  }[];
  const posts = (results?.posts || []) as { id: number; postContent?: string }[];
  const products = (results?.products || []) as { id: number; title: string }[];
  const gigs = (results?.gigs || []) as { id: number; title: string }[];

  return (
    <AppShell>
      <div className="space-y-4">
        <h1 className="suq-page-title">Search</h1>
        <div className="flex gap-2">
          <div className="relative flex-1">
            <SearchIcon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 suq-muted-text" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && search()}
              placeholder="Search people, posts, products, gigs…"
              className="pl-9"
            />
          </div>
          <Button onClick={search} disabled={loading} className="suq-btn-primary">
            Search
          </Button>
        </div>

        {results && (
          <div className="space-y-6">
            {users.length > 0 && (
              <section>
                <h2 className="font-semibold text-suq-foreground mb-3 flex items-center gap-2">
                  <User className="h-4 w-4" /> People
                </h2>
                <div className="space-y-2">
                  {users.map((u) => (
                    <Link
                      key={u.id}
                      to={`/profile/${u.id}`}
                      className="flex items-center gap-3 suq-card rounded-xl border p-3 hover:shadow-sm"
                    >
                      <img src={mediaUrl(u.profile_pics)} alt="" className="h-10 w-10 rounded-full object-cover" />
                      <span className="font-medium text-suq-foreground">{u.first_name || u.username}</span>
                    </Link>
                  ))}
                </div>
              </section>
            )}
            {posts.length > 0 && (
              <section>
                <h2 className="font-semibold text-suq-foreground mb-3 flex items-center gap-2">
                  <FileText className="h-4 w-4" /> Posts
                </h2>
                {posts.map((p) => (
                  <Link key={p.id} to={`/post/${p.id}`} className="block suq-card rounded-xl border p-3 mb-2 hover:shadow-sm">
                    <p className="text-sm text-suq-foreground line-clamp-2">{p.postContent}</p>
                  </Link>
                ))}
              </section>
            )}
            {products.length > 0 && (
              <section>
                <h2 className="font-semibold text-suq-foreground mb-3 flex items-center gap-2">
                  <Store className="h-4 w-4" /> Products
                </h2>
                {products.map((p) => (
                  <Link key={p.id} to={`/market/product/${p.id}`} className="block suq-card rounded-xl border p-3 mb-2">
                    {p.title}
                  </Link>
                ))}
              </section>
            )}
            {gigs.length > 0 && (
              <section>
                <h2 className="font-semibold text-suq-foreground mb-3 flex items-center gap-2">
                  <Briefcase className="h-4 w-4" /> Gigs
                </h2>
                {gigs.map((g) => (
                  <Link key={g.id} to={`/gigs/${g.id}`} className="block suq-card rounded-xl border p-3 mb-2">
                    {g.title}
                  </Link>
                ))}
              </section>
            )}
            {users.length === 0 && posts.length === 0 && products.length === 0 && gigs.length === 0 && (
              <p className="text-center suq-muted-text py-8">No results found</p>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
