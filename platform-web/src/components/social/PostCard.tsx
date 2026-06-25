import { useState } from "react";
import { Link } from "react-router-dom";
import { Heart, MessageCircle, Share2, MoreHorizontal } from "lucide-react";
import { REACTION_TYPES } from "@/lib/constants";
import { mediaUrl, formatRelativeTime } from "@/lib/media";
import type { Post } from "@/lib/types";
import { api } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

interface PostCardProps {
  post: Post;
  onUpdate?: () => void;
  onCommentClick?: (postId: number) => void;
}

export function PostCard({ post, onUpdate, onCommentClick }: PostCardProps) {
  const [reactions, setReactions] = useState(post.total_reactions ?? 0);
  const [userReaction, setUserReaction] = useState(post.user_reaction);
  const [showReactions, setShowReactions] = useState(false);

  const author = post.author;
  const name = author ? `${author.first_name || ""} ${author.last_name || ""}`.trim() || author.username : "User";

  const handleReaction = async (type: string) => {
    try {
      const res = await api.toggleReaction(post.id, type);
      setReactions(res.total_reactions);
      setUserReaction(res.has_reacted ? type : null);
      setShowReactions(false);
      onUpdate?.();
    } catch {
      toast.error("Sign in to react");
    }
  };

  return (
    <article className="suq-card shadow-sm overflow-hidden">
      <div className="flex items-center gap-3 p-4 pb-2">
        <Link to={author ? `/profile/${author.id}` : "#"}>
          <img
            src={mediaUrl(author?.profile_pics)}
            alt=""
            className="h-11 w-11 rounded-full object-cover border-2 border-suq-green/20 dark:border-suq-green/40"
          />
        </Link>
        <div className="flex-1 min-w-0">
          <Link to={author ? `/profile/${author.id}` : "#"} className="font-semibold text-suq-foreground hover:underline">
            {name}
          </Link>
          <p className="text-xs suq-muted-text">
            @{author?.username} · {formatRelativeTime(post.timestamp)}
          </p>
        </div>
        <button className="p-2 suq-muted-text hover:text-suq-foreground">
          <MoreHorizontal className="h-5 w-5" />
        </button>
      </div>

      {post.postContent && (
        <div className="px-4 pb-3">
          <p className="text-suq-body whitespace-pre-wrap leading-relaxed">{post.postContent}</p>
        </div>
      )}

      {post.images && post.images.length > 0 && (
        <div className={cn("grid gap-0.5", post.images.length > 1 ? "grid-cols-2" : "grid-cols-1")}>
          {post.images.slice(0, 4).map((img) => (
            <img
              key={img.id}
              src={mediaUrl(img.post_image)}
              alt=""
              className="w-full object-cover max-h-96"
            />
          ))}
        </div>
      )}

      {post.market_listing && (
        <Link
          to={`/market/product/${post.market_listing.id}`}
          className="mx-4 mb-3 flex gap-3 rounded-xl border border-suq-green/15 dark:border-suq-green/40 p-3 hover:bg-suq-yellow/10 transition-colors"
        >
          {post.market_listing.images?.[0] && (
            <img
              src={mediaUrl(post.market_listing.images[0].image)}
              alt=""
              className="h-16 w-16 rounded-lg object-cover"
            />
          )}
          <div>
            <p className="font-medium text-suq-foreground text-sm">{post.market_listing.title}</p>
            <p className="text-xs suq-muted-text">View on Market →</p>
          </div>
        </Link>
      )}

      <div className="px-4 py-2 flex items-center justify-between text-xs suq-muted-text border-t border-suq-green/5">
        <span>{reactions} reactions</span>
        <span>{post.total_comments ?? 0} comments</span>
      </div>

      <div className="px-2 pb-2 flex items-center border-t border-suq-green/5 relative">
        <div className="relative flex-1">
          <button
            onClick={() => setShowReactions((v) => !v)}
            className={cn(
              "w-full flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-medium transition-colors",
              userReaction ? "text-suq-foreground bg-suq-yellow/30" : "text-suq-muted dark:text-suq-muted hover:bg-suq-green/5"
            )}
          >
            <Heart className={cn("h-4 w-4", userReaction && "fill-current")} />
            {userReaction ? REACTION_TYPES.find((r) => r.key === userReaction)?.label ?? "Liked" : "React"}
          </button>
          {showReactions && (
            <div className="absolute bottom-full left-0 mb-1 flex gap-1 bg-suq-surface rounded-full shadow-lg border border-suq-green/20 px-2 py-1 z-10">
              {REACTION_TYPES.map((r) => (
                <button
                  key={r.key}
                  onClick={() => handleReaction(r.key)}
                  className="text-xl hover:scale-125 transition-transform p-1"
                  title={r.label}
                >
                  {r.emoji}
                </button>
              ))}
            </div>
          )}
        </div>
        <button
          onClick={() => onCommentClick?.(post.id)}
          className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-medium text-suq-muted dark:text-suq-muted hover:bg-suq-green/5"
        >
          <MessageCircle className="h-4 w-4" />
          Comment
        </button>
        <button className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-medium text-suq-muted dark:text-suq-muted hover:bg-suq-green/5">
          <Share2 className="h-4 w-4" />
          Share
        </button>
      </div>
    </article>
  );
}
