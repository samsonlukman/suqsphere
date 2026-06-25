import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

export default function LoginPage() {
  const { signIn, isAuthenticated, loading } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!loading && isAuthenticated) {
    navigate(params.get("next") || "/");
    return null;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await signIn(username, password);
      navigate(params.get("next") || "/");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex bg-suq-bg relative">
      <div className="hidden lg:flex lg:w-1/2 items-center justify-center p-12 bg-suq-header">
        <div className="max-w-md text-suq-yellow">
          <div className="h-16 w-16 rounded-2xl bg-suq-yellow text-suq-green flex items-center justify-center text-3xl font-bold mb-6">
            S
          </div>
          <h1 className="text-4xl font-bold mb-4">Welcome back to SuqSphere</h1>
          <p className="text-suq-yellow/80 text-lg leading-relaxed">
            Connect, work, and trade — social networking, marketplace, and gigs in one ethical platform.
          </p>
        </div>
      </div>
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="w-full max-w-md suq-card shadow-lg p-8">
          <h2 className="suq-page-title mb-2">Sign in</h2>
          <p className="suq-muted-text text-sm mb-6">
            New here?{" "}
            <Link to="/register" className="text-suq-foreground font-semibold underline">
              Create account
            </Link>
          </p>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="username">Username or email</Label>
              <Input id="username" value={username} onChange={(e) => setUsername(e.target.value)} required className="mt-1 suq-input" />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required className="mt-1 suq-input" />
            </div>
            <Button type="submit" disabled={submitting} className="w-full suq-btn-primary h-11">
              {submitting ? "Signing in…" : "Sign in"}
            </Button>
          </form>
          <Link to="/" className="block text-center text-sm suq-muted-text mt-6 hover:text-suq-foreground">
            ← Back to home
          </Link>
        </div>
      </div>
    </div>
  );
}
