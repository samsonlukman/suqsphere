import { Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { 
  Search, Users, MessageSquare, CreditCard, Star, Shield, 
  CheckCircle, ArrowRight, Zap 
} from "lucide-react";

const HowItWorks = () => {
  const clientSteps = [
    {
      icon: Search,
      title: "Search for Experts",
      description: "Browse our directory of verified vocational experts. Filter by category, location, rating, and availability to find the perfect match for your needs."
    },
    {
      icon: Users,
      title: "Compare & Choose",
      description: "Read real reviews from past clients, view portfolios of completed work, and compare pricing to make an informed decision."
    },
    {
      icon: MessageSquare,
      title: "Book & Communicate",
      description: "Send a booking request with details about your job. Chat directly with the expert to discuss requirements, timing, and pricing."
    },
    {
      icon: CreditCard,
      title: "Pay Securely",
      description: "Pay from your SuqSphere wallet. Funds stay in escrow until SuqSphere admin verifies the job and pays the expert."
    },
    {
      icon: Star,
      title: "Rate & Review",
      description: "After the job is done, leave a review to help other clients and reward great experts for their work."
    }
  ];

  const expertSteps = [
    {
      icon: Shield,
      title: "Create Your Profile",
      description: "Sign up and create a detailed profile showcasing your skills, experience, portfolio, and service areas."
    },
    {
      icon: CheckCircle,
      title: "Get Verified",
      description: "Complete our verification process to earn a 'Verified' badge and build trust with potential clients."
    },
    {
      icon: MessageSquare,
      title: "Receive Requests",
      description: "Get notified when clients in your area need your services. Review job details and accept the ones that fit your schedule."
    },
    {
      icon: Zap,
      title: "Do Great Work",
      description: "Complete jobs professionally and on time. Communicate clearly with clients and exceed their expectations."
    },
    {
      icon: CreditCard,
      title: "Get Paid",
      description: "Mark the job complete when done. SuqSphere admin verifies and pays your full quote to your SuqSphere wallet."
    }
  ];

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main>
        {/* Hero */}
        <section className="bg-gradient-to-br from-primary/5 via-background to-secondary/5 py-16 md:py-24">
          <div className="container text-center">
            <h1 className="text-4xl md:text-5xl font-bold text-foreground mb-6">
              How SuqSphere Hire Works
            </h1>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Whether you're looking for a skilled professional or you're an expert 
              ready to grow your business, SuqSphere Hire makes it easy.
            </p>
          </div>
        </section>

        {/* For Clients */}
        <section className="py-16 md:py-24">
          <div className="container">
            <div className="text-center mb-12">
              <span className="inline-block bg-primary/10 text-primary px-4 py-1.5 rounded-full text-sm font-medium mb-4">
                For Clients
              </span>
              <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4">
                Find & Hire Trusted Experts
              </h2>
              <p className="text-muted-foreground max-w-xl mx-auto">
                Get your jobs done by verified professionals with proven track records
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 max-w-5xl mx-auto">
              {clientSteps.map((step, index) => (
                <Card key={index} className="relative">
                  <CardContent className="p-6">
                    <div className="absolute -top-3 -left-3 w-8 h-8 rounded-full bg-primary text-primary-foreground font-bold flex items-center justify-center text-sm">
                      {index + 1}
                    </div>
                    <div className="h-12 w-12 rounded-xl bg-primary/10 flex items-center justify-center mb-4">
                      <step.icon className="h-6 w-6 text-primary" />
                    </div>
                    <h3 className="text-lg font-semibold text-foreground mb-2">{step.title}</h3>
                    <p className="text-sm text-muted-foreground">{step.description}</p>
                  </CardContent>
                </Card>
              ))}
            </div>

            <div className="text-center mt-10">
              <Button size="lg" asChild>
                <Link to="/experts" className="gap-2">
                  Find an Expert
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
        </section>

        {/* For Experts */}
        <section className="py-16 md:py-24 bg-muted/30">
          <div className="container">
            <div className="text-center mb-12">
              <span className="inline-block bg-secondary/20 text-secondary-foreground px-4 py-1.5 rounded-full text-sm font-medium mb-4">
                For Experts
              </span>
              <h2 className="text-3xl md:text-4xl font-bold text-foreground mb-4">
                Grow Your Business
              </h2>
              <p className="text-muted-foreground max-w-xl mx-auto">
                Join thousands of vocational professionals earning more on SuqSphere Hire
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 max-w-5xl mx-auto">
              {expertSteps.map((step, index) => (
                <Card key={index} className="relative border-secondary/20">
                  <CardContent className="p-6">
                    <div className="absolute -top-3 -left-3 w-8 h-8 rounded-full bg-secondary text-secondary-foreground font-bold flex items-center justify-center text-sm">
                      {index + 1}
                    </div>
                    <div className="h-12 w-12 rounded-xl bg-secondary/20 flex items-center justify-center mb-4">
                      <step.icon className="h-6 w-6 text-secondary" />
                    </div>
                    <h3 className="text-lg font-semibold text-foreground mb-2">{step.title}</h3>
                    <p className="text-sm text-muted-foreground">{step.description}</p>
                  </CardContent>
                </Card>
              ))}
            </div>

            <div className="text-center mt-10">
              <Button size="lg" variant="secondary" asChild>
                <Link to="/register" className="gap-2">
                  Join as Expert
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
        </section>

        {/* FAQ Teaser */}
        <section className="py-16 md:py-24">
          <div className="container text-center">
            <h2 className="text-2xl md:text-3xl font-bold text-foreground mb-4">
              Have Questions?
            </h2>
            <p className="text-muted-foreground mb-6">
              We're here to help. Contact our support team anytime.
            </p>
            <Button variant="outline">Contact Support</Button>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
};

export default HowItWorks;
