import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { CategoryGrid } from "@/components/CategoryCard";
import { ExpertCard } from "@/components/ExpertCard";
import { TestimonialsCarousel } from "@/components/TestimonialsCarousel";
import { CountUp } from "@/components/CountUp";
import { AnimatedElement } from "@/components/ui/animated-element";
import { ExpertCardSkeleton } from "@/components/ui/skeleton-card";
import { categories } from "@/lib/constants";
import { useExperts } from "@/hooks/useExperts";
import { 
  Search, MapPin, Shield, Star, Users, Clock, 
  CheckCircle, ArrowRight, BadgeCheck, Zap, UserPlus, User,
  Wrench, Plug, Car, Hammer, Paintbrush, Scissors
} from "lucide-react";
import { useState } from "react";

const Index = () => {
  const [searchQuery, setSearchQuery] = useState("");
  const [location, setLocation] = useState("");

  // Fetch top-rated experts from database
  const { data: topExperts = [], isLoading: expertsLoading } = useExperts({
    topRatedOnly: true,
    limit: 4,
    sortBy: "rating",
  });

  const floatingIcons = [
    { icon: Wrench, delay: "0s", position: "top-20 left-[10%]" },
    { icon: Plug, delay: "1s", position: "top-32 right-[15%]" },
    { icon: Car, delay: "2s", position: "bottom-32 left-[20%]" },
    { icon: Hammer, delay: "0.5s", position: "top-40 left-[30%]" },
    { icon: Paintbrush, delay: "1.5s", position: "bottom-20 right-[25%]" },
    { icon: Scissors, delay: "2.5s", position: "top-24 right-[30%]" },
  ];

  return (
    <div className="min-h-screen bg-background">
      <Header />
      
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-primary/5 via-background to-secondary/5 min-h-[85vh] md:min-h-0 flex items-center">
        {/* Animated gradient background */}
        <div className="absolute inset-0 bg-gradient-to-r from-primary/5 via-transparent to-secondary/5 animate-gradient-shift" />
        
        {/* Floating icons - hidden on mobile */}
        <div className="hidden lg:block">
          {floatingIcons.map((item, i) => (
            <div
              key={i}
              className={`absolute ${item.position} opacity-10 animate-float`}
              style={{ animationDelay: item.delay }}
            >
              <item.icon className="h-12 w-12 text-primary" />
            </div>
          ))}
        </div>

        <div className="container py-12 md:py-24 lg:py-32 relative z-10">
          <div className="max-w-3xl mx-auto text-center">
            <AnimatedElement animation="fade-in-up">
              <div className="inline-flex items-center gap-2 bg-primary/10 text-primary px-4 py-2 rounded-full text-sm font-medium mb-6 animate-pulse-glow">
                <Shield className="h-4 w-4" />
                Trusted by 10,000+ Nigerians
              </div>
            </AnimatedElement>
            
            <AnimatedElement animation="fade-in-up" delay={100}>
              <h1 className="text-3xl sm:text-4xl md:text-5xl lg:text-6xl font-bold text-foreground mb-6 leading-tight">
                Find <span className="text-primary bg-gradient-to-r from-primary to-primary/70 bg-clip-text">Verified</span> Vocational Experts Near You
              </h1>
            </AnimatedElement>
            
            <AnimatedElement animation="fade-in-up" delay={200}>
              <p className="text-base md:text-lg lg:text-xl text-muted-foreground mb-8 max-w-2xl mx-auto px-4">
                Connect with trusted plumbers, electricians, mechanics, carpenters and more. 
                Read real reviews, compare ratings, and book with confidence.
              </p>
            </AnimatedElement>

            {/* Search Bar */}
            <AnimatedElement animation="scale-in" delay={300}>
              <div className="bg-card rounded-2xl shadow-lg md:shadow-xl p-3 md:p-4 max-w-2xl mx-auto border border-border/50">
                <div className="flex flex-col md:flex-row gap-3">
                  <div className="flex-1 relative">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
                    <Input
                      placeholder="What service do you need?"
                      className="pl-10 h-12 border-0 bg-muted/50 focus:bg-muted/70 transition-colors"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                    />
                  </div>
                  <div className="flex-1 relative">
                    <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
                    <Input
                      placeholder="Location (e.g., Ikeja, Lagos)"
                      className="pl-10 h-12 border-0 bg-muted/50 focus:bg-muted/70 transition-colors"
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                    />
                  </div>
                  <Button size="lg" className="h-12 px-6 md:px-8 w-full md:w-auto" asChild>
                    <Link to={`/experts?q=${searchQuery}&location=${location}`}>
                      <Search className="h-4 w-4 mr-2 md:hidden" />
                      Search
                    </Link>
                  </Button>
                </div>
              </div>
            </AnimatedElement>

            {/* Client CTA - Prominent Join Button */}
            <AnimatedElement animation="fade-in-up" delay={350}>
              <div className="flex flex-col sm:flex-row gap-3 justify-center mt-6">
                <Button size="lg" asChild className="h-12 px-8 shadow-lg">
                  <Link to="/register" className="gap-2">
                    <User className="h-5 w-5" />
                    Get Started - It's Free
                  </Link>
                </Button>
                <Button size="lg" variant="outline" asChild className="h-12 px-8">
                  <Link to="/how-it-works" className="gap-2">
                    How It Works
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </AnimatedElement>

            {/* Quick Stats - Animated */}
            <AnimatedElement animation="fade-in-up" delay={450}>
              <div className="flex flex-wrap justify-center gap-4 md:gap-8 mt-8 md:mt-12 px-4">
                <div className="flex items-center gap-2 bg-card/50 rounded-full px-4 py-2">
                  <BadgeCheck className="h-5 w-5 text-primary" />
                  <span className="text-sm text-muted-foreground">
                    <CountUp end={500} suffix="+" className="font-semibold text-foreground" /> Verified Experts
                  </span>
                </div>
                <div className="flex items-center gap-2 bg-card/50 rounded-full px-4 py-2">
                  <Star className="h-5 w-5 text-warning" />
                  <span className="text-sm text-muted-foreground">
                    <CountUp end={4.8} decimals={1} className="font-semibold text-foreground" /> Average Rating
                  </span>
                </div>
                <div className="flex items-center gap-2 bg-card/50 rounded-full px-4 py-2">
                  <Users className="h-5 w-5 text-primary" />
                  <span className="text-sm text-muted-foreground">
                    <CountUp end={10000} suffix="+" className="font-semibold text-foreground" /> Jobs Completed
                  </span>
                </div>
              </div>
            </AnimatedElement>
          </div>
        </div>
        
        {/* Background decoration */}
        <div className="absolute -bottom-24 -right-24 w-64 md:w-96 h-64 md:h-96 bg-primary/5 rounded-full blur-3xl animate-pulse-glow" />
        <div className="absolute -top-24 -left-24 w-64 md:w-96 h-64 md:h-96 bg-secondary/5 rounded-full blur-3xl" />
      </section>

      {/* Categories Section */}
      <section className="py-12 md:py-16 lg:py-24 bg-muted/30">
        <div className="container">
          <AnimatedElement animation="fade-in-up">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8 md:mb-10">
              <div>
                <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold text-foreground mb-2 md:mb-3">
                  Browse by Category
                </h2>
                <p className="text-muted-foreground max-w-xl text-sm md:text-base">
                  Find the right expert for any job. From home repairs to vehicle maintenance, we've got you covered.
                </p>
              </div>
              <Button variant="outline" asChild className="w-fit">
                <Link to="/categories" className="gap-2">
                  View All
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </AnimatedElement>
          
          <AnimatedElement animation="fade-in-up" delay={100}>
            <CategoryGrid categories={categories} limit={8} />
          </AnimatedElement>
        </div>
      </section>

      {/* How It Works */}
      <section className="py-12 md:py-16 lg:py-24 overflow-hidden">
        <div className="container">
          <AnimatedElement animation="fade-in-up">
            <div className="text-center mb-10 md:mb-14">
              <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold text-foreground mb-3 md:mb-4">
                How SuqSphere Hire Works
              </h2>
              <p className="text-muted-foreground max-w-2xl mx-auto text-sm md:text-base">
                Get connected with trusted vocational experts in just a few simple steps
              </p>
            </div>
          </AnimatedElement>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 md:gap-8 max-w-4xl mx-auto relative">
            {/* Connecting line - hidden on mobile */}
            <div className="hidden md:block absolute top-8 left-1/4 right-1/4 h-0.5 bg-gradient-to-r from-primary/20 via-primary to-primary/20" />
            
            {[
              {
                step: "01",
                icon: Search,
                title: "Search & Compare",
                description: "Browse experts by category or location. Compare ratings, reviews, and experience."
              },
              {
                step: "02",
                icon: Users,
                title: "Book & Connect",
                description: "Send a booking request. Chat directly with experts to discuss your needs."
              },
              {
                step: "03",
                icon: CheckCircle,
                title: "Get It Done",
                description: "Expert completes the job. Pay securely and leave a review to help others."
              }
            ].map((item, index) => (
              <AnimatedElement key={index} animation="fade-in-up" delay={index * 150}>
                <div className="relative text-center group p-4 md:p-0">
                  <div className="inline-flex items-center justify-center w-14 h-14 md:w-16 md:h-16 rounded-2xl bg-primary/10 text-primary mb-4 md:mb-6 group-hover:bg-primary group-hover:text-primary-foreground transition-all duration-300 group-hover:scale-110 relative z-10">
                    <item.icon className="h-6 w-6 md:h-7 md:w-7" />
                  </div>
                  <span className="absolute -top-2 md:-top-4 left-1/2 -translate-x-1/2 text-5xl md:text-6xl font-bold text-muted/20 group-hover:text-primary/10 transition-colors">
                    {item.step}
                  </span>
                  <h3 className="text-lg md:text-xl font-semibold text-foreground mb-2 md:mb-3">{item.title}</h3>
                  <p className="text-muted-foreground text-sm md:text-base">{item.description}</p>
                </div>
              </AnimatedElement>
            ))}
          </div>
        </div>
      </section>

      {/* Top Rated Experts */}
      <section className="py-12 md:py-16 lg:py-24 bg-muted/30">
        <div className="container">
          <AnimatedElement animation="fade-in-up">
            <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8 md:mb-10">
              <div>
                <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold text-foreground mb-2 md:mb-3">
                  Top Rated Experts
                </h2>
                <p className="text-muted-foreground max-w-xl text-sm md:text-base">
                  Highly rated professionals trusted by hundreds of satisfied clients
                </p>
              </div>
              <Button variant="outline" asChild className="w-fit">
                <Link to="/experts" className="gap-2">
                  View All
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </AnimatedElement>

          {expertsLoading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">
              {[1, 2, 3, 4].map((i) => (
                <ExpertCardSkeleton key={i} />
              ))}
            </div>
          ) : topExperts.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">
              {topExperts.map((expert, index) => (
                <AnimatedElement key={expert.id} animation="fade-in-up" delay={index * 100}>
                  <ExpertCard expert={expert} />
                </AnimatedElement>
              ))}
            </div>
          ) : (
            <AnimatedElement animation="fade-in-up">
              <div className="text-center py-12 bg-card rounded-2xl border">
                <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
                  <UserPlus className="h-8 w-8 text-primary" />
                </div>
                <h3 className="text-xl font-semibold text-foreground mb-2">
                  Be One of the First Experts
                </h3>
                <p className="text-muted-foreground mb-6 max-w-md mx-auto text-sm md:text-base px-4">
                  Join SuqSphere Hire today and become a top-rated professional.
                </p>
                <Button asChild>
                  <Link to="/register" className="gap-2">
                    Register as Expert
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </AnimatedElement>
          )}
        </div>
      </section>

      {/* Testimonials Section */}
      <section className="py-12 md:py-16 lg:py-24">
        <div className="container">
          <AnimatedElement animation="fade-in-up">
            <div className="text-center mb-8 md:mb-12">
              <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold text-foreground mb-3 md:mb-4">
                What Our Clients Say
              </h2>
              <p className="text-muted-foreground max-w-2xl mx-auto text-sm md:text-base">
                Real feedback from real customers who found their perfect expert
              </p>
            </div>
          </AnimatedElement>
          
          <AnimatedElement animation="scale-in" delay={100}>
            <TestimonialsCarousel />
          </AnimatedElement>
        </div>
      </section>

      {/* Trust Signals */}
      <section className="py-12 md:py-16 lg:py-24 bg-muted/30">
        <div className="container">
          <AnimatedElement animation="scale-in">
            <div className="bg-gradient-to-br from-primary to-primary/80 rounded-2xl md:rounded-3xl p-6 md:p-8 lg:p-12 xl:p-16 text-primary-foreground relative overflow-hidden">
              <div className="relative z-10 max-w-3xl">
                <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold mb-4 md:mb-6">
                  Why Trust SuqSphere Hire?
                </h2>
                
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 md:gap-6 mb-6 md:mb-8">
                  {[
                    { icon: BadgeCheck, title: "Verified Experts", text: "Every expert undergoes identity verification" },
                    { icon: Star, title: "Real Reviews", text: "Only verified clients can leave reviews" },
                    { icon: Shield, title: "Secure Payments", text: "Money held in escrow until job complete" },
                    { icon: Zap, title: "Quick Response", text: "Most experts respond within 30 mins" },
                  ].map((item, i) => (
                    <div key={i} className="flex gap-3 md:gap-4 group">
                      <div className="h-10 w-10 rounded-xl bg-primary-foreground/20 flex items-center justify-center flex-shrink-0 group-hover:bg-primary-foreground/30 transition-colors">
                        <item.icon className="h-5 w-5" />
                      </div>
                      <div>
                        <h4 className="font-semibold mb-0.5 md:mb-1 text-sm md:text-base">{item.title}</h4>
                        <p className="text-xs md:text-sm text-primary-foreground/80">{item.text}</p>
                      </div>
                    </div>
                  ))}
                </div>

                <Button size="lg" variant="secondary" asChild className="w-full sm:w-auto">
                  <Link to="/register" className="gap-2">
                    Join as an Expert
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
              
              {/* Decorative circles */}
              <div className="absolute top-0 right-0 w-48 md:w-64 h-48 md:h-64 bg-primary-foreground/5 rounded-full -translate-y-1/2 translate-x-1/2" />
              <div className="absolute bottom-0 right-1/4 w-32 md:w-48 h-32 md:h-48 bg-primary-foreground/5 rounded-full translate-y-1/2" />
            </div>
          </AnimatedElement>
        </div>
      </section>

      {/* Dual CTA Section */}
      <section className="py-12 md:py-16 lg:py-24">
        <div className="container">
          <div className="grid md:grid-cols-2 gap-6 md:gap-8 max-w-5xl mx-auto">
            {/* Client CTA - Primary */}
            <AnimatedElement animation="fade-in-up">
              <div className="bg-gradient-to-br from-primary to-primary/80 rounded-2xl p-6 md:p-8 text-primary-foreground h-full flex flex-col">
                <div className="h-14 w-14 rounded-2xl bg-primary-foreground/20 flex items-center justify-center mb-4">
                  <User className="h-7 w-7" />
                </div>
                <h3 className="text-xl md:text-2xl font-bold mb-2">
                  Need a Service Done?
                </h3>
                <p className="text-primary-foreground/80 mb-6 flex-1 text-sm md:text-base">
                  Find verified experts near you. Compare reviews, book with confidence, and pay securely.
                </p>
                <Button size="lg" variant="secondary" asChild className="w-full">
                  <Link to="/register" className="gap-2">
                    Find an Expert
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </AnimatedElement>

            {/* Expert CTA */}
            <AnimatedElement animation="fade-in-up" delay={100}>
              <div className="bg-card border rounded-2xl p-6 md:p-8 h-full flex flex-col">
                <div className="h-14 w-14 rounded-2xl bg-primary/10 flex items-center justify-center mb-4">
                  <Wrench className="h-7 w-7 text-primary" />
                </div>
                <h3 className="text-xl md:text-2xl font-bold text-foreground mb-2">
                  Are You a Skilled Professional?
                </h3>
                <p className="text-muted-foreground mb-6 flex-1 text-sm md:text-base">
                  Join SuqSphere Hire and connect with thousands of clients looking for your services.
                </p>
                <Button size="lg" variant="outline" asChild className="w-full">
                  <Link to="/register" className="gap-2">
                    Register as Expert
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </AnimatedElement>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
};

export default Index;