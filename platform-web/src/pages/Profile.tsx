import { useEffect, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { MessageCircle, UserPlus, UserMinus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PostCard } from "@/components/social/PostCard";
import { api } from "@/lib/api/client";
import { useAuth } from "@/hooks/useAuth";
import { mediaUrl } from "@/lib/media";
import type { Post, UserProfile } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function ProfilePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user: me, isAuthenticated } = useAuth();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [posts, setPosts] = useState<Post[]>([]);
  const [loading, setLoading] = useState(true);

  const userId = id === "me" ? me?.id : Number(id);

  useEffect(() => {
    if (id === "me" && me?.id) {
      navigate(`/profile/${me.id}`, { replace: true });
    }
  }, [id, me, navigate]);

  useEffect(() => {
    if (!userId || Number.isNaN(userId)) return;
    Promise.all([api.getProfile(userId), api.getUserPosts(userId)])
      .then(([p, postsData]) => {
        setProfile(p);
        setPosts(postsData);
      })
      .catch(() => toast.error("Failed to load profile"))
      .finally(() => setLoading(false));
  }, [userId]);

  const handleFollow = async () => {
    if (!profile) return;
    try {
      if (profile.is_following || profile.is_friend) {
        await api.unfriend(profile.id);
        toast.success("Unfollowed");
      } else {
        await api.follow(profile.id);
        toast.success("Following!");
      }
      setProfile(await api.getProfile(profile.id));
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Action failed");
    }
  };

  const startChat = async () => {
    if (!profile) return;
    try {
      const conv = await api.startConversation(profile.id);
      navigate(`/messages?c=${conv.id}`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not start chat");
    }
  };

  if (loading || !profile) {
    return (
      <AppShell>
        <div className="suq-card h-64 animate-pulse" />
      </AppShell>
    );
  }

  const isOwn = me?.id === profile.id;
  const name = `${profile.first_name || ""} ${profile.last_name || ""}`.trim() || profile.username;

  return (
    <AppShell>
      <div className="space-y-4">
        <div className="suq-card overflow-hidden">
          <div className="h-24 bg-gradient-to-r from-suq-green to-suq-brown" />
          <div className="px-4 pb-4 -mt-12">
            <img
              src={mediaUrl(profile.profile_pics)}
              alt=""
              className="h-24 w-24 rounded-full border-4 border-white object-cover shadow-md"
            />
            <div className="mt-3 flex flex-wrap items-start justify-between gap-3">
              <div>
                <h1 className="text-xl font-bold text-suq-foreground">{name}</h1>
                <p className="suq-muted-text">@{profile.username}</p>
                {profile.bio && <p className="text-sm text-suq-foreground/80 mt-2">{profile.bio}</p>}
                {(profile.city || profile.state) && (
                  <p className="text-xs suq-muted-text mt-1">
                    {[profile.city, profile.state, profile.country].filter(Boolean).join(", ")}
                  </p>
                )}
              </div>
              {!isOwn && isAuthenticated && (
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={handleFollow}
                    className="border-suq-green text-suq-foreground"
                  >
                    {profile.is_following || profile.is_friend ? (
                      <>
                        <UserMinus className="h-4 w-4 mr-1" /> Unfollow
                      </>
                    ) : (
                      <>
                        <UserPlus className="h-4 w-4 mr-1" /> Follow
                      </>
                    )}
                  </Button>
                  <Button size="sm" onClick={startChat} className="suq-btn-primary">
                    <MessageCircle className="h-4 w-4 mr-1" /> Message
                  </Button>
                </div>
              )}
              {isOwn && (
                <Link to="/settings">
                  <Button variant="outline" size="sm" className="border-suq-green text-suq-foreground">
                    Edit profile
                  </Button>
                </Link>
              )}
            </div>
            <div className="flex gap-6 mt-4 text-sm">
              <span>
                <strong className="text-suq-foreground">{profile.posts_count ?? posts.length}</strong>{" "}
                <span className="suq-muted-text">posts</span>
              </span>
              <span>
                <strong className="text-suq-foreground">{profile.followers_count ?? 0}</strong>{" "}
                <span className="suq-muted-text">followers</span>
              </span>
              <span>
                <strong className="text-suq-foreground">{profile.following_count ?? 0}</strong>{" "}
                <span className="suq-muted-text">following</span>
              </span>
            </div>
          </div>
        </div>

        <h2 className="font-semibold text-suq-foreground px-1">Posts</h2>
        {posts.length === 0 ? (
          <p className="text-center suq-muted-text py-8 suq-card">
            No posts yet
          </p>
        ) : (
          <div className="space-y-4">
            {posts.map((post) => (
              <PostCard key={post.id} post={post} />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
