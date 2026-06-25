import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { PostCard } from "@/components/social/PostCard";
import { CommentsPanel } from "@/components/social/CommentsPanel";
import { api } from "@/lib/api/client";
import type { Post } from "@/lib/types";

export default function PostDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [post, setPost] = useState<Post | null>(null);
  const [loading, setLoading] = useState(true);
  const [showComments, setShowComments] = useState(true);

  useEffect(() => {
    if (!id) return;
    api
      .getPost(Number(id))
      .then(setPost)
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return (
      <AppShell>
        <div className="suq-card h-64 animate-pulse" />
      </AppShell>
    );
  }

  if (!post) {
    return (
      <AppShell>
        <div className="text-center py-12">
          <p className="suq-muted-text">Post not found</p>
          <Link to="/" className="text-suq-foreground underline mt-2 inline-block">
            Back to feed
          </Link>
        </div>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <PostCard post={post} onCommentClick={() => setShowComments(true)} />
      {showComments && id && <CommentsPanel postId={Number(id)} onClose={() => setShowComments(false)} />}
    </AppShell>
  );
}
