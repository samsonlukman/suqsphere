import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { suqsphereApi, QuoteRow, MilestoneRow } from "@/integrations/suqsphere/client";
import { useNigeriaServiceGate } from "@/hooks/useNigeriaServiceGate";
import { getQuotePanelIntro } from "@/lib/hireStatus";
import { toast } from "sonner";
import { Loader2, FileText, CheckCircle, XCircle, Plus, Trash2 } from "lucide-react";

interface QuotePanelProps {
  jobId: string;
  isExpert: boolean;
  isClient: boolean;
  isOpenJob?: boolean;
  status: string;
  pendingQuote?: QuoteRow | null;
  viewerQuote?: QuoteRow | null;
  viewerCanQuote?: boolean;
  pendingQuotes?: QuoteRow[];
  acceptedQuote?: QuoteRow | null;
  milestones?: MilestoneRow[];
  paymentSummary?: {
    quote_amount: number;
    platform_fee: number;
    total_due: number;
    fee_rate: number;
    milestone_id?: string;
    milestone_title?: string;
  } | null;
  onUpdated: () => void;
}

const emptyMilestone = () => ({ title: "", amount: "" });

function MilestoneList({ items }: { items: MilestoneRow[] }) {
  if (!items.length) return null;
  return (
    <div className="space-y-1 mt-2">
      {items.map((m) => (
        <div key={m.id || m.title} className="flex items-center justify-between py-2 border-b last:border-0 text-sm">
          <div>
            <p className="font-medium">{m.title}</p>
            {m.status && (
              <p className="text-xs text-muted-foreground capitalize">{m.status.replace(/_/g, " ")}</p>
            )}
          </div>
          <span className="font-semibold">₦{Number(m.amount).toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
}

export function QuotePanel({
  jobId,
  isExpert,
  isClient,
  isOpenJob,
  status,
  pendingQuote,
  viewerQuote,
  viewerCanQuote,
  pendingQuotes = [],
  acceptedQuote,
  milestones = [],
  paymentSummary,
  onUpdated,
}: QuotePanelProps) {
  const { blockIfNeeded, allowed: nigeriaAllowed, message: nigeriaMessage } = useNigeriaServiceGate();
  const [message, setMessage] = useState("");
  const [draftMilestones, setDraftMilestones] = useState([emptyMilestone(), emptyMilestone()]);
  const [loading, setLoading] = useState(false);

  const displayQuote = acceptedQuote
    || (isClient && !isOpenJob ? pendingQuote : null)
    || (isExpert && !isOpenJob ? pendingQuote : null)
    || (isExpert && viewerQuote ? viewerQuote : null);
  const jobMilestones = milestones.length ? milestones : displayQuote?.milestones || [];
  const allMilestonesPaidOut = jobMilestones.length > 0
    && jobMilestones.every((m) => m.status === "paid_out");
  const terminalStatus = ["completed", "cancelled"].includes(status);
  const canExpertQuote = !isClient
    && (viewerCanQuote ?? (isExpert && !viewerQuote))
    && ["requested", "quoted", "awaiting_payment"].includes(status)
    && !acceptedQuote;
  const canClientAct = isClient && pendingQuote && status === "quoted" && !isOpenJob;
  const showProposals = isClient && isOpenJob && pendingQuotes.length > 0 && !acceptedQuote && !terminalStatus;
  const waitingForProposals = isClient && isOpenJob && !showProposals && !acceptedQuote && !terminalStatus;

  const quoteIntro = getQuotePanelIntro({
    status,
    isClient,
    isExpert,
    isOpenJob,
    acceptedQuote: !!acceptedQuote,
    canExpertQuote,
    hasViewerQuote: !!(viewerQuote || displayQuote),
    allMilestonesPaidOut,
  });

  const panelTitle = terminalStatus
    ? "Job summary"
    : isOpenJob && !acceptedQuote
      ? "Proposals"
      : "Price quote";

  const updateMilestone = (index: number, field: "title" | "amount", value: string) => {
    setDraftMilestones((prev) => prev.map((m, i) => (i === index ? { ...m, [field]: value } : m)));
  };

  const addMilestone = () => setDraftMilestones((prev) => [...prev, emptyMilestone()]);
  const removeMilestone = (index: number) => {
    if (draftMilestones.length <= 1) return;
    setDraftMilestones((prev) => prev.filter((_, i) => i !== index));
  };

  const sendQuote = async () => {
    if (blockIfNeeded()) return;

    const parsed = draftMilestones
      .map((m, idx) => ({
        title: m.title.trim(),
        amount: parseFloat(m.amount),
        sort_order: idx,
      }))
      .filter((m) => m.title && m.amount >= 100);

    if (parsed.length < 1) {
      toast.error("Add at least one milestone with title and amount (min ₦100)");
      return;
    }

    setLoading(true);
    try {
      await suqsphereApi.sendQuote(jobId, { message, milestones: parsed, quote_type: "job" });
      toast.success("Proposal sent to client");
      setMessage("");
      setDraftMilestones([emptyMilestone(), emptyMilestone()]);
      onUpdated();
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Failed to send proposal");
    } finally {
      setLoading(false);
    }
  };

  const quoteAction = async (quoteId: string, action: "accept" | "reject") => {
    setLoading(true);
    try {
      await suqsphereApi.quoteAction(jobId, quoteId, action);
      toast.success(
        action === "accept"
          ? "Proposal accepted — fund the first milestone to begin"
          : "Proposal declined"
      );
      onUpdated();
    } catch (e: unknown) {
      toast.error(e instanceof Error ? e.message : "Action failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-lg flex items-center gap-2">
          <FileText className="h-5 w-5" />
          {panelTitle}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">{quoteIntro}</p>

        {waitingForProposals && (
          <p className="text-sm text-muted-foreground italic">
            No proposals yet. Matching experts can send proposals with milestones.
          </p>
        )}

        {showProposals &&
          pendingQuotes.map((q) => (
            <div key={q.id} className="p-4 rounded-lg border bg-muted/30 space-y-2">
              <p className="font-semibold">{q.expert_name || `Expert #${q.expert_id}`}</p>
              <p className="text-lg font-bold">₦{Number(q.amount).toLocaleString()} total</p>
              {q.message && <p className="text-sm text-muted-foreground">{q.message}</p>}
              <MilestoneList items={q.milestones || []} />
              <p className="text-xs text-muted-foreground">Client pays +5% fee per milestone</p>
              <div className="flex gap-2 pt-2">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => quoteAction(q.id, "reject")}
                  disabled={loading}
                >
                  <XCircle className="h-4 w-4 mr-2" />
                  Decline
                </Button>
                <Button className="flex-1" onClick={() => quoteAction(q.id, "accept")} disabled={loading}>
                  <CheckCircle className="h-4 w-4 mr-2" />
                  Accept
                </Button>
              </div>
            </div>
          ))}

        {displayQuote && !showProposals && (
          <div className="p-4 rounded-lg border bg-muted/30 space-y-2">
            {isExpert && viewerQuote && (
              <p className="text-xs font-semibold text-primary">Your proposal</p>
            )}
            {displayQuote.expert_name && (
              <p className="font-semibold">{displayQuote.expert_name}</p>
            )}
            <div className="flex items-center justify-between">
              <span className="font-semibold text-lg">₦{Number(displayQuote.amount).toLocaleString()} total</span>
              <Badge variant={displayQuote.status === "accepted" ? "default" : "secondary"}>
                {displayQuote.status}
              </Badge>
            </div>
            {displayQuote.message && (
              <p className="text-sm text-muted-foreground">{displayQuote.message}</p>
            )}
            <MilestoneList items={jobMilestones} />
          </div>
        )}

        {paymentSummary && status === "awaiting_payment" && isClient && (
          <div className="p-3 bg-primary/10 rounded-lg text-sm">
            <p className="font-medium">Ready to pay</p>
            <p className="text-muted-foreground">
              Fund milestone: {paymentSummary.milestone_title || "Next"} —{" "}
              <strong>₦{paymentSummary.total_due.toLocaleString()}</strong> (incl. 5% fee)
            </p>
          </div>
        )}

        {paymentSummary && status === "awaiting_payment" && isExpert && (
          <div className="p-3 bg-muted rounded-lg text-sm">
            <p className="font-medium">Awaiting client payment</p>
            <p className="text-muted-foreground">
              The client needs to fund the next milestone (₦{paymentSummary.total_due.toLocaleString()}) before you can proceed.
            </p>
          </div>
        )}

        {canExpertQuote && (
          <div className="space-y-3 pt-2 border-t">
            {!nigeriaAllowed && (
              <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900">
                {nigeriaMessage}
              </div>
            )}
            <Label>Milestones</Label>
            {draftMilestones.map((m, idx) => (
              <div key={idx} className="flex gap-2 items-center">
                <Input
                  className="flex-1"
                  placeholder={`Milestone ${idx + 1} title`}
                  value={m.title}
                  onChange={(e) => updateMilestone(idx, "title", e.target.value)}
                />
                <Input
                  className="w-28"
                  type="number"
                  min={100}
                  placeholder="₦"
                  value={m.amount}
                  onChange={(e) => updateMilestone(idx, "amount", e.target.value)}
                />
                {draftMilestones.length > 1 && (
                  <Button type="button" variant="ghost" size="icon" onClick={() => removeMilestone(idx)}>
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                )}
              </div>
            ))}
            <Button type="button" variant="link" className="px-0" onClick={addMilestone}>
              <Plus className="h-4 w-4 mr-1" />
              Add milestone
            </Button>
            <div className="space-y-2">
              <Label htmlFor="quote-msg">Notes (optional)</Label>
              <Textarea
                id="quote-msg"
                placeholder="What's included, parts, visit details..."
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                rows={3}
              />
            </div>
            <Button onClick={sendQuote} disabled={loading || !nigeriaAllowed} className="w-full">
              {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              Send proposal
            </Button>
          </div>
        )}

        {canClientAct && pendingQuote && (
          <div className="flex gap-2 pt-2 border-t">
            <Button
              className="flex-1"
              onClick={() => quoteAction(pendingQuote.id, "accept")}
              disabled={loading}
            >
              <CheckCircle className="h-4 w-4 mr-2" />
              Accept quote
            </Button>
            <Button
              variant="outline"
              className="flex-1"
              onClick={() => quoteAction(pendingQuote.id, "reject")}
              disabled={loading}
            >
              <XCircle className="h-4 w-4 mr-2" />
              Decline
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
