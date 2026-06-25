import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Shield, Search, Star, CheckCircle, ArrowRight, ChevronLeft, ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

const slides = [
  {
    icon: Search,
    title: "Find Trusted Experts",
    description: "Browse hundreds of verified plumbers, electricians, mechanics, and more — right in your neighborhood.",
    gradient: "from-primary/20 to-primary/5",
    iconColor: "text-primary",
    iconBg: "bg-primary/10",
  },
  {
    icon: Shield,
    title: "Book with Confidence",
    description: "Read real reviews, compare ratings, and pay securely through escrow. Your money is safe until the job is done.",
    gradient: "from-secondary/20 to-secondary/5",
    iconColor: "text-secondary",
    iconBg: "bg-secondary/10",
  },
  {
    icon: Star,
    title: "Quality Guaranteed",
    description: "Every expert is identity-verified. Rate your experience and help others find the best professionals.",
    gradient: "from-accent/20 to-accent/5",
    iconColor: "text-accent",
    iconBg: "bg-accent/10",
  },
];

const Onboarding = () => {
  const [currentSlide, setCurrentSlide] = useState(0);
  const navigate = useNavigate();

  const isLast = currentSlide === slides.length - 1;

  const handleNext = () => {
    if (isLast) {
      navigate("/register");
    } else {
      setCurrentSlide((prev) => prev + 1);
    }
  };

  const handleBack = () => {
    if (currentSlide > 0) setCurrentSlide((prev) => prev - 1);
  };

  const slide = slides[currentSlide];

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Skip button */}
      <div className="flex justify-end p-4">
        <Button variant="ghost" size="sm" asChild>
          <Link to="/register">Skip</Link>
        </Button>
      </div>

      {/* Slide content */}
      <div className="flex-1 flex flex-col items-center justify-center px-6 text-center">
        {/* Animated icon area */}
        <div
          className={cn(
            "w-40 h-40 rounded-full flex items-center justify-center mb-10 transition-all duration-500",
            `bg-gradient-to-br ${slide.gradient}`
          )}
          key={currentSlide}
          style={{ animation: "scale-in 0.5s ease forwards" }}
        >
          <div className={cn("w-20 h-20 rounded-2xl flex items-center justify-center", slide.iconBg)}>
            <slide.icon className={cn("h-10 w-10", slide.iconColor)} />
          </div>
        </div>

        <h1
          className="text-3xl sm:text-4xl font-bold text-foreground mb-4 max-w-md"
          key={`title-${currentSlide}`}
          style={{ animation: "fade-in-up 0.5s ease forwards" }}
        >
          {slide.title}
        </h1>
        <p
          className="text-muted-foreground text-base sm:text-lg max-w-sm leading-relaxed"
          key={`desc-${currentSlide}`}
          style={{ animation: "fade-in-up 0.5s ease 0.1s forwards", opacity: 0 }}
        >
          {slide.description}
        </p>
      </div>

      {/* Bottom navigation */}
      <div className="p-6 pb-10 space-y-6">
        {/* Dots */}
        <div className="flex justify-center gap-2">
          {slides.map((_, i) => (
            <button
              key={i}
              onClick={() => setCurrentSlide(i)}
              className={cn(
                "h-2 rounded-full transition-all duration-300",
                i === currentSlide
                  ? "w-8 bg-primary"
                  : "w-2 bg-muted-foreground/30"
              )}
            />
          ))}
        </div>

        {/* Buttons */}
        <div className="flex gap-3">
          {currentSlide > 0 && (
            <Button variant="outline" size="lg" className="h-14" onClick={handleBack}>
              <ChevronLeft className="h-5 w-5" />
            </Button>
          )}
          <Button size="lg" className="flex-1 h-14 text-base gap-2" onClick={handleNext}>
            {isLast ? "Get Started" : "Next"}
            {isLast ? <ArrowRight className="h-5 w-5" /> : <ChevronRight className="h-5 w-5" />}
          </Button>
        </div>

        {/* Sign in link */}
        <p className="text-center text-sm text-muted-foreground">
          Already have an account?{" "}
          <Link to="/login" className="text-primary font-medium hover:underline">
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
};

export default Onboarding;
