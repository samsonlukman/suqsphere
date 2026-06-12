import { useState, useEffect } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { RatingStars } from "@/components/RatingStars";
import { ChevronLeft, ChevronRight, Quote } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface Testimonial {
  id: string;
  name: string;
  location: string;
  avatar?: string;
  rating: number;
  text: string;
  service: string;
}

const testimonials: Testimonial[] = [
  {
    id: "1",
    name: "Chinedu Okafor",
    location: "Lagos",
    rating: 5,
    text: "Found an amazing electrician within 30 minutes. The whole process was smooth and the work quality was exceptional. SuqSphere Hire has become my go-to for any home repairs.",
    service: "Electrical Work",
  },
  {
    id: "2",
    name: "Amina Ibrahim",
    location: "Abuja",
    rating: 5,
    text: "The plumber I hired through SuqSphere Hire was professional, punctual, and fixed my burst pipe in no time. The verified badge gave me confidence to hire.",
    service: "Plumbing",
  },
  {
    id: "3",
    name: "Oluwaseun Adeleke",
    location: "Port Harcourt",
    rating: 5,
    text: "As a busy professional, SuqSphere Hire saves me so much time. Being able to read reviews and compare experts before booking is invaluable.",
    service: "AC Repair",
  },
  {
    id: "4",
    name: "Grace Nwachukwu",
    location: "Ibadan",
    rating: 5,
    text: "The mechanic was honest about what my car needed. No unnecessary repairs. That's the kind of trust SuqSphere Hire promises and delivers.",
    service: "Auto Mechanic",
  },
];

export function TestimonialsCarousel() {
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  useEffect(() => {
    if (isPaused) return;
    
    const interval = setInterval(() => {
      setActiveIndex((prev) => (prev + 1) % testimonials.length);
    }, 5000);

    return () => clearInterval(interval);
  }, [isPaused]);

  const goToPrev = () => {
    setActiveIndex((prev) => (prev - 1 + testimonials.length) % testimonials.length);
  };

  const goToNext = () => {
    setActiveIndex((prev) => (prev + 1) % testimonials.length);
  };

  return (
    <div 
      className="relative"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
    >
      <div className="overflow-hidden">
        <div 
          className="flex transition-transform duration-500 ease-out"
          style={{ transform: `translateX(-${activeIndex * 100}%)` }}
        >
          {testimonials.map((testimonial) => (
            <div key={testimonial.id} className="w-full flex-shrink-0 px-4">
              <Card className="bg-card border-0 shadow-lg max-w-2xl mx-auto">
                <CardContent className="p-6 md:p-8">
                  <Quote className="h-10 w-10 text-primary/20 mb-4" />
                  
                  <p className="text-lg md:text-xl text-foreground leading-relaxed mb-6">
                    "{testimonial.text}"
                  </p>

                  <div className="flex items-center gap-4">
                    <Avatar className="h-12 w-12 ring-2 ring-primary/20">
                      <AvatarImage src={testimonial.avatar} />
                      <AvatarFallback className="bg-primary/10 text-primary font-semibold">
                        {testimonial.name.split(" ").map(n => n[0]).join("")}
                      </AvatarFallback>
                    </Avatar>
                    
                    <div className="flex-1">
                      <p className="font-semibold text-foreground">{testimonial.name}</p>
                      <p className="text-sm text-muted-foreground">
                        {testimonial.location} • {testimonial.service}
                      </p>
                    </div>
                    
                    <RatingStars rating={testimonial.rating} size="sm" />
                  </div>
                </CardContent>
              </Card>
            </div>
          ))}
        </div>
      </div>

      {/* Navigation */}
      <div className="flex items-center justify-center gap-4 mt-6">
        <Button
          variant="outline"
          size="icon"
          className="h-10 w-10 rounded-full"
          onClick={goToPrev}
        >
          <ChevronLeft className="h-5 w-5" />
        </Button>

        <div className="flex gap-2">
          {testimonials.map((_, index) => (
            <button
              key={index}
              onClick={() => setActiveIndex(index)}
              className={cn(
                "h-2 rounded-full transition-all duration-300",
                index === activeIndex 
                  ? "w-8 bg-primary" 
                  : "w-2 bg-muted-foreground/30 hover:bg-muted-foreground/50"
              )}
            />
          ))}
        </div>

        <Button
          variant="outline"
          size="icon"
          className="h-10 w-10 rounded-full"
          onClick={goToNext}
        >
          <ChevronRight className="h-5 w-5" />
        </Button>
      </div>
    </div>
  );
}
