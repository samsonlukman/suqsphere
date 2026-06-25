import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

export default function CreateGigPage() {
  const navigate = useNavigate();
  const [categories, setCategories] = useState<{ id: number; name: string }[]>([]);
  const [listingType, setListingType] = useState<"hire" | "offer">("hire");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [budget, setBudget] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [location, setLocation] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.getServiceCategories().then(setCategories).catch(() => {});
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      toast.error("Title is required");
      return;
    }
    setSubmitting(true);
    try {
      const gig = await api.createGig({
        title: title.trim(),
        description: description.trim(),
        budget: budget ? parseFloat(budget) : undefined,
        listing_type: listingType,
        category: categoryId ? parseInt(categoryId, 10) : undefined,
        location: location.trim() || undefined,
      });
      toast.success("Gig posted!");
      navigate(`/gigs/${gig.id}`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to create gig");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">Post a gig</h1>
        <form onSubmit={submit} className="suq-card p-6 space-y-4">
          <div className="bg-suq-green rounded-xl p-1 flex">
            <button
              type="button"
              onClick={() => setListingType("hire")}
              className={cn(
                "flex-1 py-2 rounded-lg text-sm font-semibold",
                listingType === "hire" ? "bg-suq-yellow text-suq-foreground" : "text-suq-yellow/70"
              )}
            >
              I want to hire
            </button>
            <button
              type="button"
              onClick={() => setListingType("offer")}
              className={cn(
                "flex-1 py-2 rounded-lg text-sm font-semibold",
                listingType === "offer" ? "bg-suq-yellow text-suq-foreground" : "text-suq-yellow/70"
              )}
            >
              I offer a service
            </button>
          </div>

          <div>
            <Label>Title</Label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} required className="mt-1" />
          </div>
          <div>
            <Label>Description</Label>
            <Textarea value={description} onChange={(e) => setDescription(e.target.value)} className="mt-1 min-h-[120px]" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Budget (NGN)</Label>
              <Input type="number" value={budget} onChange={(e) => setBudget(e.target.value)} className="mt-1" />
            </div>
            <div>
              <Label>Location</Label>
              <Input value={location} onChange={(e) => setLocation(e.target.value)} className="mt-1" />
            </div>
          </div>
          {categories.length > 0 && (
            <div>
              <Label>Category</Label>
              <select
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                className="mt-1 w-full rounded-md border border-input px-3 py-2 text-sm"
              >
                <option value="">Select category</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
          )}
          <Button type="submit" disabled={submitting} className="w-full suq-btn-primary h-11">
            {submitting ? "Posting…" : "Post gig"}
          </Button>
        </form>
      </AppShell>
    </RequireAuth>
  );
}
