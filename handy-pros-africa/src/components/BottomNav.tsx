import { Link, useLocation } from "react-router-dom";
import { Briefcase, Calendar, PlusCircle, Search, User } from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/hooks/useAuth";

/** Mobile Artisans bottom nav: Jobs · Experts · Post Job · Bookings · Profile */
const navItems = [
  { href: "/jobs/open", icon: Briefcase, label: "Jobs", auth: false },
  { href: "/experts", icon: Search, label: "Experts", auth: false },
  { href: "/jobs/post", icon: PlusCircle, label: "Post Job", auth: true },
  { href: "/dashboard", icon: Calendar, label: "Bookings", auth: true },
  { href: "/profile", icon: User, label: "Profile", auth: true },
];

export function BottomNav() {
  const location = useLocation();
  const { user } = useAuth();

  const items = navItems.filter((item) => !item.auth || user);

  return (
    <nav className="fixed bottom-0 left-0 right-0 z-50 bg-background/95 backdrop-blur-lg border-t md:hidden safe-area-bottom">
      <div className="flex items-center justify-around h-16 px-1">
        {items.map((item) => {
          const isActive =
            location.pathname === item.href
            || (item.href !== "/" && location.pathname.startsWith(item.href));

          const href = item.auth && !user ? "/login" : item.href;

          return (
            <Link
              key={item.href}
              to={href}
              className={cn(
                "flex flex-col items-center justify-center flex-1 h-full gap-0.5 transition-colors min-w-0 px-0.5",
                isActive ? "text-primary" : "text-muted-foreground hover:text-foreground",
              )}
            >
              <item.icon className={cn("h-5 w-5", isActive && "scale-110")} />
              <span className={cn("text-[10px] font-medium truncate max-w-full", isActive && "font-semibold")}>
                {item.label}
              </span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
