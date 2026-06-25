import { useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth, useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { mediaUrl } from "@/lib/media";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";

export default function SettingsPage() {
  const { user, signOut, refreshUser } = useAuth();
  const [bio, setBio] = useState(user?.bio || "");
  const [city, setCity] = useState(user?.city || "");
  const [state, setState] = useState(user?.state || "");
  const [phone, setPhone] = useState(user?.phone_number || "");
  const [avatar, setAvatar] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);

  const save = async () => {
    setSaving(true);
    try {
      const fd = new FormData();
      fd.append("bio", bio);
      fd.append("city", city);
      fd.append("state", state);
      fd.append("phone_number", phone);
      if (avatar) fd.append("profile_pics", avatar);
      await api.editProfile(fd);
      await refreshUser();
      toast.success("Profile updated");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Update failed");
    } finally {
      setSaving(false);
    }
  };

  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">Settings</h1>
        <div className="space-y-4">
          <div className="suq-card p-6 space-y-4">
            <h2 className="font-semibold text-suq-foreground">Profile</h2>
            <div className="flex items-center gap-4">
              <img
                src={mediaUrl(user?.profile_pics)}
                alt=""
                className="h-20 w-20 rounded-full object-cover border-2 border-suq-green"
              />
              <div>
                <Label>Profile photo</Label>
                <Input
                  type="file"
                  accept="image/*"
                  onChange={(e) => setAvatar(e.target.files?.[0] || null)}
                  className="mt-1 suq-input"
                />
              </div>
            </div>
            <div>
              <Label>Bio</Label>
              <Textarea value={bio} onChange={(e) => setBio(e.target.value)} className="mt-1 suq-input" />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>City</Label>
                <Input value={city} onChange={(e) => setCity(e.target.value)} className="mt-1 suq-input" />
              </div>
              <div>
                <Label>State</Label>
                <Input value={state} onChange={(e) => setState(e.target.value)} className="mt-1 suq-input" />
              </div>
            </div>
            <div>
              <Label>Phone</Label>
              <Input value={phone} onChange={(e) => setPhone(e.target.value)} className="mt-1 suq-input" />
            </div>
            <Button onClick={save} disabled={saving} className="w-full suq-btn-primary">
              {saving ? "Saving…" : "Save changes"}
            </Button>
            <Button variant="outline" onClick={signOut} className="w-full border-red-400 text-red-500 dark:text-red-400">
              Sign out
            </Button>
          </div>
        </div>
      </AppShell>
    </RequireAuth>
  );
}
