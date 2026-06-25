import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { LocationPicker, type LocationValue } from "@/components/LocationPicker";
import { WorkPortfolioSection } from "@/components/WorkPortfolioSection";
import { useAuth } from "@/hooks/useAuth";
import { useNigeriaServiceGate } from "@/hooks/useNigeriaServiceGate";
import { useSkills } from "@/hooks/useExperts";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { toast } from "sonner";
import { Loader2, Save } from "lucide-react";
import { cn } from "@/lib/utils";

const CustomerProfile = () => {
  const { user, profile, refreshProfile } = useAuth();
  const { blockIfNeeded, allowed: nigeriaAllowed, message: nigeriaMessage } = useNigeriaServiceGate();
  const qc = useQueryClient();
  const { data: skills = [] } = useSkills();
  const { data: artisanProfile, isLoading } = useQuery({
    queryKey: ['artisanProfile'],
    queryFn: () => suqsphereApi.getArtisanProfile(),
    enabled: !!user,
  });

  const [saving, setSaving] = useState(false);
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [skillsDescription, setSkillsDescription] = useState("");
  const [skillIds, setSkillIds] = useState<number[]>([]);
  const [location, setLocation] = useState<LocationValue>({
    country: "",
    countryCode: "",
    state: "",
    stateCode: "",
    city: "",
  });

  useEffect(() => {
    if (artisanProfile) {
      setEmail(artisanProfile.email || profile?.email || "");
      setPhone(artisanProfile.phone || profile?.phone || "");
      setSkillsDescription(artisanProfile.skills_description || "");
      setSkillIds((artisanProfile.skills || []).map((s) => s.id));
      setLocation({
        country: artisanProfile.country || profile?.country || "",
        countryCode: "",
        state: artisanProfile.state || profile?.state || "",
        stateCode: "",
        city: artisanProfile.city || profile?.city || "",
      });
    } else if (profile) {
      setEmail(profile.email || "");
      setPhone(profile.phone || "");
      setLocation({
        country: profile.country || "",
        countryCode: "",
        state: profile.state || "",
        stateCode: "",
        city: profile.city || "",
      });
    }
  }, [artisanProfile, profile]);

  const displayName = profile?.full_name
    || (artisanProfile?.user
      ? [artisanProfile.user.first_name, artisanProfile.user.last_name].filter(Boolean).join(' ')
      : '')
    || user?.username
    || '';
  const username = artisanProfile?.user?.username || user?.username || '';
  const avatarUrl = profile?.avatar_url || artisanProfile?.user?.profile_pics;

  const initials = displayName.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2);

  const toggleSkill = (id: number) => {
    setSkillIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleSave = async () => {
    if (!user) return;
    if (skillIds.length > 0 && blockIfNeeded()) return;
    setSaving(true);
    try {
      await suqsphereApi.updateArtisanProfile({
        country: location.country || profile?.country || 'Nigeria',
        state: location.state,
        city: location.city,
        email,
        phone,
        skills_description: skillsDescription,
        skill_ids: skillIds,
        is_active: true,
      });
      await refreshProfile();
      qc.invalidateQueries({ queryKey: ['artisanProfile'] });
      toast.success("Profile saved");
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header />

      <main className="flex-1 container py-6 pb-24 md:pb-8 max-w-2xl">
        <div className="text-center mb-8">
          <Avatar className="h-20 w-20 mx-auto mb-3">
            <AvatarImage src={avatarUrl || undefined} />
            <AvatarFallback className="text-lg bg-primary/10 text-primary">{initials}</AvatarFallback>
          </Avatar>
          <h1 className="text-xl font-bold">{displayName}</h1>
          {username ? <p className="text-sm text-muted-foreground">@{username}</p> : null}
        </div>

        <Card className="mb-6">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Your location</CardTitle>
          </CardHeader>
          <CardContent>
            <LocationPicker value={location} onChange={setLocation} />
          </CardContent>
        </Card>

        <Card className="mb-6">
          <CardContent className="pt-6 space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <div className="space-y-2">
              <Label htmlFor="phone">Phone</Label>
              <Input id="phone" type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} />
            </div>
          </CardContent>
        </Card>

        <Card className="mb-6">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Skills (select all that apply)</CardTitle>
          </CardHeader>
          <CardContent>
            {!nigeriaAllowed && (
              <div className="mb-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                {nigeriaMessage}
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              {skills.map((s) => {
                const selected = skillIds.includes(Number(s.id));
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => toggleSkill(Number(s.id))}
                    className={cn(
                      "rounded-full px-3 py-1.5 text-sm font-medium border transition-colors",
                      selected ? "bg-primary text-primary-foreground border-primary" : "bg-muted",
                    )}
                  >
                    {s.name}
                  </button>
                );
              })}
            </div>
          </CardContent>
        </Card>

        <Card className="mb-6">
          <CardContent className="pt-6 space-y-2">
            <Label htmlFor="about">About your work</Label>
            <Textarea
              id="about"
              rows={4}
              placeholder="Describe your trade, experience, and what clients can expect..."
              value={skillsDescription}
              onChange={(e) => setSkillsDescription(e.target.value)}
            />
          </CardContent>
        </Card>

        {artisanProfile && (
          <Card className="mb-6">
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Portfolio</CardTitle>
            </CardHeader>
            <CardContent>
              <WorkPortfolioSection />
            </CardContent>
          </Card>
        )}

        <Button className="w-full" onClick={handleSave} disabled={saving}>
          {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Save className="h-4 w-4 mr-2" />}
          Save profile
        </Button>

        {skillIds.length > 0 && user && (
          <p className="text-center text-sm text-muted-foreground mt-4">
            <Link to={`/experts/${user.id}`} className="text-primary underline">View your public expert profile</Link>
          </p>
        )}
      </main>

      <Footer />
    </div>
  );
};

export default CustomerProfile;
