import { useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/hooks/useAuth";
import { supabase } from "@/integrations/supabase/client";
import { toast } from "sonner";
import { ChevronLeft, Star, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const ReviewForm = () => {
  const { jobId } = useParams<{ jobId: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  
  const [rating, setRating] = useState(0);
  const [qualityRating, setQualityRating] = useState(0);
  const [punctualityRating, setPunctualityRating] = useState(0);
  const [pricingRating, setPricingRating] = useState(0);
  const [communicationRating, setCommunicationRating] = useState(0);
  const [comment, setComment] = useState("");
  const [loading, setLoading] = useState(false);
  const [hoveredRating, setHoveredRating] = useState(0);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!rating) {
      toast.error("Please provide an overall rating");
      return;
    }

    if (!user || !jobId) return;

    setLoading(true);

    try {
      // First get the job to get the expert_id
      const { data: job, error: jobError } = await supabase
        .from("jobs")
        .select("expert_id")
        .eq("id", jobId)
        .single();

      if (jobError) throw jobError;

      const { error } = await supabase.from("reviews").insert({
        job_id: jobId,
        client_id: user.id,
        expert_id: job.expert_id,
        rating,
        quality_rating: qualityRating || null,
        punctuality_rating: punctualityRating || null,
        pricing_rating: pricingRating || null,
        communication_rating: communicationRating || null,
        comment: comment || null,
      });

      if (error) throw error;

      toast.success("Review submitted successfully!");
      navigate("/dashboard");
    } catch (error: any) {
      console.error("Review error:", error);
      toast.error(error.message || "Failed to submit review");
    } finally {
      setLoading(false);
    }
  };

  const StarRating = ({ 
    value, 
    onChange, 
    size = "md" 
  }: { 
    value: number; 
    onChange: (v: number) => void;
    size?: "sm" | "md" | "lg";
  }) => {
    const [hovered, setHovered] = useState(0);
    const sizeClasses = {
      sm: "h-5 w-5",
      md: "h-7 w-7",
      lg: "h-10 w-10",
    };

    return (
      <div className="flex gap-1">
        {[1, 2, 3, 4, 5].map((star) => (
          <button
            key={star}
            type="button"
            onClick={() => onChange(star)}
            onMouseEnter={() => setHovered(star)}
            onMouseLeave={() => setHovered(0)}
            className="focus:outline-none"
          >
            <Star
              className={cn(
                sizeClasses[size],
                "transition-colors",
                (hovered || value) >= star
                  ? "fill-warning text-warning"
                  : "text-muted-foreground/30"
              )}
            />
          </button>
        ))}
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header />

      <main className="flex-1 container py-8 max-w-2xl">
        <Button variant="ghost" className="mb-6" asChild>
          <Link to="/dashboard">
            <ChevronLeft className="h-4 w-4 mr-1" />
            Back to Dashboard
          </Link>
        </Button>

        <Card>
          <CardHeader>
            <CardTitle>Leave a Review</CardTitle>
            <CardDescription>
              Share your experience to help others find great experts
            </CardDescription>
          </CardHeader>

          <form onSubmit={handleSubmit}>
            <CardContent className="space-y-8">
              {/* Overall Rating */}
              <div className="text-center space-y-3">
                <Label className="text-lg">Overall Rating *</Label>
                <div className="flex justify-center">
                  <StarRating value={rating} onChange={setRating} size="lg" />
                </div>
                <p className="text-sm text-muted-foreground">
                  {rating === 0 && "Tap to rate"}
                  {rating === 1 && "Poor"}
                  {rating === 2 && "Fair"}
                  {rating === 3 && "Good"}
                  {rating === 4 && "Very Good"}
                  {rating === 5 && "Excellent"}
                </p>
              </div>

              {/* Category Ratings */}
              <div className="grid grid-cols-2 gap-6">
                <div className="space-y-2">
                  <Label className="text-sm">Quality of Work</Label>
                  <StarRating value={qualityRating} onChange={setQualityRating} size="sm" />
                </div>
                <div className="space-y-2">
                  <Label className="text-sm">Punctuality</Label>
                  <StarRating value={punctualityRating} onChange={setPunctualityRating} size="sm" />
                </div>
                <div className="space-y-2">
                  <Label className="text-sm">Pricing</Label>
                  <StarRating value={pricingRating} onChange={setPricingRating} size="sm" />
                </div>
                <div className="space-y-2">
                  <Label className="text-sm">Communication</Label>
                  <StarRating value={communicationRating} onChange={setCommunicationRating} size="sm" />
                </div>
              </div>

              {/* Written Review */}
              <div className="space-y-2">
                <Label htmlFor="comment">Your Review</Label>
                <Textarea
                  id="comment"
                  placeholder="Tell others about your experience..."
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  rows={5}
                />
              </div>

              <Button type="submit" className="w-full" disabled={loading || !rating}>
                {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Submit Review
              </Button>
            </CardContent>
          </form>
        </Card>
      </main>

      <Footer />
    </div>
  );
};

export default ReviewForm;
