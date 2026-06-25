import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { LocationPicker, type LocationValue } from "@/components/LocationPicker";
import { useAuth } from "@/hooks/useAuth";
import { useSkills } from "@/hooks/useExperts";
import { generateUsernameSuggestions, passwordMeetsRules } from "@/lib/authErrors";
import { Camera, Loader2, User, Wrench } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const STEP_LABELS = ["Role", "Account", "Security", "Profile"];

const Register = () => {
  const [step, setStep] = useState(1);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [phone, setPhone] = useState("");
  const [location, setLocation] = useState<LocationValue>({
    country: "",
    countryCode: "",
    state: "",
    stateCode: "",
    city: "",
  });
  const [profilePic, setProfilePic] = useState<File | null>(null);
  const [profilePreview, setProfilePreview] = useState<string | null>(null);
  const [userType, setUserType] = useState<"client" | "expert">("client");
  const [skillId, setSkillId] = useState("");
  const [loading, setLoading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { signUp } = useAuth();
  const { data: skills = [] } = useSkills();
  const navigate = useNavigate();

  const usernameSuggestions = useMemo(
    () => generateUsernameSuggestions(firstName, lastName),
    [firstName, lastName],
  );

  useEffect(() => {
    if (!profilePic) {
      setProfilePreview(null);
      return;
    }
    const url = URL.createObjectURL(profilePic);
    setProfilePreview(url);
    return () => URL.revokeObjectURL(url);
  }, [profilePic]);

  const validateStep = (s: number): boolean => {
    if (s === 1) {
      if (userType === "expert" && !skillId) {
        toast.error("Please select your profession");
        return false;
      }
      return true;
    }
    if (s === 2) {
      if (!firstName.trim() || !lastName.trim()) {
        toast.error("First and last name are required");
        return false;
      }
      if (!username.trim() || username.trim().length < 3) {
        toast.error("Username must be at least 3 characters");
        return false;
      }
      if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
        toast.error("Enter a valid email address");
        return false;
      }
      return true;
    }
    if (s === 3) {
      const pw = passwordMeetsRules(password);
      if (!pw.ok) {
        toast.error(pw.message || "Password does not meet requirements");
        return false;
      }
      if (password !== confirmPassword) {
        toast.error("Passwords do not match");
        return false;
      }
      return true;
    }
    if (s === 4) {
      if (!location.country.trim() || !location.city.trim() || !location.state.trim()) {
        toast.error("Country, state, and city are required");
        return false;
      }
      return true;
    }
    return true;
  };

  const nextStep = () => {
    if (validateStep(step)) setStep((s) => Math.min(4, s + 1));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validateStep(4)) return;

    setLoading(true);
    try {
      const { message } = await signUp({
        username: username.trim(),
        email: email.trim(),
        password,
        firstName: firstName.trim(),
        lastName: lastName.trim(),
        phoneNumber: phone.trim(),
        city: location.city.trim(),
        state: location.state.trim(),
        country: location.country.trim(),
        profilePic,
        userType,
        skillId: userType === "expert" ? skillId : undefined,
      });
      toast.success(message);
      navigate("/login", { state: { registered: true, email } });
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to create account");
    } finally {
      setLoading(false);
    }
  };

  const onProfilePicChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      toast.error("Please choose an image file");
      return;
    }
    setProfilePic(file);
  };

  const initials = `${firstName.charAt(0)}${lastName.charAt(0)}`.toUpperCase() || "?";

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header />

      <main className="flex-1 flex items-center justify-center py-12 px-4">
        <Card className="w-full max-w-lg">
          <CardHeader className="text-center pb-2">
            <CardTitle className="text-2xl">Create SuqSphere Account</CardTitle>
            <CardDescription>
              Same sign-up as the mobile app and suqsphere.com — one account everywhere
            </CardDescription>
          </CardHeader>

          <div className="flex justify-center gap-2 px-6 pb-4">
            {STEP_LABELS.map((label, i) => {
              const n = i + 1;
              const active = step === n;
              const done = step > n;
              return (
                <div key={label} className="flex flex-col items-center gap-1 flex-1 max-w-[72px]">
                  <div
                    className={cn(
                      "h-8 w-8 rounded-full flex items-center justify-center text-xs font-bold border-2",
                      done && "bg-primary border-primary text-primary-foreground",
                      active && !done && "border-primary text-primary",
                      !active && !done && "border-muted text-muted-foreground",
                    )}
                  >
                    {done ? "✓" : n}
                  </div>
                  <span className={cn("text-[10px] text-center", active ? "font-semibold" : "text-muted-foreground")}>
                    {label}
                  </span>
                </div>
              );
            })}
          </div>

          <form onSubmit={handleSubmit}>
            <CardContent className="space-y-4">
              {step === 1 && (
                <>
                  <Label>I want to use Artisans to...</Label>
                  <RadioGroup
                    value={userType}
                    onValueChange={(v) => setUserType(v as "client" | "expert")}
                    className="grid grid-cols-2 gap-3"
                  >
                    <Label
                      htmlFor="client"
                      className={cn(
                        "flex flex-col items-center rounded-lg border-2 p-4 cursor-pointer",
                        userType === "client" ? "border-primary bg-primary/5" : "border-muted",
                      )}
                    >
                      <RadioGroupItem value="client" id="client" className="sr-only" />
                      <User className="h-7 w-7 text-primary mb-2" />
                      <span className="font-semibold text-sm">Find experts</span>
                    </Label>
                    <Label
                      htmlFor="expert"
                      className={cn(
                        "flex flex-col items-center rounded-lg border-2 p-4 cursor-pointer",
                        userType === "expert" ? "border-primary bg-primary/5" : "border-muted",
                      )}
                    >
                      <RadioGroupItem value="expert" id="expert" className="sr-only" />
                      <Wrench className="h-7 w-7 text-primary mb-2" />
                      <span className="font-semibold text-sm">Offer services</span>
                    </Label>
                  </RadioGroup>
                  {userType === "expert" && (
                    <div className="space-y-2">
                      <Label>Your profession</Label>
                      <Select value={skillId} onValueChange={setSkillId}>
                        <SelectTrigger><SelectValue placeholder="Select skill" /></SelectTrigger>
                        <SelectContent>
                          {skills.map((s) => (
                            <SelectItem key={s.id} value={String(s.id)}>{s.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                  )}
                  <Button type="button" className="w-full" onClick={nextStep}>Continue</Button>
                </>
              )}

              {step === 2 && (
                <>
                  <p className="text-sm font-medium text-muted-foreground">Account basics</p>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-2">
                      <Label htmlFor="firstName">First name *</Label>
                      <Input id="firstName" value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="lastName">Last name *</Label>
                      <Input id="lastName" value={lastName} onChange={(e) => setLastName(e.target.value)} required />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="username">Username *</Label>
                    <Input
                      id="username"
                      autoComplete="username"
                      value={username}
                      onChange={(e) => setUsername(e.target.value.replace(/\s/g, ""))}
                      required
                    />
                    {usernameSuggestions.length > 0 && !username && (
                      <div className="flex flex-wrap gap-2">
                        <span className="text-xs text-muted-foreground w-full">Suggestions:</span>
                        {usernameSuggestions.map((s) => (
                          <button
                            key={s}
                            type="button"
                            className="text-xs rounded-full border px-2.5 py-1 hover:bg-muted"
                            onClick={() => setUsername(s)}
                          >
                            {s}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="email">Email *</Label>
                    <Input
                      id="email"
                      type="email"
                      autoComplete="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                    />
                  </div>
                  <div className="flex gap-3">
                    <Button type="button" variant="outline" className="flex-1" onClick={() => setStep(1)}>Back</Button>
                    <Button type="button" className="flex-1" onClick={nextStep}>Continue</Button>
                  </div>
                </>
              )}

              {step === 3 && (
                <>
                  <p className="text-sm font-medium text-muted-foreground">Security</p>
                  <div className="space-y-2">
                    <Label htmlFor="password">Password *</Label>
                    <Input
                      id="password"
                      type="password"
                      autoComplete="new-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="confirmPassword">Confirm password *</Label>
                    <Input
                      id="confirmPassword"
                      type="password"
                      autoComplete="new-password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      required
                    />
                  </div>
                  <ul className="text-xs text-muted-foreground space-y-1">
                    <li className={password.length >= 8 ? "text-primary" : ""}>• At least 8 characters</li>
                    <li className={/[A-Z]/.test(password) ? "text-primary" : ""}>• One uppercase letter</li>
                    <li className={/[a-z]/.test(password) ? "text-primary" : ""}>• One lowercase letter</li>
                    <li className={/\d/.test(password) ? "text-primary" : ""}>• One number</li>
                  </ul>
                  <div className="flex gap-3">
                    <Button type="button" variant="outline" className="flex-1" onClick={() => setStep(2)}>Back</Button>
                    <Button type="button" className="flex-1" onClick={nextStep}>Continue</Button>
                  </div>
                </>
              )}

              {step === 4 && (
                <>
                  <p className="text-sm font-medium text-muted-foreground">Personal information</p>
                  <div className="flex flex-col items-center gap-2">
                    <button
                      type="button"
                      className="relative"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      <Avatar className="h-20 w-20">
                        <AvatarImage src={profilePreview || undefined} />
                        <AvatarFallback className="text-lg">{initials}</AvatarFallback>
                      </Avatar>
                      <span className="absolute bottom-0 right-0 h-7 w-7 rounded-full bg-primary text-primary-foreground flex items-center justify-center">
                        <Camera className="h-3.5 w-3.5" />
                      </span>
                    </button>
                    <Label className="text-sm text-muted-foreground">Profile picture (optional)</Label>
                    <input ref={fileInputRef} type="file" accept="image/*" className="hidden" onChange={onProfilePicChange} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="phone">Phone (optional)</Label>
                    <Input id="phone" type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+234..." />
                  </div>
                  <div className="space-y-2">
                    <Label>Location *</Label>
                    <LocationPicker value={location} onChange={setLocation} showHint={false} autoDefaultCountry={false} />
                  </div>
                  <div className="flex gap-3">
                    <Button type="button" variant="outline" className="flex-1" onClick={() => setStep(3)}>Back</Button>
                    <Button type="submit" className="flex-1" disabled={loading}>
                      {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                      Create account
                    </Button>
                  </div>
                </>
              )}
            </CardContent>

            <CardFooter className="flex flex-col gap-2 pt-0">
              <p className="text-sm text-muted-foreground text-center">
                Already have an account?{" "}
                <Link to="/login" className="text-primary hover:underline">Sign in</Link>
              </p>
              <p className="text-xs text-muted-foreground text-center">
                Or register on{" "}
                <a href="https://suqsphere.com/register" className="text-primary hover:underline" target="_blank" rel="noreferrer">
                  suqsphere.com
                </a>
              </p>
            </CardFooter>
          </form>
        </Card>
      </main>

      <Footer />
    </div>
  );
};

export default Register;
