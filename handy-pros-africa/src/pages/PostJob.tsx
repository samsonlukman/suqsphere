import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Calendar } from "@/components/ui/calendar";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { LocationPicker, type LocationValue } from "@/components/LocationPicker";
import { useAuth } from "@/hooks/useAuth";
import { useNigeriaServiceGate } from "@/hooks/useNigeriaServiceGate";
import { useSkills } from "@/hooks/useExperts";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { toast } from "sonner";
import { ChevronLeft, CalendarIcon, Loader2, Shield } from "lucide-react";
import { format } from "date-fns";
import { cn } from "@/lib/utils";
import { nigerianStateOptions } from "@/lib/constants";

const timeSlots = [
  "08:00", "09:00", "10:00", "11:00", "12:00",
  "13:00", "14:00", "15:00", "16:00", "17:00", "18:00",
];

const PostJob = () => {
  const { user, profile } = useAuth();
  const { blockIfNeeded, message: nigeriaMessage, allowed: nigeriaAllowed } = useNigeriaServiceGate();
  const navigate = useNavigate();
  const { data: skills = [] } = useSkills();
  const [loading, setLoading] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [skillId, setSkillId] = useState("");
  const [date, setDate] = useState<Date | undefined>();
  const [time, setTime] = useState("10:00");
  const [location, setLocation] = useState<LocationValue>({
    country: profile?.country || "Nigeria",
    countryCode: "NG",
    state: profile?.state || "Lagos",
    stateCode: "LAGOS",
    city: profile?.city || "",
  });
  const [area, setArea] = useState(profile?.area || "");
  const [address, setAddress] = useState("");

  useEffect(() => {
    if (profile?.state && !location.stateCode) {
      const match = nigerianStateOptions.find((s) => s.name === profile.state);
      if (match) {
        setLocation((prev) => ({ ...prev, state: match.name, stateCode: match.code, city: profile.city || prev.city }));
      }
    }
  }, [profile, location.stateCode]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!user) {
      toast.error("Please log in to post a job");
      navigate("/login");
      return;
    }

    if (blockIfNeeded()) return;

    if (!title.trim() || !description.trim() || !skillId) {
      toast.error("Title, description, and skill are required");
      return;
    }

    setLoading(true);
    try {
      const job = await suqsphereApi.postOpenJob({
        skill_id: Number(skillId),
        title: title.trim(),
        description: description.trim(),
        scheduled_date: date ? format(date, "yyyy-MM-dd") : undefined,
        scheduled_time: time ? `${time}:00` : undefined,
        state: location.state,
        city: location.city || location.state,
        area,
        address,
        policy_accepted: true,
      });

      toast.success("Job posted — experts can now send proposals");
      navigate(`/jobs/${job.id}`);
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to post job");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8 max-w-2xl">
        <Button variant="ghost" className="mb-6" asChild>
          <Link to="/jobs/open">
            <ChevronLeft className="h-4 w-4 mr-1" />
            Back to Jobs
          </Link>
        </Button>

        <Card>
          <CardHeader>
            <CardTitle>Post a job</CardTitle>
            <p className="text-sm text-muted-foreground">
              No price needed — experts will send proposals with milestones. Chat before accepting one.
            </p>
          </CardHeader>
          <CardContent>
            {!nigeriaAllowed && (
              <div className="mb-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
                {nigeriaMessage}
              </div>
            )}
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label>Skill *</Label>
                <Select value={skillId} onValueChange={setSkillId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select skill" />
                  </SelectTrigger>
                  <SelectContent>
                    {skills.map((s) => (
                      <SelectItem key={s.id} value={String(s.id)}>{s.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="title">Job title *</Label>
                <Input
                  id="title"
                  placeholder="What do you need done?"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="description">Description *</Label>
                <Textarea
                  id="description"
                  placeholder="Describe the job in detail..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={5}
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Preferred date</Label>
                  <Popover>
                    <PopoverTrigger asChild>
                      <Button
                        type="button"
                        variant="outline"
                        className={cn("w-full justify-start text-left font-normal", !date && "text-muted-foreground")}
                      >
                        <CalendarIcon className="mr-2 h-4 w-4" />
                        {date ? format(date, "PPP") : "Pick a date"}
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-0" align="start">
                      <Calendar
                        mode="single"
                        selected={date}
                        onSelect={setDate}
                        disabled={(d) => d < new Date()}
                        initialFocus
                      />
                    </PopoverContent>
                  </Popover>
                </div>

                <div className="space-y-2">
                  <Label>Preferred time</Label>
                  <Select value={time} onValueChange={setTime}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select time" />
                    </SelectTrigger>
                    <SelectContent>
                      {timeSlots.map((slot) => (
                        <SelectItem key={slot} value={slot}>{slot}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className="space-y-4">
                <Label>Location</Label>
                <LocationPicker value={location} onChange={setLocation} defaultCountryCode="NG" />
                <Input
                  placeholder="Area / neighbourhood (e.g. Lekki)"
                  value={area}
                  onChange={(e) => setArea(e.target.value)}
                />
                <Input
                  placeholder="Full address (optional)"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                />
              </div>

              <div className="flex items-start gap-2 p-3 bg-primary/5 rounded-lg border border-primary/20">
                <Shield className="h-4 w-4 text-primary mt-0.5 flex-shrink-0" />
                <p className="text-xs text-muted-foreground">
                  Only pay through SuqSphere after accepting a proposal. Chat with experts before you decide.
                </p>
              </div>

              <Button type="submit" className="w-full" disabled={loading || !nigeriaAllowed}>
                {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Post job
              </Button>
            </form>
          </CardContent>
        </Card>
      </main>

      <Footer />
    </div>
  );
};

export default PostJob;
