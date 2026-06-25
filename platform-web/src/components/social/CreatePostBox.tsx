import { useState } from "react";
import { ImagePlus, Send } from "lucide-react";
import { api } from "@/lib/api/client";
import { useAuth } from "@/hooks/useAuth";
import { mediaUrl } from "@/lib/media";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";
import { Link } from "react-router-dom";

interface CreatePostBoxProps {
  onPosted?: () => void;
}

export function CreatePostBox({ onPosted }: CreatePostBoxProps) {
  const { user, isAuthenticated } = useAuth();
  const [content, setContent] = useState("");
  const [images, setImages] = useState<File[]>([]);
  const [posting, setPosting] = useState(false);

  if (!isAuthenticated) {
    return (
      <div className="suq-card p-4 text-center">
        <p className="text-suq-muted dark:text-suq-muted text-sm mb-3">Sign in to share with your network</p>
        <Link to="/login">
          <Button className="suq-btn-primary hover:opacity-90">Sign in</Button>
        </Link>
      </div>
    );
  }

  const handleSubmit = async () => {
    if (!content.trim() && images.length === 0) return;
    setPosting(true);
    try {
      await api.createPost(content.trim(), images.length ? images : undefined);
      setContent("");
      setImages([]);
      toast.success("Post published!");
      onPosted?.();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to post");
    } finally {
      setPosting(false);
    }
  };

  return (
    <div className="suq-card border-2 p-4 shadow-sm">
      <div className="flex gap-3">
        <img src={mediaUrl(user?.profile_pics)} alt="" className="h-10 w-10 rounded-full object-cover border-2 border-suq-green/20 dark:border-suq-green/40" />
        <Textarea
          placeholder="What's on your mind?"
          value={content}
          onChange={(e) => setContent(e.target.value)}
          className="min-h-[80px] suq-input focus-visible:ring-suq-green resize-none"
        />
      </div>
      {images.length > 0 && (
        <div className="mt-3 flex gap-2 flex-wrap">
          {images.map((f, i) => (
            <div key={i} className="relative">
              <img src={URL.createObjectURL(f)} alt="" className="h-20 w-20 rounded-lg object-cover" />
              <button
                type="button"
                className="absolute -top-1 -right-1 bg-red-500 text-white rounded-full w-5 h-5 text-xs"
                onClick={() => setImages((prev) => prev.filter((_, j) => j !== i))}
              >
                ×
              </button>
            </div>
          ))}
        </div>
      )}
      <div className="mt-3 flex items-center justify-between">
        <label className="flex items-center gap-2 text-sm text-suq-foreground cursor-pointer hover:text-suq-foreground/80 px-3 py-2 rounded-lg hover:bg-suq-yellow/20">
          <ImagePlus className="h-5 w-5" />
          Photo
          <input
            type="file"
            accept="image/*"
            multiple
            className="hidden"
            onChange={(e) => setImages(Array.from(e.target.files || []))}
          />
        </label>
        <Button
          onClick={handleSubmit}
          disabled={posting || (!content.trim() && images.length === 0)}
          className="suq-btn-primary hover:opacity-90 gap-2"
        >
          <Send className="h-4 w-4" />
          {posting ? "Posting…" : "Post"}
        </Button>
      </div>
    </div>
  );
}
