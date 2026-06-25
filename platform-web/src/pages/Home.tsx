import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { CreatePostBox } from "@/components/social/CreatePostBox";
import { PostCard } from "@/components/social/PostCard";
import { CommentsPanel } from "@/components/social/CommentsPanel";
import { api } from "@/lib/api/client";
import { useAuth } from "@/hooks/useAuth";
import type { Post } from "@/lib/types";
import { cn } from "@/lib/utils";

export default function HomePage() {
  const { isAuthenticated } = useAuth();
  const [tab, setTab] = useState<"friends" | "discover">("discover");

  useEffect(() => {
    if (isAuthenticated) setTab((t) => (t === "discover" ? "friends" : t));
    else setTab("discover");
  }, [isAuthenticated]);
  const [posts, setPosts] = useState<Post[]>([]);
  const [loading, setLoading] = useState(true);
  const [commentPostId, setCommentPostId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data =
        tab === "friends" && isAuthenticated
          ? await api.getFriendsFeed()
          : await api.getPublicFeed();
      setPosts(data);
    } catch {
      if (tab === "friends") {
        setTab("discover");
      }
    } finally {
      setLoading(false);
    }
  }, [tab, isAuthenticated]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <AppShell>
      <div className="space-y-4">
        <div className="bg-suq-green rounded-2xl p-1 flex">
          {isAuthenticated && (
            <button
              onClick={() => setTab("friends")}
              className={cn(
                "flex-1 py-2.5 rounded-xl text-sm font-semibold transition-colors",
                tab === "friends" ? "bg-suq-yellow text-suq-green" : "text-suq-yellow/70"
              )}
            >
              Friends
            </button>
          )}
          <button
            onClick={() => setTab("discover")}
            className={cn(
              "flex-1 py-2.5 rounded-xl text-sm font-semibold transition-colors",
              tab === "discover" ? "bg-suq-yellow text-suq-green" : "text-suq-yellow/70"
            )}
          >
            Discover
          </button>
        </div>

        <CreatePostBox onPosted={load} />

        {loading ? (
          <div className="space-y-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="suq-card h-48 animate-pulse border border-suq-green/10 dark:border-suq-green/40" />
            ))}
          </div>
        ) : Array.isArray(posts) && posts.length === 0 ? (
          <div className="suq-card p-12 text-center">
            <p className="suq-muted-text">No posts yet. Be the first to share something!</p>
          </div>
        ) : (
          <div className="space-y-4">
            {(Array.isArray(posts) ? posts : []).map((post) => (
              <PostCard
                key={post.id}
                post={post}
                onUpdate={load}
                onCommentClick={setCommentPostId}
              />
            ))}
          </div>
        )}
      </div>

      {commentPostId && (
        <CommentsPanel postId={commentPostId} onClose={() => setCommentPostId(null)} />
      )}
    </AppShell>
  );
}
