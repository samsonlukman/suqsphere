import { cn } from "@/lib/utils";
import { CheckCircle, Clock, Loader2, XCircle, CreditCard, FileText, Wrench, ShieldCheck } from "lucide-react";

interface BookingStatusTimelineProps {
  status: string;
  className?: string;
}

const steps = [
  { key: "requested", label: "Requested", icon: Clock, description: "Job posted — experts can propose" },
  { key: "quoted", label: "Quoted", icon: FileText, description: "Expert sent a proposal" },
  { key: "awaiting_payment", label: "Fund milestone", icon: CreditCard, description: "Client funds the next milestone (+ fee)" },
  { key: "confirmed", label: "Funded", icon: CheckCircle, description: "Milestone paid — expert can start work" },
  { key: "in_progress", label: "In Progress", icon: Wrench, description: "Expert is working on this milestone" },
  { key: "pending_payout", label: "Payout review", icon: ShieldCheck, description: "Milestone done — admin releases payment" },
  { key: "completed", label: "Complete", icon: CheckCircle, description: "All milestones done — job closed" },
];

const statusOrder = ["requested", "quoted", "awaiting_payment", "confirmed", "in_progress", "pending_payout", "completed"];

export function BookingStatusTimeline({ status, className }: BookingStatusTimelineProps) {
  if (status === "cancelled") {
    return (
      <div className={cn("flex items-center gap-3 p-4 bg-destructive/10 rounded-lg", className)}>
        <XCircle className="h-5 w-5 text-destructive" />
        <div>
          <p className="text-sm font-medium text-destructive">Job Cancelled</p>
          <p className="text-xs text-muted-foreground">This job has been cancelled</p>
        </div>
      </div>
    );
  }

  const currentIndex = statusOrder.indexOf(status);

  return (
    <div className={cn("space-y-0", className)}>
      {steps.map((step, index) => {
        const isCompleted = currentIndex >= 0 && index < currentIndex;
        const isCurrent = index === currentIndex;
        const isFuture = currentIndex >= 0 && index > currentIndex;
        const Icon = step.icon;

        return (
          <div key={step.key} className="flex gap-3">
            <div className="flex flex-col items-center">
              <div
                className={cn(
                  "h-8 w-8 rounded-full flex items-center justify-center border-2 transition-colors",
                  isCompleted && "bg-accent border-accent text-accent-foreground",
                  isCurrent && "bg-primary border-primary text-primary-foreground",
                  isFuture && "bg-muted border-border text-muted-foreground"
                )}
              >
                {isCurrent ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Icon className="h-4 w-4" />
                )}
              </div>
              {index < steps.length - 1 && (
                <div
                  className={cn(
                    "w-0.5 h-8 transition-colors",
                    isCompleted ? "bg-accent" : "bg-border"
                  )}
                />
              )}
            </div>

            <div className="pb-4">
              <p
                className={cn(
                  "text-sm font-medium",
                  isCompleted && "text-accent",
                  isCurrent && "text-primary",
                  isFuture && "text-muted-foreground"
                )}
              >
                {step.label}
              </p>
              <p className="text-xs text-muted-foreground">{step.description}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
