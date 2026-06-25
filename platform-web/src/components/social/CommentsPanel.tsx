import { useEffect, useState } from "react";
import { X, Send } from "lucide-react";
import { api } from "@/lib/api/client";
import { mediaUrl, formatRelativeTime } from "@/lib/media";
import type { Comment } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";

interface CommentsPanelProps {
  postId: number;
  onClose: () => void;
}

export function CommentsPanel({ postId, onClose }: CommentsPanelProps) {
  const [comments, setComments] = useState<Comment[]>([]);
  const [loading, setLoading] = useState(true);
  const [content, setContent] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      setComments(await api.getComments(postId));
    } catch {
      toast.error("Failed to load comments");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [postId]);

  const submit = async () => {
    if (!content.trim()) return;
    setSubmitting(true);
    try {
      await api.addComment(postId, content.trim());
      setContent("");
      await load();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to comment");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-end sm:items-center justify-center bg-black/50 p-0 sm:p-4">
      <div className="bg-suq-surface w-full sm:max-w-lg sm:rounded-2xl max-h-[85vh] flex flex-col shadow-xl border border-suq-green/20 dark:border-suq-green/50">
        <div className="flex items-center justify-between p-4 border-b border-suq-green/10 dark:border-suq-green/40">
          <h3 className="font-semibold text-suq-foreground">Comments</h3>
          <button onClick={onClose} className="p-2 hover:bg-suq-green/5 rounded-lg">
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {loading ? (
            <p className="text-center suq-muted-text py-8">Loading…</p>
          ) : comments.length === 0 ? (
            <p className="text-center suq-muted-text py-8">No comments yet. Be the first!</p>
          ) : (
            comments.map((c) => (
              <div key={c.id} className="flex gap-3">
                <img src={mediaUrl(c.author?.profile_pics)} alt="" className="h-8 w-8 rounded-full object-cover shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-suq-foreground">
                    {c.author?.first_name || c.author?.username}
                    <span className="suq-muted-text font-normal ml-2">{formatRelativeTime(c.timestamp)}</span>
                  </p>
                  <p className="text-sm text-suq-body mt-0.5">{c.content}</p>
                </div>
              </div>
            ))
          )}
        </div>
        <div className="p-4 border-t border-suq-green/10 dark:border-suq-green/40 flex gap-2">
          <Textarea
            placeholder="Write a comment…"
            value={content}
            onChange={(e) => setContent(e.target.value)}
            className="min-h-[44px] max-h-24 resize-none"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
          />
          <Button onClick={submit} disabled={submitting} className="suq-btn-primary shrink-0">
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
