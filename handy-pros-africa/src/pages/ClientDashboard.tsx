import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/hooks/useAuth";
import { useJobs, useTransactions } from "@/hooks/useJobs";
import { 
  Search, Briefcase, MessageSquare, Star, Clock, 
  CheckCircle, ArrowRight, CreditCard, AlertCircle, ShieldCheck
} from "lucide-react";
import { ACTIVE_JOB_STATUSES, HIRE_STATUS_LABELS } from "@/lib/hireStatus";

interface Job {
  id: string;
  title: string;
  description: string;
  status: string;
  created_at: string;
  scheduled_date: string | null;
  expert_id: string;
}

interface Transaction {
  id: string;
  job_id: string;
  amount: number;
  expert_amount: number;
  platform_fee: number;
  status: string;
  created_at: string;
}

const ClientDashboard = () => {
  const { profile } = useAuth();
  const { data: jobList = [], isLoading: jobsLoading } = useJobs('client');
  const { data: transactions = [], isLoading: txLoading } = useTransactions();
  const loading = jobsLoading || txLoading;

  const jobs = jobList.map((j) => ({
    id: j.id,
    title: j.title,
    description: j.description,
    status: j.status,
    created_at: j.createdAt,
    scheduled_date: j.scheduledDate || null,
    expert_id: j.expertId,
  }));

  const activeJobs = jobs.filter(j => (ACTIVE_JOB_STATUSES as readonly string[]).includes(j.status));
  const completedJobs = jobs.filter(j => j.status === "completed");
  
  const heldPayments = transactions.filter(t => t.status === "held");
  const pendingPaymentJobs = jobs.filter(j => 
    j.status === "awaiting_payment" && !transactions.some(t => t.job_id === j.id && t.status === "held")
  );

  const getStatusBadge = (status: string) => {
    const label = HIRE_STATUS_LABELS[status] || status;
    const variantMap: Record<string, "default" | "secondary" | "outline"> = {
      requested: "secondary",
      quoted: "secondary",
      awaiting_payment: "default",
      confirmed: "default",
      in_progress: "default",
      pending_payout: "secondary",
      completed: "outline",
      cancelled: "secondary",
    };
    const variant = variantMap[status] || "secondary";
    return <Badge variant={variant}>{label}</Badge>;
  };

  const getPaymentStatusBadge = (status: string) => {
    const config: Record<string, { label: string; variant: "default" | "secondary" | "outline" | "destructive" }> = {
      pending: { label: "Pending", variant: "secondary" },
      held: { label: "In Escrow", variant: "default" },
      released: { label: "Released", variant: "outline" },
      refunded: { label: "Refunded", variant: "destructive" },
    };
    const { label, variant } = config[status] || { label: status, variant: "secondary" };
    return <Badge variant={variant}>{label}</Badge>;
  };

  const getJobForTransaction = (jobId: string) => jobs.find(j => j.id === jobId);

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8">
        {/* Welcome */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-foreground mb-2">
            Welcome, {profile?.full_name?.split(" ")[0]}!
          </h1>
          <p className="text-muted-foreground">
            Manage your bookings and find trusted experts
          </p>
        </div>

        {/* Payment Reminders */}
        {(pendingPaymentJobs.length > 0 || heldPayments.length > 0) && (
          <div className="space-y-3 mb-8">
            {pendingPaymentJobs.length > 0 && (
              <Card className="border-warning/50 bg-warning/5">
                <CardContent className="p-4 flex items-center gap-4">
                  <div className="h-10 w-10 rounded-lg bg-warning/10 flex items-center justify-center">
                    <AlertCircle className="h-5 w-5 text-warning" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-foreground">
                      {pendingPaymentJobs.length} job{pendingPaymentJobs.length > 1 ? "s" : ""} awaiting payment
                    </p>
                    <p className="text-sm text-muted-foreground">
                      Complete payment to confirm your booking
                    </p>
                  </div>
                  <Button size="sm" asChild>
                    <Link to={`/jobs/${pendingPaymentJobs[0].id}`}>
                      <CreditCard className="h-4 w-4 mr-2" />
                      Pay Now
                    </Link>
                  </Button>
                </CardContent>
              </Card>
            )}
            
            {heldPayments.length > 0 && (
              <Card className="border-primary/50 bg-primary/5">
                <CardContent className="p-4 flex items-center gap-4">
                  <div className="h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center">
                    <ShieldCheck className="h-5 w-5 text-primary" />
                  </div>
                  <div className="flex-1">
                    <p className="font-medium text-foreground">
                      ₦{heldPayments.reduce((sum, p) => sum + p.amount, 0).toLocaleString()} held in escrow
                    </p>
                    <p className="text-sm text-muted-foreground">
                      Held in escrow until SuqSphere admin verifies job completion and pays the expert
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        )}

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <Card>
            <CardContent className="p-6 flex items-center gap-4">
              <div className="h-12 w-12 rounded-xl bg-primary/10 flex items-center justify-center">
                <Briefcase className="h-6 w-6 text-primary" />
              </div>
              <div>
                <p className="text-2xl font-bold">{activeJobs.length}</p>
                <p className="text-sm text-muted-foreground">Active Jobs</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6 flex items-center gap-4">
              <div className="h-12 w-12 rounded-xl bg-success/10 flex items-center justify-center">
                <CheckCircle className="h-6 w-6 text-success" />
              </div>
              <div>
                <p className="text-2xl font-bold">{completedJobs.length}</p>
                <p className="text-sm text-muted-foreground">Completed</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6 flex items-center gap-4">
              <div className="h-12 w-12 rounded-xl bg-secondary/10 flex items-center justify-center">
                <CreditCard className="h-6 w-6 text-secondary-foreground" />
              </div>
              <div>
                <p className="text-2xl font-bold">{heldPayments.length}</p>
                <p className="text-sm text-muted-foreground">In Escrow</p>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6 flex items-center gap-4">
              <div className="h-12 w-12 rounded-xl bg-warning/10 flex items-center justify-center">
                <Star className="h-6 w-6 text-warning" />
              </div>
              <div>
                <p className="text-2xl font-bold">{completedJobs.length}</p>
                <p className="text-sm text-muted-foreground">Reviews Given</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Quick Actions */}
        <Card className="mb-8">
          <CardContent className="p-6">
            <div className="flex flex-col sm:flex-row gap-4">
              <Button size="lg" className="gap-2" asChild>
                <Link to="/experts">
                  <Search className="h-4 w-4" />
                  Find an Expert
                </Link>
              </Button>
              <Button size="lg" variant="outline" className="gap-2" asChild>
                <Link to="/jobs/post">
                  <Briefcase className="h-4 w-4" />
                  Post a Job
                </Link>
              </Button>
              <Button size="lg" variant="outline" className="gap-2" asChild>
                <Link to="/categories">
                  Browse Categories
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Jobs Tabs */}
        <Tabs defaultValue="active">
          <TabsList>
            <TabsTrigger value="active">Active Jobs ({activeJobs.length})</TabsTrigger>
            <TabsTrigger value="payments">Payments ({transactions.length})</TabsTrigger>
            <TabsTrigger value="completed">Completed ({completedJobs.length})</TabsTrigger>
          </TabsList>

          <TabsContent value="active" className="mt-6">
            {activeJobs.length > 0 ? (
              <div className="space-y-4">
                {activeJobs.map((job) => {
                  const hasPendingPayment = job.status === "awaiting_payment" && !transactions.some(t => t.job_id === job.id && t.status === "held");
                  const hasHeldPayment = transactions.some(t => t.job_id === job.id && t.status === "held");
                  
                  return (
                    <Card key={job.id}>
                      <CardContent className="p-6">
                        <div className="flex items-start justify-between">
                          <div>
                            <h3 className="font-semibold text-foreground mb-1">{job.title}</h3>
                            <p className="text-sm text-muted-foreground mb-3 line-clamp-2">{job.description}</p>
                            <div className="flex items-center gap-4 text-sm text-muted-foreground">
                              <span className="flex items-center gap-1">
                                <Clock className="h-4 w-4" />
                                {new Date(job.created_at).toLocaleDateString()}
                              </span>
                              {hasPendingPayment && (
                                <span className="flex items-center gap-1 text-warning">
                                  <AlertCircle className="h-4 w-4" />
                                  Payment Required
                                </span>
                              )}
                              {job.status === "pending_payout" && (
                                <span className="flex items-center gap-1 text-primary">
                                  <ShieldCheck className="h-4 w-4" />
                                  Awaiting admin payout
                                </span>
                              )}
                              {hasHeldPayment && job.status !== "pending_payout" && (
                                <span className="flex items-center gap-1 text-primary">
                                  <ShieldCheck className="h-4 w-4" />
                                  Payment Secured
                                </span>
                              )}
                            </div>
                          </div>
                          <div className="flex flex-col items-end gap-2">
                            {getStatusBadge(job.status)}
                            <div className="flex gap-2">
                              {hasPendingPayment && (
                                <Button size="sm" asChild>
                                  <Link to={`/jobs/${job.id}`}>
                                    <CreditCard className="h-4 w-4 mr-1" />
                                    Pay
                                  </Link>
                                </Button>
                              )}
                              <Button variant="outline" size="sm" asChild>
                                <Link to={`/jobs/${job.id}`}>View Details</Link>
                              </Button>
                            </div>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <div className="h-16 w-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <Briefcase className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="font-semibold text-foreground mb-2">No Active Jobs</h3>
                  <p className="text-muted-foreground mb-4">
                    You haven't booked any experts yet
                  </p>
                  <Button asChild>
                    <Link to="/experts">Find an Expert</Link>
                  </Button>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="payments" className="mt-6">
            {transactions.length > 0 ? (
              <div className="space-y-4">
                {transactions.map((tx) => {
                  const job = getJobForTransaction(tx.job_id);
                  return (
                    <Card key={tx.id}>
                      <CardContent className="p-6">
                        <div className="flex items-start justify-between">
                          <div>
                            <h3 className="font-semibold text-foreground mb-1">
                              {job?.title || "Unknown Job"}
                            </h3>
                            <div className="flex items-center gap-4 text-sm text-muted-foreground mb-2">
                              <span>₦{tx.amount.toLocaleString()}</span>
                              <span>•</span>
                              <span>{new Date(tx.created_at).toLocaleDateString()}</span>
                            </div>
                            <div className="text-xs text-muted-foreground">
                              <span>Platform fee: ₦{tx.platform_fee.toLocaleString()}</span>
                              <span className="mx-2">•</span>
                              <span>Expert receives: ₦{tx.expert_amount.toLocaleString()}</span>
                            </div>
                          </div>
                          <div className="flex flex-col items-end gap-2">
                            {getPaymentStatusBadge(tx.status)}
                            {tx.status === "held" && (
                              <span className="text-xs text-muted-foreground">Awaiting admin payout</span>
                            )}
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <div className="h-16 w-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <CreditCard className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="font-semibold text-foreground mb-2">No Payments Yet</h3>
                  <p className="text-muted-foreground">
                    Your payment history will appear here
                  </p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="completed" className="mt-6">
            {completedJobs.length > 0 ? (
              <div className="space-y-4">
                {completedJobs.map((job) => (
                  <Card key={job.id}>
                    <CardContent className="p-6">
                      <div className="flex items-start justify-between">
                        <div>
                          <h3 className="font-semibold text-foreground mb-1">{job.title}</h3>
                          <p className="text-sm text-muted-foreground">{job.description}</p>
                        </div>
                        <div className="flex gap-2">
                          <Button variant="outline" size="sm" asChild>
                            <Link to={`/jobs/${job.id}`}>View</Link>
                          </Button>
                          <Button size="sm" asChild>
                            <Link to={`/review/${job.id}`}>Leave Review</Link>
                          </Button>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <div className="h-16 w-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <CheckCircle className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="font-semibold text-foreground mb-2">No Completed Jobs</h3>
                  <p className="text-muted-foreground">
                    Your completed jobs will appear here
                  </p>
                </CardContent>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      </main>

      <Footer />
    </div>
  );
};

export default ClientDashboard;
