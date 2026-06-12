import { Link } from "react-router-dom";
import { BriefcaseBusiness, Facebook, Twitter, Instagram, Linkedin, Mail, Phone, MapPin, ChevronDown } from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/utils";

interface FooterSectionProps {
  title: string;
  children: React.ReactNode;
}

function FooterSection({ title, children }: FooterSectionProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div>
      {/* Mobile Accordion */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center justify-between w-full py-3 md:hidden"
      >
        <h4 className="font-semibold">{title}</h4>
        <ChevronDown className={cn(
          "h-5 w-5 transition-transform",
          isOpen && "rotate-180"
        )} />
      </button>
      
      {/* Desktop Title */}
      <h4 className="hidden md:block font-semibold mb-4">{title}</h4>
      
      {/* Content */}
      <div className={cn(
        "overflow-hidden transition-all duration-300 md:!max-h-none md:!opacity-100",
        isOpen ? "max-h-96 opacity-100 pb-4" : "max-h-0 opacity-0 md:pb-0"
      )}>
        {children}
      </div>
    </div>
  );
}

export function Footer() {
  return (
    <footer className="bg-foreground text-background pb-20 md:pb-0">
      <div className="container py-10 md:py-16">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-2 md:gap-8 lg:gap-12">
          {/* Brand - Always visible */}
          <div className="space-y-4 py-4 md:py-0">
            <Link to="/" className="flex items-center gap-2">
              <div className="h-9 w-9 rounded-lg bg-primary flex items-center justify-center">
                <BriefcaseBusiness className="h-5 w-5 text-primary-foreground" />
              </div>
              <span className="text-xl font-bold">
                SuqSphere <span className="text-primary">Hire</span>
              </span>
            </Link>
            <p className="text-sm text-muted-foreground">
              Connecting Nigerian clients with verified vocational experts. 
              Find trusted plumbers, electricians, mechanics, and more.
            </p>
            <div className="flex gap-3">
              {[
                { icon: Facebook, href: "#" },
                { icon: Twitter, href: "#" },
                { icon: Instagram, href: "#" },
                { icon: Linkedin, href: "#" },
              ].map(({ icon: Icon, href }, i) => (
                <a 
                  key={i}
                  href={href} 
                  className="h-10 w-10 rounded-full bg-muted-foreground/10 flex items-center justify-center text-muted-foreground hover:bg-primary hover:text-primary-foreground transition-all duration-300"
                >
                  <Icon className="h-5 w-5" />
                </a>
              ))}
            </div>
          </div>

          {/* Quick Links */}
          <FooterSection title="Quick Links">
            <ul className="space-y-3">
              {[
                { to: "/experts", label: "Find Experts" },
                { to: "/categories", label: "Browse Categories" },
                { to: "/how-it-works", label: "How It Works" },
                { to: "/register", label: "Become an Expert" },
              ].map(({ to, label }) => (
                <li key={to}>
                  <Link 
                    to={to} 
                    className="text-sm text-muted-foreground hover:text-primary transition-colors inline-flex items-center gap-1 group"
                  >
                    <span>{label}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </FooterSection>

          {/* For Experts */}
          <FooterSection title="For Experts">
            <ul className="space-y-3">
              {[
                { to: "/register", label: "Join SuqSphere Hire" },
                { to: "/how-it-works", label: "How It Works" },
                { to: "/categories", label: "Service Categories" },
              ].map(({ to, label }) => (
                <li key={to}>
                  <Link 
                    to={to} 
                    className="text-sm text-muted-foreground hover:text-primary transition-colors"
                  >
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </FooterSection>

          {/* Contact */}
          <FooterSection title="Contact Us">
            <ul className="space-y-3">
              <li>
                <a 
                  href="mailto:hello@suqsphere.com" 
                  className="flex items-center gap-3 text-sm text-muted-foreground hover:text-primary transition-colors"
                >
                  <Mail className="h-4 w-4 flex-shrink-0" />
                  hello@suqsphere.com
                </a>
              </li>
              <li>
                <a 
                  href="tel:+2347015779491" 
                  className="flex items-center gap-3 text-sm text-muted-foreground hover:text-primary transition-colors"
                >
                  <Phone className="h-4 w-4 flex-shrink-0" />
                  +234 701 577 9491
                </a>
              </li>
              <li className="flex items-start gap-3 text-sm text-muted-foreground">
                <MapPin className="h-4 w-4 mt-0.5 flex-shrink-0" />
                Lagos, Nigeria
              </li>
            </ul>
          </FooterSection>
        </div>

        {/* Bottom */}
        <div className="border-t border-muted-foreground/20 mt-8 md:mt-12 pt-6 md:pt-8 flex flex-col md:flex-row justify-between items-center gap-4">
          <p className="text-sm text-muted-foreground text-center md:text-left">
            © {new Date().getFullYear()} SuqSphere Hire. All rights reserved.
          </p>
          <div className="flex gap-6">
            <Link to="/privacy" className="text-sm text-muted-foreground hover:text-primary transition-colors">
              Privacy Policy
            </Link>
            <Link to="/terms" className="text-sm text-muted-foreground hover:text-primary transition-colors">
              Terms of Service
            </Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
