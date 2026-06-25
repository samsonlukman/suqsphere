import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { suqsphereApi } from "@/integrations/suqsphere/client";
import { toast } from "sonner";
import {
  DollarSign,
  Users,
  Briefcase,
  ShieldCheck,
  Clock,
  CheckCircle,
  XCircle,
  Loader2,
  ArrowUpRight,
  RefreshCw,
} from "lucide-react";
import { format } from "date-fns";
import { HIRE_STATUS_LABELS } from "@/lib/hireStatus";

interface Transaction {
  id: string;
  job_id: string;
  client_id: string;
  expert_id: string;
  amount: number;
  platform_fee: number;
  expert_amount: number;
  status: string;
  paystack_reference: string | null;
  release_reason: string | null;
  created_at: string;
  updated_at: string;
  type?: "legacy" | "milestone";
  milestone_id?: string;
  milestone_title?: string;
  job_title?: string;
}

interface Job {
  id: string;
  title: string;
  status: string;
  client_id: string;
  expert_id: string;
  created_at: string;
}

interface Profile {
  id: string;
  full_name: string;
  email: string | null;
  user_type: string;
}

const AdminDashboard = () => {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [pendingMilestonePayouts, setPendingMilestonePayouts] = useState<Transaction[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [profiles, setProfiles] = useState<Record<string, Profile>>({});
  const [loading, setLoading] = useState(true);
  const [actionDialog, setActionDialog] = useState<{
    open: boolean;
    transaction: Transaction | null;
    action: "release" | "refund" | null;
  }>({ open: false, transaction: null, action: null });
  const [reason, setReason] = useState("");
  const [processing, setProcessing] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const data = await suqsphereApi.adminOverview() as {
        transactions: Transaction[];
        pending_milestone_payouts?: Transaction[];
        jobs: Job[];
        users: Profile[];
      };
      setTransactions(data.transactions || []);
      setPendingMilestonePayouts(data.pending_milestone_payouts || []);
      setJobs(data.jobs || []);
      const profileMap: Record<string, Profile> = {};
      (data.users || []).forEach((p) => { profileMap[p.id] = p; });
      setProfiles(profileMap);
    } catch (error) {
      console.error("Error fetching admin data:", error);
      toast.error("Failed to load admin data");
    } finally {
      setLoading(false);
    }
  };

  const handleMilestoneRelease = async (milestoneId: string) => {
    setProcessing(true);
    try {
      await suqsphereApi.milestoneRelease(milestoneId);
      toast.success("Milestone payout released to expert");
      fetchData();
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : "Failed to release milestone payout");
    } finally {
      setProcessing(false);
    }
  };

  const handleAction = async () => {
    if (!actionDialog.transaction || !actionDialog.action) return;

    setProcessing(true);
    try {
      await suqsphereApi.paystackRelease(actionDialog.transaction.job_id, actionDialog.action);
      toast.success(`Payment ${actionDialog.action}d successfully`);
      setActionDialog({ open: false, transaction: null, action: null });
      setReason("");
      fetchData();
    } catch (error: any) {
      toast.error(error.message || `Failed to ${actionDialog.action} payment`);
    } finally {
      setProcessing(false);
    }
  };

  const getStatusBadge = (status: string) => {
    const config: Record<string, { label: string; variant: "default" | "secondary" | "outline" | "destructive" }> = {
      pending: { label: "Pending", variant: "secondary" },
      held: { label: "Held in Escrow", variant: "default" },
      released: { label: "Released", variant: "outline" },
      refunded: { label: "Refunded", variant: "destructive" },
    };
    const { label, variant } = config[status] || { label: status, variant: "secondary" };
    return <Badge variant={variant}>{label}</Badge>;
  };

  const getJobStatusBadge = (status: string) => {
    const label = HIRE_STATUS_LABELS[status] || status;
    const variantMap: Record<string, "default" | "secondary" | "outline" | "destructive"> = {
      requested: "secondary",
      quoted: "secondary",
      awaiting_payment: "default",
      confirmed: "default",
      in_progress: "default",
      pending_payout: "secondary",
      completed: "outline",
      cancelled: "destructive",
    };
    const variant = variantMap[status] || "secondary";
    return <Badge variant={variant}>{label}</Badge>;
  };

  // Stats
  const heldTransactions = transactions.filter((t) => t.status === "held");
  const pendingPayouts = [
    ...heldTransactions,
    ...pendingMilestonePayouts,
  ];
  const totalHeld = pendingPayouts.reduce((sum, t) => sum + t.amount, 0);
  const totalReleased = transactions.filter((t) => t.status === "released").reduce((sum, t) => sum + t.expert_amount, 0);
  const totalRefunded = transactions.filter((t) => t.status === "refunded").reduce((sum, t) => sum + t.amount, 0);
  const totalPlatformFees = transactions.filter((t) => t.status === "released").reduce((sum, t) => sum + t.platform_fee, 0);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-foreground mb-2">Admin Dashboard</h1>
            <p className="text-muted-foreground">Manage escrow payments and platform operations</p>
          </div>
          <Button variant="outline" onClick={fetchData}>
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-xl bg-warning/10 flex items-center justify-center">
                  <Clock className="h-6 w-6 text-warning" />
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Held in Escrow</p>
                  <p className="text-2xl font-bold">₦{totalHeld.toLocaleString()}</p>
                  <p className="text-xs text-muted-foreground">{pendingPayouts.length} awaiting release</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-xl bg-success/10 flex items-center justify-center">
                  <CheckCircle className="h-6 w-6 text-success" />
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Released to Experts</p>
                  <p className="text-2xl font-bold">₦{totalReleased.toLocaleString()}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-xl bg-destructive/10 flex items-center justify-center">
                  <XCircle className="h-6 w-6 text-destructive" />
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Refunded</p>
                  <p className="text-2xl font-bold">₦{totalRefunded.toLocaleString()}</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="h-12 w-12 rounded-xl bg-primary/10 flex items-center justify-center">
                  <DollarSign className="h-6 w-6 text-primary" />
                </div>
                <div>
                  <p className="text-sm text-muted-foreground">Platform Fees Earned</p>
                  <p className="text-2xl font-bold">₦{totalPlatformFees.toLocaleString()}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs defaultValue="escrow">
          <TabsList>
            <TabsTrigger value="escrow">Pending Payouts ({pendingPayouts.length})</TabsTrigger>
            <TabsTrigger value="all-transactions">All Transactions ({transactions.length})</TabsTrigger>
            <TabsTrigger value="jobs">Jobs ({jobs.length})</TabsTrigger>
          </TabsList>

          <TabsContent value="escrow" className="mt-6">
            {pendingPayouts.length > 0 ? (
              <Card>
                <CardContent className="p-0">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Date</TableHead>
                        <TableHead>Job</TableHead>
                        <TableHead>Client</TableHead>
                        <TableHead>Expert</TableHead>
                        <TableHead>Amount</TableHead>
                        <TableHead>Platform Fee</TableHead>
                        <TableHead>Expert Receives</TableHead>
                        <TableHead>Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {pendingMilestonePayouts.map((tx) => (
                        <TableRow key={`ms-${tx.id}`}>
                          <TableCell>{format(new Date(tx.created_at), "MMM d, yyyy")}</TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{tx.job_title || "Job"}</p>
                              {tx.milestone_title && (
                                <p className="text-xs text-muted-foreground">{tx.milestone_title}</p>
                              )}
                            </div>
                          </TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{profiles[tx.client_id]?.full_name || "Unknown"}</p>
                              <p className="text-xs text-muted-foreground">{profiles[tx.client_id]?.email}</p>
                            </div>
                          </TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{profiles[tx.expert_id]?.full_name || "Unknown"}</p>
                              <p className="text-xs text-muted-foreground">{profiles[tx.expert_id]?.email}</p>
                            </div>
                          </TableCell>
                          <TableCell>₦{tx.amount.toLocaleString()}</TableCell>
                          <TableCell>₦{tx.platform_fee.toLocaleString()}</TableCell>
                          <TableCell className="font-medium text-primary">₦{tx.expert_amount.toLocaleString()}</TableCell>
                          <TableCell>
                            <div className="flex gap-2">
                              <Button
                                size="sm"
                                disabled={processing}
                                onClick={() => tx.milestone_id && handleMilestoneRelease(tx.milestone_id)}
                              >
                                Release
                              </Button>
                              <Button size="sm" variant="outline" asChild>
                                <Link to={`/jobs/${tx.job_id}/release-payment`}>
                                  <ArrowUpRight className="h-4 w-4" />
                                </Link>
                              </Button>
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                      {heldTransactions.map((tx) => (
                        <TableRow key={`legacy-${tx.id}`}>
                          <TableCell>{format(new Date(tx.created_at), "MMM d, yyyy")}</TableCell>
                          <TableCell className="font-medium">Full job escrow</TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{profiles[tx.client_id]?.full_name || "Unknown"}</p>
                              <p className="text-xs text-muted-foreground">{profiles[tx.client_id]?.email}</p>
                            </div>
                          </TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{profiles[tx.expert_id]?.full_name || "Unknown"}</p>
                              <p className="text-xs text-muted-foreground">{profiles[tx.expert_id]?.email}</p>
                            </div>
                          </TableCell>
                          <TableCell>₦{tx.amount.toLocaleString()}</TableCell>
                          <TableCell>₦{tx.platform_fee.toLocaleString()}</TableCell>
                          <TableCell className="font-medium text-primary">₦{tx.expert_amount.toLocaleString()}</TableCell>
                          <TableCell>
                            <div className="flex gap-2">
                              <Button
                                size="sm"
                                onClick={() => setActionDialog({ open: true, transaction: tx, action: "release" })}
                              >
                                Release
                              </Button>
                              <Button
                                size="sm"
                                variant="destructive"
                                onClick={() => setActionDialog({ open: true, transaction: tx, action: "refund" })}
                              >
                                Refund
                              </Button>
                              <Button size="sm" variant="outline" asChild>
                                <Link to={`/jobs/${tx.job_id}/release-payment`}>
                                  <ArrowUpRight className="h-4 w-4" />
                                </Link>
                              </Button>
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            ) : (
              <Card>
                <CardContent className="p-12 text-center">
                  <ShieldCheck className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="font-semibold text-foreground mb-2">No Payments Awaiting Release</h3>
                  <p className="text-muted-foreground">All milestone and escrow payouts have been processed</p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="all-transactions" className="mt-6">
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Date</TableHead>
                      <TableHead>Reference</TableHead>
                      <TableHead>Client</TableHead>
                      <TableHead>Expert</TableHead>
                      <TableHead>Amount</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Reason</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {transactions.map((tx) => (
                      <TableRow key={tx.id}>
                        <TableCell>{format(new Date(tx.created_at), "MMM d, yyyy")}</TableCell>
                        <TableCell className="font-mono text-xs">{tx.paystack_reference || "-"}</TableCell>
                        <TableCell>{profiles[tx.client_id]?.full_name || "Unknown"}</TableCell>
                        <TableCell>{profiles[tx.expert_id]?.full_name || "Unknown"}</TableCell>
                        <TableCell>₦{tx.amount.toLocaleString()}</TableCell>
                        <TableCell>{getStatusBadge(tx.status)}</TableCell>
                        <TableCell className="max-w-[200px] truncate">{tx.release_reason || "-"}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="jobs" className="mt-6">
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Date</TableHead>
                      <TableHead>Title</TableHead>
                      <TableHead>Client</TableHead>
                      <TableHead>Expert</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {jobs.map((job) => (
                      <TableRow key={job.id}>
                        <TableCell>{format(new Date(job.created_at), "MMM d, yyyy")}</TableCell>
                        <TableCell className="font-medium">{job.title}</TableCell>
                        <TableCell>{profiles[job.client_id]?.full_name || "Unknown"}</TableCell>
                        <TableCell>{profiles[job.expert_id]?.full_name || "Unknown"}</TableCell>
                        <TableCell>{getJobStatusBadge(job.status)}</TableCell>
                        <TableCell>
                          <div className="flex gap-2">
                            {job.status === "pending_payout" && (
                              <Button size="sm" asChild>
                                <Link to={`/jobs/${job.id}/release-payment`}>Release payout</Link>
                              </Button>
                            )}
                            <Button size="sm" variant="outline" asChild>
                              <Link to={`/jobs/${job.id}`}>View Details</Link>
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>

      <Footer />

      {/* Action Dialog */}
      <Dialog open={actionDialog.open} onOpenChange={(open) => !processing && setActionDialog({ open, transaction: null, action: null })}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {actionDialog.action === "release" ? "Release Payment" : "Refund Payment"}
            </DialogTitle>
            <DialogDescription>
              {actionDialog.action === "release"
                ? `This will release ₦${actionDialog.transaction?.expert_amount.toLocaleString()} to the expert.`
                : `This will refund ₦${actionDialog.transaction?.amount.toLocaleString()} to the client.`}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">Reason (optional)</label>
              <Textarea
                placeholder={`Enter reason for ${actionDialog.action}...`}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setActionDialog({ open: false, transaction: null, action: null })} disabled={processing}>
              Cancel
            </Button>
            <Button
              onClick={handleAction}
              disabled={processing}
              variant={actionDialog.action === "refund" ? "destructive" : "default"}
            >
              {processing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin mr-2" />
                  Processing...
                </>
              ) : (
                `Confirm ${actionDialog.action === "release" ? "Release" : "Refund"}`
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;
