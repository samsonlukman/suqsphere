import { Link, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Menu, Search, User, LogOut, Settings, LayoutDashboard, X, ShieldCheck } from "lucide-react";
import { useState, useEffect } from "react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/hooks/useAuth";

const navLinks = [
  { href: "/jobs/open", label: "Jobs" },
  { href: "/experts", label: "Experts" },
  { href: "/jobs/post", label: "Post Job", auth: true },
  { href: "/dashboard", label: "Bookings", auth: true },
];

export function Header() {
  const [isOpen, setIsOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, profile, signOut, loading } = useAuth();

  // Track scroll for header styling
  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 10);
    };
    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const handleSignOut = async () => {
    await signOut();
    navigate("/");
  };

  const initials = profile?.full_name
    ?.split(" ")
    .map((n) => n[0])
    .join("")
    .toUpperCase() || "U";

  return (
    <header className={cn(
      "sticky top-0 z-50 w-full transition-all duration-300",
      isScrolled 
        ? "bg-background/95 backdrop-blur-lg border-b shadow-sm" 
        : "bg-background/80 backdrop-blur-md border-b border-transparent"
    )}>
      <div className="container flex h-14 md:h-16 items-center justify-between">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2 flex-shrink-0">
          <img
            src={`${import.meta.env.BASE_URL}logo.png`}
            alt="SuqSphere"
            className="h-8 w-8 md:h-9 md:w-9 rounded-lg object-cover"
          />
          <span className="text-lg md:text-xl font-bold text-foreground">
            SuqSphere <span className="text-primary">Hire</span>
          </span>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-1">
          {navLinks.filter((link) => !('auth' in link) || !link.auth || user).map((link) => (
            <Link
              key={link.href}
              to={link.auth && !user ? '/login' : link.href}
              className={cn(
                "px-4 py-2 text-sm font-medium rounded-lg transition-all duration-200",
                location.pathname === link.href
                  ? "text-primary bg-primary/10"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted"
              )}
            >
              {link.label}
            </Link>
          ))}
        </nav>

        {/* Desktop Actions */}
        <div className="hidden md:flex items-center gap-2">
          <Button variant="ghost" size="icon" className="h-9 w-9" asChild>
            <Link to="/experts">
              <Search className="h-5 w-5" />
            </Link>
          </Button>
          
          {!loading && (
            <>
              {user ? (
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <Button variant="ghost" className="relative h-9 w-9 rounded-full ring-2 ring-transparent hover:ring-primary/20 transition-all">
                      <Avatar className="h-9 w-9">
                        <AvatarImage src={profile?.avatar_url || undefined} />
                        <AvatarFallback className="bg-primary/10 text-primary text-sm">
                          {initials}
                        </AvatarFallback>
                      </Avatar>
                    </Button>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent className="w-56" align="end">
                    <DropdownMenuLabel>
                      <div className="flex flex-col space-y-1">
                        <p className="text-sm font-medium">{profile?.full_name}</p>
                        <p className="text-xs text-muted-foreground">{profile?.email}</p>
                      </div>
                    </DropdownMenuLabel>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem asChild>
                      <Link to="/dashboard" className="cursor-pointer">
                        <LayoutDashboard className="mr-2 h-4 w-4" />
                        Bookings
                      </Link>
                    </DropdownMenuItem>
                    {profile?.user_type === "admin" && (
                      <DropdownMenuItem asChild>
                        <Link to="/admin" className="cursor-pointer">
                          <ShieldCheck className="mr-2 h-4 w-4" />
                          Admin Panel
                        </Link>
                      </DropdownMenuItem>
                    )}
                    <DropdownMenuItem asChild>
                      <Link to="/settings" className="cursor-pointer">
                        <Settings className="mr-2 h-4 w-4" />
                        Settings
                      </Link>
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={handleSignOut} className="cursor-pointer text-destructive">
                      <LogOut className="mr-2 h-4 w-4" />
                      Sign Out
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              ) : (
                <>
                  <Button variant="ghost" size="sm" asChild>
                    <Link to="/login">Login</Link>
                  </Button>
                  <Button size="sm" className="shadow-glow" asChild>
                    <Link to="/register">Join as Expert</Link>
                  </Button>
                </>
              )}
            </>
          )}
        </div>

        {/* Mobile Menu Button */}
        <div className="flex md:hidden items-center gap-2">
          <Button variant="ghost" size="icon" className="h-9 w-9" asChild>
            <Link to="/experts">
              <Search className="h-5 w-5" />
            </Link>
          </Button>
          
          <Sheet open={isOpen} onOpenChange={setIsOpen}>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon" className="h-9 w-9">
                <Menu className="h-5 w-5" />
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-full max-w-[300px] p-0">
              <div className="flex flex-col h-full">
                {/* Sheet Header */}
                <div className="flex items-center justify-between p-4 border-b">
                  <Link to="/" onClick={() => setIsOpen(false)} className="flex items-center gap-2">
                    <img
                      src={`${import.meta.env.BASE_URL}logo.png`}
                      alt="SuqSphere"
                      className="h-8 w-8 rounded-lg object-cover"
                    />
                    <span className="text-lg font-bold">
                      SuqSphere <span className="text-primary">Hire</span>
                    </span>
                  </Link>
                </div>

                {/* Navigation Links */}
                <nav className="flex-1 overflow-y-auto p-4">
                  <div className="space-y-1">
                    {navLinks.filter((link) => !('auth' in link) || !link.auth || user).map((link) => (
                      <Link
                        key={link.href}
                        to={link.auth && !user ? '/login' : link.href}
                        onClick={() => setIsOpen(false)}
                        className={cn(
                          "flex items-center h-12 px-4 rounded-lg text-base font-medium transition-colors",
                          location.pathname === link.href
                            ? "bg-primary/10 text-primary"
                            : "text-foreground hover:bg-muted"
                        )}
                      >
                        {link.label}
                      </Link>
                    ))}
                  </div>

                  <hr className="my-4" />

                  {/* User Section */}
                  {user ? (
                    <div className="space-y-1">
                      <div className="flex items-center gap-3 p-4 rounded-lg bg-muted/50 mb-2">
                        <Avatar className="h-10 w-10">
                          <AvatarImage src={profile?.avatar_url || undefined} />
                          <AvatarFallback className="bg-primary/10 text-primary">
                            {initials}
                          </AvatarFallback>
                        </Avatar>
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-sm truncate">{profile?.full_name}</p>
                          <p className="text-xs text-muted-foreground truncate">{profile?.email}</p>
                        </div>
                      </div>
                      
                      <Link
                        to="/dashboard"
                        onClick={() => setIsOpen(false)}
                        className="flex items-center h-12 px-4 rounded-lg text-base font-medium text-foreground hover:bg-muted"
                      >
                        <LayoutDashboard className="mr-3 h-5 w-5" />
                        Bookings
                      </Link>
                      {profile?.user_type === "admin" && (
                        <Link
                          to="/admin"
                          onClick={() => setIsOpen(false)}
                          className="flex items-center h-12 px-4 rounded-lg text-base font-medium text-foreground hover:bg-muted"
                        >
                          <ShieldCheck className="mr-3 h-5 w-5" />
                          Admin Panel
                        </Link>
                      )}
                      <Link
                        to="/settings"
                        onClick={() => setIsOpen(false)}
                        className="flex items-center h-12 px-4 rounded-lg text-base font-medium text-foreground hover:bg-muted"
                      >
                        <Settings className="mr-3 h-5 w-5" />
                        Settings
                      </Link>
                      <button
                        onClick={() => {
                          handleSignOut();
                          setIsOpen(false);
                        }}
                        className="flex items-center w-full h-12 px-4 rounded-lg text-base font-medium text-destructive hover:bg-destructive/10"
                      >
                        <LogOut className="mr-3 h-5 w-5" />
                        Sign Out
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <Button variant="outline" className="w-full h-12 justify-start" asChild>
                        <Link to="/login" onClick={() => setIsOpen(false)}>
                          <User className="mr-3 h-5 w-5" />
                          Login
                        </Link>
                      </Button>
                      <Button className="w-full h-12 justify-start" asChild>
                        <Link to="/register" onClick={() => setIsOpen(false)}>
                          Join as Expert
                        </Link>
                      </Button>
                    </div>
                  )}
                </nav>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  );
}
