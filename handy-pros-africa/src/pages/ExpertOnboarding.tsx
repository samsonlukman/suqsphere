import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { supabase } from "@/integrations/supabase/client";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";
import { CheckCircle, User, Briefcase, ImageIcon, Clock, ArrowRight, ArrowLeft } from "lucide-react";

const NIGERIAN_STATES = [
  "Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa", "Benue", "Borno",
  "Cross River", "Delta", "Ebonyi", "Edo", "Ekiti", "Enugu", "FCT", "Gombe",
  "Imo", "Jigawa", "Kaduna", "Kano", "Katsina", "Kebbi", "Kogi", "Kwara",
  "Lagos", "Nasarawa", "Niger", "Ogun", "Ondo", "Osun", "Oyo", "Plateau",
  "Rivers", "Sokoto", "Taraba", "Yobe", "Zamfara"
];

interface OnboardingData {
  phone: string;
  bio: string;
  state: string;
  city: string;
  area: string;
  yearsExperience: number;
  hourlyRate: number;
}

export default function ExpertOnboarding() {
  const navigate = useNavigate();
  const { user, profile, expertProfile, refreshProfile } = useAuth();
  const { toast } = useToast();
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState<OnboardingData>({
    phone: "",
    bio: "",
    state: "",
    city: "",
    area: "",
    yearsExperience: 0,
    hourlyRate: 0,
  });

  useEffect(() => {
    // If expert already has completed onboarding, redirect to dashboard
    if (expertProfile?.bio && profile?.state) {
      navigate("/dashboard");
    }
  }, [expertProfile, profile, navigate]);

  const totalSteps = 3;

  const updateField = (field: keyof OnboardingData, value: string | number) => {
    setData((prev) => ({ ...prev, [field]: value }));
  };

  const handleNext = () => {
    if (step < totalSteps) {
      setStep(step + 1);
    }
  };

  const handleBack = () => {
    if (step > 1) {
      setStep(step - 1);
    }
  };

  const handleComplete = async () => {
    if (!user) return;

    setLoading(true);
    try {
      // Update profile with phone
      const { error: profileError } = await supabase
        .from("profiles")
        .update({ 
          phone: data.phone,
          state: data.state,
          city: data.city,
          area: data.area,
        })
        .eq("id", user.id);

      if (profileError) throw profileError;

      // Update expert profile
      const { error: expertError } = await supabase
        .from("expert_profiles")
        .update({
          bio: data.bio,
          years_experience: data.yearsExperience,
          hourly_rate: data.hourlyRate || null,
        })
        .eq("id", user.id);

      if (expertError) throw expertError;

      await refreshProfile();

      toast({
        title: "Profile Complete!",
        description: "Your expert profile has been set up successfully.",
      });

      navigate("/dashboard");
    } catch (error: any) {
      toast({
        title: "Error",
        description: error.message || "Failed to save profile",
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  };

  const isStep1Valid = data.phone.length >= 10 && data.bio.length >= 20;
  const isStep2Valid = data.state && data.city && data.area;
  const isStep3Valid = data.yearsExperience > 0;

  const canProceed = () => {
    switch (step) {
      case 1:
        return isStep1Valid;
      case 2:
        return isStep2Valid;
      case 3:
        return isStep3Valid;
      default:
        return false;
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-muted/30">
      <Header />
      
      <main className="flex-1 container py-8">
        <div className="max-w-2xl mx-auto">
          {/* Progress */}
          <div className="mb-8">
            <div className="flex items-center justify-between mb-4">
              {[1, 2, 3].map((s) => (
                <div key={s} className="flex items-center">
                  <div
                    className={`h-10 w-10 rounded-full flex items-center justify-center font-semibold transition-colors ${
                      s < step
                        ? "bg-primary text-primary-foreground"
                        : s === step
                        ? "bg-primary text-primary-foreground"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {s < step ? <CheckCircle className="h-5 w-5" /> : s}
                  </div>
                  {s < 3 && (
                    <div
                      className={`h-1 w-20 md:w-32 mx-2 rounded ${
                        s < step ? "bg-primary" : "bg-muted"
                      }`}
                    />
                  )}
                </div>
              ))}
            </div>
            <p className="text-center text-muted-foreground">
              Step {step} of {totalSteps}
            </p>
          </div>

          <Card>
            {step === 1 && (
              <>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <User className="h-5 w-5 text-primary" />
                    <CardTitle>Personal Information</CardTitle>
                  </div>
                  <CardDescription>
                    Tell us about yourself so clients can get to know you better.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="phone">Phone Number *</Label>
                    <Input
                      id="phone"
                      type="tel"
                      placeholder="+234 800 000 0000"
                      value={data.phone}
                      onChange={(e) => updateField("phone", e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="bio">Professional Bio *</Label>
                    <Textarea
                      id="bio"
                      placeholder="Describe your skills, experience, and what makes you stand out..."
                      rows={5}
                      value={data.bio}
                      onChange={(e) => updateField("bio", e.target.value)}
                    />
                    <p className="text-xs text-muted-foreground">
                      Minimum 20 characters. {data.bio.length}/20
                    </p>
                  </div>
                </CardContent>
              </>
            )}

            {step === 2 && (
              <>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Briefcase className="h-5 w-5 text-primary" />
                    <CardTitle>Service Area</CardTitle>
                  </div>
                  <CardDescription>
                    Where do you provide your services?
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="state">State *</Label>
                    <Select
                      value={data.state}
                      onValueChange={(value) => updateField("state", value)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select your state" />
                      </SelectTrigger>
                      <SelectContent>
                        {NIGERIAN_STATES.map((state) => (
                          <SelectItem key={state} value={state}>
                            {state}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="city">City *</Label>
                    <Input
                      id="city"
                      placeholder="e.g., Lagos, Ikeja"
                      value={data.city}
                      onChange={(e) => updateField("city", e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="area">Area/Neighborhood *</Label>
                    <Input
                      id="area"
                      placeholder="e.g., Victoria Island, Lekki"
                      value={data.area}
                      onChange={(e) => updateField("area", e.target.value)}
                    />
                  </div>
                </CardContent>
              </>
            )}

            {step === 3 && (
              <>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Clock className="h-5 w-5 text-primary" />
                    <CardTitle>Experience & Rates</CardTitle>
                  </div>
                  <CardDescription>
                    Help clients understand your experience level and pricing.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="experience">Years of Experience *</Label>
                    <Input
                      id="experience"
                      type="number"
                      min={0}
                      max={50}
                      placeholder="e.g., 5"
                      value={data.yearsExperience || ""}
                      onChange={(e) =>
                        updateField("yearsExperience", parseInt(e.target.value) || 0)
                      }
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="rate">Hourly Rate (₦) - Optional</Label>
                    <Input
                      id="rate"
                      type="number"
                      min={0}
                      placeholder="e.g., 5000"
                      value={data.hourlyRate || ""}
                      onChange={(e) =>
                        updateField("hourlyRate", parseInt(e.target.value) || 0)
                      }
                    />
                    <p className="text-xs text-muted-foreground">
                      Leave empty if you prefer to quote per job.
                    </p>
                  </div>
                </CardContent>
              </>
            )}

            <div className="p-6 pt-0 flex justify-between">
              <Button
                variant="outline"
                onClick={handleBack}
                disabled={step === 1}
              >
                <ArrowLeft className="h-4 w-4 mr-2" />
                Back
              </Button>
              
              {step < totalSteps ? (
                <Button onClick={handleNext} disabled={!canProceed()}>
                  Next
                  <ArrowRight className="h-4 w-4 ml-2" />
                </Button>
              ) : (
                <Button onClick={handleComplete} disabled={!canProceed() || loading}>
                  {loading ? "Saving..." : "Complete Setup"}
                  <CheckCircle className="h-4 w-4 ml-2" />
                </Button>
              )}
            </div>
          </Card>
        </div>
      </main>

      <Footer />
    </div>
  );
}
