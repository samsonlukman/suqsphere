import { NavLink, useLocation } from "react-router-dom";
import {
  Home,
  Store,
  Briefcase,
  MessageCircle,
  Bell,
  Search,
  User,
  Hammer,
  Settings,
  ShoppingCart,
  PlusCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/hooks/useAuth";
import { mediaUrl } from "@/lib/media";

const mainNav = [
  { to: "/", icon: Home, label: "Home" },
  { to: "/market", icon: Store, label: "Market" },
  { to: "/gigs", icon: Briefcase, label: "Gigs" },
  { to: "/messages", icon: MessageCircle, label: "Messages", auth: true },
  { to: "/notifications", icon: Bell, label: "Alerts", auth: true },
];

const secondaryNav = [
  { to: "/search", icon: Search, label: "Search" },
  { to: "/artisan/", icon: Hammer, label: "Artisans", external: true },
  { to: "/settings", icon: Settings, label: "Settings", auth: true },
];

function navLinkClass(active: boolean) {
  return cn(
    "flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition-colors",
    active
      ? "bg-suq-green text-suq-yellow"
      : "text-suq-foreground hover:bg-suq-yellow/20 dark:hover:bg-suq-green/30"
  );
}

export function Sidebar() {
  const { user, isAuthenticated } = useAuth();
  const location = useLocation();
  const profilePath = user ? `/profile/${user.id}` : "/login";

  return (
    <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 lg:pt-[60px] border-r border-suq-green/10 dark:border-suq-green/30 bg-suq-surface">
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {mainNav.map(({ to, icon: Icon, label, auth }) => {
          if (auth && !isAuthenticated) return null;
          const active = location.pathname === to || (to !== "/" && location.pathname.startsWith(to));
          return (
            <NavLink key={to} to={to} className={navLinkClass(active)}>
              <Icon className="h-5 w-5 shrink-0" />
              {label}
            </NavLink>
          );
        })}

        <div className="my-3 border-t border-suq-green/10 dark:border-suq-green/30" />

        {secondaryNav.map(({ to, icon: Icon, label, auth, external }) => {
          if (auth && !isAuthenticated) return null;
          if (external) {
            return (
              <a
                key={to}
                href={to}
                className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium text-suq-foreground hover:bg-suq-yellow/20 dark:hover:bg-suq-green/30"
              >
                <Icon className="h-5 w-5 shrink-0" />
                {label}
              </a>
            );
          }
          return (
            <NavLink key={to} to={to} className={({ isActive }) => navLinkClass(isActive)}>
              <Icon className="h-5 w-5 shrink-0" />
              {label}
            </NavLink>
          );
        })}

        {isAuthenticated && (
          <>
            <NavLink to="/market/cart" className={({ isActive }) => navLinkClass(isActive)}>
              <ShoppingCart className="h-5 w-5 shrink-0" />
              Cart
            </NavLink>
            <NavLink
              to="/market/sell"
              className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium text-suq-foreground hover:bg-suq-yellow/20 dark:hover:bg-suq-green/30"
            >
              <PlusCircle className="h-5 w-5 shrink-0" />
              Sell item
            </NavLink>
          </>
        )}
      </nav>

      <div className="border-t border-suq-green/10 dark:border-suq-green/30 p-4">
        <NavLink
          to={profilePath}
          className="flex items-center gap-3 rounded-xl p-2 hover:bg-suq-yellow/20 dark:hover:bg-suq-green/20"
        >
          <img
            src={mediaUrl(user?.profile_pics)}
            alt=""
            className="h-10 w-10 rounded-full object-cover border-2 border-suq-green"
          />
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-suq-foreground">
              {user ? `${user.first_name || ""} ${user.last_name || ""}`.trim() || user.username : "Sign in"}
            </p>
            <p className="truncate text-xs suq-muted-text">@{user?.username || "guest"}</p>
          </div>
        </NavLink>
      </div>
    </aside>
  );
}

export function MobileNav() {
  const location = useLocation();
  const { isAuthenticated } = useAuth();

  const tabs = [
    { to: "/", icon: Home, label: "Home" },
    { to: "/market", icon: Store, label: "Market" },
    { to: "/gigs", icon: Briefcase, label: "Gigs" },
    ...(isAuthenticated
      ? [
          { to: "/messages", icon: MessageCircle, label: "Chat" },
          { to: "/profile/me", icon: User, label: "Profile" },
        ]
      : [{ to: "/login", icon: User, label: "Sign in" }]),
  ];

  return (
    <nav className="lg:hidden fixed bottom-0 inset-x-0 z-50 border-t border-suq-green/30 bg-suq-nav px-2 pb-[env(safe-area-inset-bottom)]">
      <div className="flex items-center justify-around py-2">
        {tabs.map(({ to, icon: Icon, label }) => {
          const active =
            location.pathname === to ||
            (to === "/profile/me" && location.pathname.startsWith("/profile")) ||
            (to !== "/" && to !== "/profile/me" && location.pathname.startsWith(to));
          return (
            <NavLink
              key={to}
              to={to}
              className={cn(
                "flex flex-col items-center gap-0.5 px-3 py-1 text-[10px] font-medium",
                active ? "text-suq-yellow" : "text-white/70"
              )}
            >
              <Icon className="h-5 w-5" />
              {label}
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
}

export function TopBar() {
  const { user, isAuthenticated, signOut } = useAuth();

  return (
    <header className="fixed top-0 inset-x-0 z-50 h-[60px] flex items-center justify-between px-4 lg:px-6 border-b-2 border-suq-yellow bg-suq-header">
      <NavLink to="/" className="flex items-center gap-2">
        <div className="h-9 w-9 rounded-lg bg-suq-yellow flex items-center justify-center font-bold text-suq-green text-lg">
          S
        </div>
        <span className="font-bold text-suq-yellow text-lg tracking-tight hidden sm:block">SuqSphere</span>
      </NavLink>

      <div className="flex items-center gap-1 sm:gap-2">
        <NavLink to="/search" className="p-2 rounded-lg text-suq-yellow hover:bg-white/10" aria-label="Search">
          <Search className="h-5 w-5" />
        </NavLink>
        {isAuthenticated ? (
          <>
            <NavLink to="/notifications" className="p-2 rounded-lg text-suq-yellow hover:bg-white/10 relative">
              <Bell className="h-5 w-5" />
            </NavLink>
            <NavLink to="/market/cart" className="p-2 rounded-lg text-suq-yellow hover:bg-white/10">
              <ShoppingCart className="h-5 w-5" />
            </NavLink>
            <div className="hidden sm:flex items-center gap-2">
              <NavLink to={`/profile/${user!.id}`}>
                <img
                  src={mediaUrl(user?.profile_pics)}
                  alt=""
                  className="h-8 w-8 rounded-full border-2 border-suq-yellow"
                />
              </NavLink>
              <button
                onClick={signOut}
                className="text-xs text-suq-yellow/80 hover:text-suq-yellow px-2 py-1"
              >
                Sign out
              </button>
            </div>
          </>
        ) : (
          <div className="flex gap-2">
            <NavLink
              to="/login"
              className="text-sm font-medium text-suq-yellow px-3 py-1.5 rounded-lg hover:bg-white/10"
            >
              Sign in
            </NavLink>
            <NavLink
              to="/register"
              className="text-sm font-semibold text-suq-green bg-suq-yellow px-3 py-1.5 rounded-lg hover:opacity-90"
            >
              Join
            </NavLink>
          </div>
        )}
      </div>
    </header>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-suq-bg text-suq-body transition-colors duration-200">
      <TopBar />
      <Sidebar />
      <main className="pt-[60px] pb-20 lg:pb-6 lg:pl-64">
        <div className="mx-auto max-w-3xl xl:max-w-4xl px-4 py-4 lg:py-6">{children}</div>
      </main>
      <MobileNav />
    </div>
  );
}
