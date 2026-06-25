import { Link } from "react-router-dom";
import { MapPin, Clock } from "lucide-react";
import { mediaUrl, formatPrice, formatRelativeTime } from "@/lib/media";
import type { Gig } from "@/lib/types";
import { cn } from "@/lib/utils";

interface GigCardProps {
  gig: Gig;
}

export function GigCard({ gig }: GigCardProps) {
  const currency = gig.currency?.currencyName || "NGN";
  const budget = gig.budget != null ? formatPrice(gig.budget, currency) : "Negotiable";
  const isOffer = gig.listing_type === "offer";

  return (
    <Link
      to={`/gigs/${gig.id}`}
      className="block suq-card p-4 hover:shadow-md hover:border-suq-green/25 transition-all"
    >
      <div className="flex items-start gap-3">
        <img
          src={mediaUrl(gig.poster?.profile_pics)}
          alt=""
          className="h-11 w-11 rounded-full object-cover border-2 border-suq-green/15 dark:border-suq-green/40 shrink-0"
        />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span
              className={cn(
                "text-[10px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full",
                isOffer ? "bg-suq-yellow text-suq-foreground" : "suq-btn-primary"
              )}
            >
              {isOffer ? "Service offered" : "Hiring"}
            </span>
            {gig.category && (
              <span className="text-[10px] suq-muted-text">{gig.category.name}</span>
            )}
          </div>
          <h3 className="font-semibold text-suq-foreground mt-1 line-clamp-2">{gig.title}</h3>
          {gig.description && (
            <p className="text-sm text-suq-muted dark:text-suq-muted mt-1 line-clamp-2">{gig.description}</p>
          )}
          <div className="flex flex-wrap items-center gap-3 mt-3 text-xs suq-muted-text">
            <span className="font-semibold text-suq-foreground">{budget}</span>
            {gig.location && (
              <span className="flex items-center gap-1">
                <MapPin className="h-3 w-3" />
                {gig.location}
              </span>
            )}
            {gig.created_at && (
              <span className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {formatRelativeTime(gig.created_at)}
              </span>
            )}
          </div>
        </div>
      </div>
    </Link>
  );
}
