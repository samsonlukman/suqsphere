import { Link } from "react-router-dom";
import { Card, CardContent } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { RatingStars } from "@/components/RatingStars";
import { VerificationBadge, AvailabilityBadge } from "@/components/Badges";
import { Expert } from "@/lib/types";
import { MapPin, Briefcase, MessageSquare, Phone, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

interface ExpertCardProps {
  expert: Expert;
  variant?: "default" | "compact" | "list";
  className?: string;
}

export function ExpertCard({ expert, variant = "default", className }: ExpertCardProps) {
  const initials = expert.name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase();

  // List variant — horizontal layout for desktop
  if (variant === "list") {
    return (
      <Card className={cn("group hover:shadow-soft-lg transition-all duration-300 hover:-translate-y-0.5", className)}>
        <CardContent className="p-5 flex items-center gap-5">
          <div className="relative flex-shrink-0">
            <Avatar className={cn(
              "h-16 w-16 ring-2 transition-all duration-300",
              expert.availability === "available" ? "ring-success/30" : "ring-primary/10"
            )}>
              <AvatarImage src={expert.avatar} alt={expert.name} className="object-cover" />
              <AvatarFallback className="bg-primary/10 text-primary font-semibold text-lg">{initials}</AvatarFallback>
            </Avatar>
            {expert.isVerified && (
              <span className="absolute -bottom-1 -right-1 h-6 w-6 bg-primary rounded-full flex items-center justify-center ring-2 ring-card">
                <svg className="h-3.5 w-3.5 text-primary-foreground" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
              </span>
            )}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <h3 className="font-semibold text-foreground truncate group-hover:text-primary transition-colors">{expert.name}</h3>
              <AvailabilityBadge status={expert.availability} />
            </div>
            <p className="text-sm text-primary font-medium mb-1">{expert.categoryName}</p>
            <div className="flex items-center gap-3 text-sm text-muted-foreground">
              <RatingStars rating={expert.rating} size="sm" showValue />
              <span className="text-xs">({expert.reviewCount})</span>
              <span className="hidden sm:flex items-center gap-1">
                <MapPin className="h-3.5 w-3.5" />
                {expert.location.area}, {expert.location.state}
              </span>
              <span className="hidden sm:flex items-center gap-1">
                <Briefcase className="h-3.5 w-3.5" />
                {expert.yearsExperience}y • {expert.completedJobs} jobs
              </span>
            </div>
          </div>

          <div className="flex flex-col items-end gap-2 flex-shrink-0">
            {expert.hourlyRate && (
              <span className="text-lg font-bold text-secondary">
                ₦{expert.hourlyRate.toLocaleString()}<span className="text-xs font-normal text-muted-foreground">/hr</span>
              </span>
            )}
            <Button size="sm" asChild>
              <Link to={`/experts/${expert.id}`}>View Profile</Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  }

  // Mobile compact variant
  if (variant === "compact") {
    return (
      <Card className={cn(
        "group transition-all duration-300 active:scale-[0.98]",
        className
      )}>
        <CardContent className="p-4">
          <Link to={`/experts/${expert.id}`} className="flex items-center gap-4">
            <div className="relative">
              <Avatar className={cn(
                "h-14 w-14 ring-2 transition-all duration-300",
                expert.availability === "available" 
                  ? "ring-success/50" 
                  : "ring-primary/10"
              )}>
                <AvatarImage src={expert.avatar} alt={expert.name} />
                <AvatarFallback className="bg-primary/10 text-primary font-semibold">
                  {initials}
                </AvatarFallback>
              </Avatar>
              {expert.availability === "available" && (
                <span className="absolute -bottom-0.5 -right-0.5 h-4 w-4 bg-success rounded-full border-2 border-card" />
              )}
            </div>
            
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <h3 className="font-semibold text-foreground truncate text-sm">
                  {expert.name}
                </h3>
                {expert.isVerified && (
                  <span className="text-primary text-xs">✓</span>
                )}
              </div>
              <p className="text-xs text-primary font-medium mb-1">
                {expert.categoryName}
              </p>
              <div className="flex items-center gap-2">
                <RatingStars rating={expert.rating} size="sm" showValue />
                <span className="text-2xs text-muted-foreground">
                  ({expert.reviewCount})
                </span>
                {expert.hourlyRate && (
                  <span className="text-2xs font-semibold text-secondary ml-auto">
                    ₦{expert.hourlyRate.toLocaleString()}/hr
                  </span>
                )}
              </div>
            </div>

            <ChevronRight className="h-5 w-5 text-muted-foreground group-hover:text-primary transition-colors" />
          </Link>
        </CardContent>
      </Card>
    );
  }

  // Default full card
  return (
    <Card className={cn(
      "group hover:shadow-soft-lg transition-all duration-300 hover:-translate-y-1 overflow-hidden",
      className
    )}>
      <CardContent className="p-0">
        <div className="p-5">
          {/* Header with Avatar and Badges */}
          <div className="flex items-start gap-4">
            <div className="relative">
              <Avatar className={cn(
                "h-16 w-16 ring-2 transition-all duration-300 group-hover:ring-4",
                expert.availability === "available" 
                  ? "ring-success/30 group-hover:ring-success/50" 
                  : "ring-primary/10 group-hover:ring-primary/20"
              )}>
                <AvatarImage 
                  src={expert.avatar} 
                  alt={expert.name}
                  className="object-cover"
                />
                <AvatarFallback className="bg-primary/10 text-primary font-semibold text-lg">
                  {initials}
                </AvatarFallback>
              </Avatar>
              {expert.isVerified && (
                <span className="absolute -bottom-1 -right-1 h-6 w-6 bg-primary rounded-full flex items-center justify-center ring-2 ring-card">
                  <svg className="h-3.5 w-3.5 text-primary-foreground" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                </span>
              )}
            </div>
            
            <div className="flex-1 min-w-0">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-semibold text-foreground truncate group-hover:text-primary transition-colors">
                    {expert.name}
                  </h3>
                  <p className="text-sm text-primary font-medium">
                    {expert.categoryName}
                  </p>
                </div>
                <AvailabilityBadge status={expert.availability} />
              </div>
              
              <div className="flex items-center gap-2 mt-2">
                <RatingStars rating={expert.rating} size="sm" showValue />
                <span className="text-xs text-muted-foreground">
                  ({expert.reviewCount} reviews)
                </span>
              </div>
            </div>
          </div>

          {/* Info & Pricing */}
          <div className="mt-4 space-y-2">
            {expert.hourlyRate && (
              <div className="flex items-center justify-between">
                <span className="text-lg font-bold text-secondary">
                  ₦{expert.hourlyRate.toLocaleString()}<span className="text-xs font-normal text-muted-foreground">/hr</span>
                </span>
              </div>
            )}
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <MapPin className="h-4 w-4 flex-shrink-0 text-primary/60" />
              <span className="truncate">{expert.location.area}, {expert.location.state}</span>
            </div>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Briefcase className="h-4 w-4 flex-shrink-0 text-primary/60" />
              <span>{expert.yearsExperience} years • {expert.completedJobs} jobs done</span>
            </div>
          </div>

          {/* Badges */}
          {(expert.isVerified || expert.isTopRated) && (
            <div className="flex items-center gap-2 mt-3">
              {expert.isVerified && <VerificationBadge type="verified" />}
              {expert.isTopRated && <VerificationBadge type="top-rated" />}
            </div>
          )}

          {/* Bio Preview */}
          <p className="mt-3 text-sm text-muted-foreground line-clamp-2">
            {expert.bio}
          </p>
        </div>

        {/* Actions */}
        <div className="flex gap-2 p-4 pt-0">
          <Button variant="outline" className="flex-1 h-11" asChild>
            <Link to={`/experts/${expert.id}`}>View Profile</Link>
          </Button>
          <Button className="flex-1 h-11 gap-2 group/btn">
            <MessageSquare className="h-4 w-4 transition-transform group-hover/btn:scale-110" />
            Contact
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
