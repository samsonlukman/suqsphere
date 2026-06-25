import { cn } from "@/lib/utils";

interface SkeletonCardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "expert" | "category" | "testimonial";
}

// Alias for backwards compatibility
export const ExpertCardSkeleton = (props: Omit<SkeletonCardProps, 'variant'>) => (
  <SkeletonCard variant="expert" {...props} />
);

export function SkeletonCard({ className, variant = "expert", ...props }: SkeletonCardProps) {
  if (variant === "category") {
    return (
      <div className={cn("rounded-xl border bg-card p-5 animate-pulse", className)} {...props}>
        <div className="flex items-center gap-4">
          <div className="h-12 w-12 rounded-xl bg-muted shimmer" />
          <div className="flex-1 space-y-2">
            <div className="h-4 w-24 rounded bg-muted shimmer" />
            <div className="h-3 w-16 rounded bg-muted shimmer" />
          </div>
        </div>
      </div>
    );
  }

  if (variant === "testimonial") {
    return (
      <div className={cn("rounded-xl border bg-card p-6 animate-pulse", className)} {...props}>
        <div className="h-8 w-8 rounded bg-muted shimmer mb-4" />
        <div className="space-y-2 mb-6">
          <div className="h-4 w-full rounded bg-muted shimmer" />
          <div className="h-4 w-5/6 rounded bg-muted shimmer" />
          <div className="h-4 w-4/6 rounded bg-muted shimmer" />
        </div>
        <div className="flex items-center gap-4">
          <div className="h-12 w-12 rounded-full bg-muted shimmer" />
          <div className="flex-1 space-y-2">
            <div className="h-4 w-24 rounded bg-muted shimmer" />
            <div className="h-3 w-32 rounded bg-muted shimmer" />
          </div>
        </div>
      </div>
    );
  }

  // Default: expert card skeleton
  return (
    <div className={cn("rounded-xl border bg-card p-5 animate-pulse", className)} {...props}>
      <div className="flex items-start gap-4 mb-4">
        <div className="h-16 w-16 rounded-full bg-muted shimmer" />
        <div className="flex-1 space-y-2">
          <div className="h-5 w-32 rounded bg-muted shimmer" />
          <div className="h-4 w-24 rounded bg-muted shimmer" />
          <div className="h-4 w-20 rounded bg-muted shimmer" />
        </div>
      </div>
      <div className="space-y-2 mb-4">
        <div className="h-4 w-full rounded bg-muted shimmer" />
        <div className="h-4 w-3/4 rounded bg-muted shimmer" />
      </div>
      <div className="flex gap-2">
        <div className="h-10 flex-1 rounded-md bg-muted shimmer" />
        <div className="h-10 flex-1 rounded-md bg-muted shimmer" />
      </div>
    </div>
  );
}

export function SkeletonGrid({ 
  count = 6, 
  variant = "expert",
  className 
}: { 
  count?: number; 
  variant?: "expert" | "category"; 
  className?: string;
}) {
  return (
    <div className={cn(
      "grid gap-4",
      variant === "category" 
        ? "grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4" 
        : "grid-cols-1 md:grid-cols-2 xl:grid-cols-3",
      className
    )}>
      {Array.from({ length: count }).map((_, i) => (
        <SkeletonCard key={i} variant={variant} style={{ animationDelay: `${i * 100}ms` }} />
      ))}
    </div>
  );
}
