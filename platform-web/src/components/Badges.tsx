import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { CheckCircle, Award, Clock, AlertCircle } from "lucide-react";

interface VerificationBadgeProps {
  type: "verified" | "top-rated";
  className?: string;
}

export function VerificationBadge({ type, className }: VerificationBadgeProps) {
  if (type === "verified") {
    return (
      <Badge 
        variant="secondary" 
        className={cn(
          "bg-primary/10 text-primary hover:bg-primary/20 border-0 gap-1",
          className
        )}
      >
        <CheckCircle className="h-3 w-3" />
        Verified
      </Badge>
    );
  }

  return (
    <Badge 
      variant="secondary" 
      className={cn(
        "bg-warning/10 text-warning-foreground hover:bg-warning/20 border-0 gap-1",
        className
      )}
    >
      <Award className="h-3 w-3" />
      Top Rated
    </Badge>
  );
}

interface AvailabilityBadgeProps {
  status: "available" | "busy" | "unavailable";
  className?: string;
}

export function AvailabilityBadge({ status, className }: AvailabilityBadgeProps) {
  const config = {
    available: {
      label: "Available Now",
      icon: CheckCircle,
      classes: "bg-success/10 text-success hover:bg-success/20"
    },
    busy: {
      label: "Busy",
      icon: Clock,
      classes: "bg-warning/10 text-warning-foreground hover:bg-warning/20"
    },
    unavailable: {
      label: "Unavailable",
      icon: AlertCircle,
      classes: "bg-muted text-muted-foreground hover:bg-muted"
    }
  };

  const { label, icon: Icon, classes } = config[status];

  return (
    <Badge 
      variant="secondary" 
      className={cn("border-0 gap-1", classes, className)}
    >
      <Icon className="h-3 w-3" />
      {label}
    </Badge>
  );
}
