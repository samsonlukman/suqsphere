import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";

export default function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    username: "",
    email: "",
    password: "",
    first_name: "",
    last_name: "",
    country: "Nigeria",
    state: "",
    city: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const update = (key: string, value: string) => setForm((f) => ({ ...f, [key]: value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await api.register(form);
      toast.success(res.message || "Account created! Please sign in.");
      navigate("/login");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen py-8 px-4 bg-suq-bg relative">
      <div className="max-w-lg mx-auto suq-card shadow-lg p-8">
        <h1 className="suq-page-title mb-2">Join SuqSphere</h1>
        <p className="suq-muted-text text-sm mb-6">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-suq-foreground underline">
            Sign in
          </Link>
        </p>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>First name</Label>
              <Input value={form.first_name} onChange={(e) => update("first_name", e.target.value)} required className="mt-1 suq-input" />
            </div>
            <div>
              <Label>Last name</Label>
              <Input value={form.last_name} onChange={(e) => update("last_name", e.target.value)} className="mt-1 suq-input" />
            </div>
          </div>
          <div>
            <Label>Username</Label>
            <Input value={form.username} onChange={(e) => update("username", e.target.value)} required className="mt-1 suq-input" />
          </div>
          <div>
            <Label>Email</Label>
            <Input type="email" value={form.email} onChange={(e) => update("email", e.target.value)} required className="mt-1 suq-input" />
          </div>
          <div>
            <Label>Password</Label>
            <Input type="password" value={form.password} onChange={(e) => update("password", e.target.value)} required minLength={8} className="mt-1 suq-input" />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <Label>Country</Label>
              <Input value={form.country} onChange={(e) => update("country", e.target.value)} className="mt-1 suq-input" />
            </div>
            <div>
              <Label>State</Label>
              <Input value={form.state} onChange={(e) => update("state", e.target.value)} className="mt-1 suq-input" />
            </div>
            <div>
              <Label>City</Label>
              <Input value={form.city} onChange={(e) => update("city", e.target.value)} className="mt-1 suq-input" />
            </div>
          </div>
          <Button type="submit" disabled={submitting} className="w-full suq-btn-primary h-11">
            {submitting ? "Creating…" : "Create account"}
          </Button>
        </form>
      </div>
    </div>
  );
}
