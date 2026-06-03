import { useParams, Link } from "react-router-dom";
import { useState } from "react";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { RatingStars } from "@/components/RatingStars";
import { VerificationBadge, AvailabilityBadge } from "@/components/Badges";
import { BookingModal } from "@/components/BookingModal";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useExpert, useExpertReviews, useExpertPortfolio } from "@/hooks/useExperts";
import { 
  MapPin, Briefcase, Phone, MessageSquare, Calendar, 
  Star, ChevronLeft, Share2, Heart, Clock, CheckCircle 
} from "lucide-react";

const ExpertProfile = () => {
  const { id } = useParams<{ id: string }>();
  const [bookingOpen, setBookingOpen] = useState(false);

  // Fetch expert data from database
  const { data: expert, isLoading: expertLoading, error: expertError } = useExpert(id);
  const { data: reviews = [], isLoading: reviewsLoading } = useExpertReviews(id);
  const { data: portfolio = [], isLoading: portfolioLoading } = useExpertPortfolio(id);

  if (expertLoading) {
    return (
      <div className="min-h-screen bg-background">
        <Header />
        <main className="container py-8">
          <Skeleton className="h-8 w-32 mb-6" />
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2 space-y-6">
              <Card>
                <CardContent className="p-6 md:p-8">
                  <div className="flex flex-col md:flex-row gap-6">
                    <Skeleton className="h-32 w-32 rounded-full" />
                    <div className="flex-1 space-y-4">
                      <Skeleton className="h-8 w-48" />
                      <Skeleton className="h-5 w-32" />
                      <Skeleton className="h-4 w-24" />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
            <div>
              <Card>
                <CardContent className="p-6 space-y-4">
                  <Skeleton className="h-12 w-full" />
                  <Skeleton className="h-12 w-full" />
                </CardContent>
              </Card>
            </div>
          </div>
        </main>
        <Footer />
      </div>
    );
  }

  if (!expert || expertError) {
    return (
      <div className="min-h-screen bg-background">
        <Header />
        <div className="container py-16 text-center">
          <h1 className="text-2xl font-bold mb-4">Expert Not Found</h1>
          <p className="text-muted-foreground mb-6">
            The expert you're looking for doesn't exist or has been removed.
          </p>
          <Button asChild>
            <Link to="/experts">Browse Experts</Link>
          </Button>
        </div>
        <Footer />
      </div>
    );
  }

  const initials = expert.name?.split(" ").map((n: string) => n[0]).join("").toUpperCase() || "EX";

  // Calculate rating breakdown from real reviews
  const ratingBreakdown = [5, 4, 3, 2, 1].map((stars) => ({
    stars,
    count: reviews.filter((r) => Math.floor(r.rating) === stars).length,
    percentage: reviews.length > 0 
      ? (reviews.filter((r) => Math.floor(r.rating) === stars).length / reviews.length) * 100 
      : 0,
  }));

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8">
        {/* Back Button */}
        <Button variant="ghost" className="mb-6" asChild>
          <Link to="/experts">
            <ChevronLeft className="h-4 w-4 mr-1" />
            Back to Experts
          </Link>
        </Button>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Content */}
          <div className="lg:col-span-2 space-y-6">
            {/* Profile Header Card */}
            <Card>
              <CardContent className="p-6 md:p-8">
                <div className="flex flex-col md:flex-row gap-6">
                  <Avatar className="h-24 w-24 md:h-32 md:w-32 ring-4 ring-primary/10">
                    <AvatarImage src={expert.avatar} alt={expert.name} />
                    <AvatarFallback className="bg-primary/10 text-primary text-2xl font-bold">
                      {initials}
                    </AvatarFallback>
                  </Avatar>

                  <div className="flex-1">
                    <div className="flex flex-wrap items-start justify-between gap-4">
                      <div>
                        <h1 className="text-2xl md:text-3xl font-bold text-foreground mb-1">
                          {expert.name}
                        </h1>
                        <p className="text-lg text-primary font-medium mb-3">
                          {expert.categoryName}
                        </p>
                        
                        <div className="flex flex-wrap items-center gap-2 mb-4">
                          {expert.isVerified && <VerificationBadge type="verified" />}
                          {expert.isTopRated && <VerificationBadge type="top-rated" />}
                          <AvailabilityBadge status={expert.availability} />
                        </div>

                        <div className="flex items-center gap-3">
                          <RatingStars rating={expert.rating} size="lg" showValue />
                          <span className="text-muted-foreground">
                            ({expert.reviewCount} reviews)
                          </span>
                        </div>
                      </div>

                      <div className="flex gap-2">
                        <Button variant="outline" size="icon">
                          <Heart className="h-4 w-4" />
                        </Button>
                        <Button variant="outline" size="icon">
                          <Share2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Quick Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-8 pt-6 border-t">
                  <div className="text-center">
                    <p className="text-2xl font-bold text-foreground">{expert.yearsExperience}</p>
                    <p className="text-sm text-muted-foreground">Years Exp.</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-foreground">{expert.completedJobs}</p>
                    <p className="text-sm text-muted-foreground">Jobs Done</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-foreground">{expert.rating}</p>
                    <p className="text-sm text-muted-foreground">Rating</p>
                  </div>
                  <div className="text-center">
                    <p className="text-2xl font-bold text-foreground">{expert.reviewCount}</p>
                    <p className="text-sm text-muted-foreground">Reviews</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Tabs */}
            <Tabs defaultValue="about" className="w-full">
              <TabsList className="w-full justify-start">
                <TabsTrigger value="about">About</TabsTrigger>
                <TabsTrigger value="portfolio">Portfolio</TabsTrigger>
                <TabsTrigger value="reviews">Reviews ({reviews.length})</TabsTrigger>
              </TabsList>

              <TabsContent value="about" className="mt-6">
                <Card>
                  <CardContent className="p-6">
                    <h3 className="font-semibold text-foreground mb-3">About</h3>
                    <p className="text-muted-foreground leading-relaxed">
                      {expert.bio || "No bio available."}
                    </p>

                    <h3 className="font-semibold text-foreground mt-6 mb-3">Location</h3>
                    <div className="flex items-center gap-2 text-muted-foreground">
                      <MapPin className="h-4 w-4" />
                      {[expert.location.area, expert.location.city, expert.location.state]
                        .filter(Boolean)
                        .join(", ") || "Location not specified"}
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="portfolio" className="mt-6">
                <Card>
                  <CardContent className="p-6">
                    {portfolioLoading ? (
                      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                        {[1, 2, 3].map((i) => (
                          <Skeleton key={i} className="aspect-square rounded-lg" />
                        ))}
                      </div>
                    ) : portfolio.length > 0 ? (
                      <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                        {portfolio.map((item) => (
                          <div key={item.id} className="group relative aspect-square rounded-lg overflow-hidden">
                            <img 
                              src={item.imageUrl} 
                              alt={item.description}
                              className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                            />
                            <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent opacity-0 group-hover:opacity-100 transition-opacity flex items-end p-3">
                              <p className="text-white text-sm">{item.description}</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-center text-muted-foreground py-8">
                        No portfolio items yet
                      </p>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>

              <TabsContent value="reviews" className="mt-6 space-y-6">
                {/* Rating Summary */}
                <Card>
                  <CardContent className="p-6">
                    <div className="flex flex-col md:flex-row gap-8">
                      <div className="text-center md:text-left">
                        <p className="text-5xl font-bold text-foreground mb-2">{expert.rating}</p>
                        <RatingStars rating={expert.rating} size="lg" />
                        <p className="text-sm text-muted-foreground mt-2">
                          Based on {reviews.length} reviews
                        </p>
                      </div>
                      
                      <div className="flex-1 space-y-2">
                        {ratingBreakdown.map(({ stars, count, percentage }) => (
                          <div key={stars} className="flex items-center gap-3">
                            <span className="text-sm w-16">{stars} stars</span>
                            <Progress value={percentage} className="flex-1 h-2" />
                            <span className="text-sm text-muted-foreground w-8">{count}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Review List */}
                {reviewsLoading ? (
                  <div className="space-y-4">
                    {[1, 2].map((i) => (
                      <Card key={i}>
                        <CardContent className="p-6">
                          <div className="flex items-start gap-4">
                            <Skeleton className="h-10 w-10 rounded-full" />
                            <div className="flex-1 space-y-2">
                              <Skeleton className="h-5 w-32" />
                              <Skeleton className="h-4 w-full" />
                              <Skeleton className="h-4 w-3/4" />
                            </div>
                          </div>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                ) : reviews.length > 0 ? (
                  reviews.map((review) => (
                    <Card key={review.id}>
                      <CardContent className="p-6">
                        <div className="flex items-start gap-4">
                          <Avatar>
                            <AvatarImage src={review.clientAvatar} />
                            <AvatarFallback>{review.clientName[0]}</AvatarFallback>
                          </Avatar>
                          <div className="flex-1">
                            <div className="flex items-center justify-between mb-2">
                              <div>
                                <p className="font-semibold text-foreground">{review.clientName}</p>
                                <RatingStars rating={review.rating} size="sm" />
                              </div>
                              <span className="text-sm text-muted-foreground">{review.createdAt}</span>
                            </div>
                            <p className="text-muted-foreground">{review.comment}</p>
                            
                            {review.expertResponse && (
                              <div className="mt-4 bg-muted/50 rounded-lg p-4">
                                <p className="text-sm font-medium text-foreground mb-1">Response from {expert.name}</p>
                                <p className="text-sm text-muted-foreground">{review.expertResponse}</p>
                              </div>
                            )}
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))
                ) : (
                  <Card>
                    <CardContent className="p-6 text-center text-muted-foreground">
                      No reviews yet. Be the first to review this expert!
                    </CardContent>
                  </Card>
                )}
              </TabsContent>
            </Tabs>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Contact Card */}
            <Card className="sticky top-24">
              <CardHeader>
                <CardTitle>Book This Expert</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <Button className="w-full gap-2" size="lg" onClick={() => setBookingOpen(true)}>
                  <Calendar className="h-4 w-4" />
                  Request Booking
                </Button>
                <Button variant="outline" className="w-full gap-2" size="lg">
                  <MessageSquare className="h-4 w-4" />
                  Send Message
                </Button>
                {expert.phone && (
                  <Button variant="outline" className="w-full gap-2" size="lg">
                    <Phone className="h-4 w-4" />
                    Call Now
                  </Button>
                )}

                <div className="pt-4 border-t space-y-3">
                  <div className="flex items-center gap-3 text-sm">
                    <Clock className="h-4 w-4 text-muted-foreground" />
                    <span>Usually responds within 30 minutes</span>
                  </div>
                  {expert.isVerified && (
                    <div className="flex items-center gap-3 text-sm">
                      <CheckCircle className="h-4 w-4 text-primary" />
                      <span>Verified identity</span>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>

      <Footer />

      {/* Booking Modal */}
      <BookingModal
        open={bookingOpen}
        onOpenChange={setBookingOpen}
        expert={{
          id: expert.id,
          name: expert.name,
          categoryId: expert.categoryId,
          categoryName: expert.categoryName,
        }}
      />
    </div>
  );
};

export default ExpertProfile;
