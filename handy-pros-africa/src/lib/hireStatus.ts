/** Shared artisan hire status labels — keep in sync with mobile hireConstants.js */

export const HIRE_STATUS_LABELS: Record<string, string> = {
  requested: 'Awaiting quote',
  quoted: 'Quote received',
  awaiting_payment: 'Fund next milestone',
  confirmed: 'Funded — ready to start',
  in_progress: 'In Progress',
  pending_payout: 'Awaiting payout',
  completed: 'Completed',
  cancelled: 'Cancelled',
};

export function getQuotePanelIntro(ctx: {
  status: string;
  isClient: boolean;
  isExpert: boolean;
  isOpenJob?: boolean;
  acceptedQuote?: boolean;
  canExpertQuote?: boolean;
  hasViewerQuote?: boolean;
  allMilestonesPaidOut?: boolean;
}): string {
  const {
    status,
    isClient,
    isExpert,
    isOpenJob,
    acceptedQuote,
    canExpertQuote,
    hasViewerQuote,
    allMilestonesPaidOut,
  } = ctx;

  if (status === 'completed') {
    if (isClient) return 'This job is complete. Leave a review for the expert below.';
    if (isExpert) return 'This job is complete. All milestone payments have been released to your wallet.';
    return 'This job is complete.';
  }
  if (status === 'cancelled') {
    return 'This job was cancelled. No further proposals or payments apply.';
  }
  if (status === 'pending_payout') {
    if (isClient) {
      return 'The expert finished a milestone. SuqSphere admin is releasing payment. You will fund the next milestone once payout is complete.';
    }
    if (isExpert) {
      return 'You marked a milestone complete. Admin will release payment to your wallet. The client funds the next phase before you continue.';
    }
    return 'Milestone complete — awaiting admin payout.';
  }
  if (acceptedQuote) {
    if (status === 'awaiting_payment') {
      if (isClient) return 'Fund the next milestone from your wallet to unlock the next phase (+ 5% platform fee).';
      if (isExpert) return 'Waiting for the client to fund the next milestone before you can start the next phase.';
      return 'Awaiting client payment for the next milestone.';
    }
    if (status === 'confirmed') {
      if (isExpert) return 'Milestone funded and held in escrow. Tap Start job when ready, then mark the milestone complete when finished.';
      if (isClient) return 'Payment is in escrow for the current milestone. The expert will start work shortly.';
      return 'Milestone funded — work can begin.';
    }
    if (status === 'in_progress') {
      if (isExpert && allMilestonesPaidOut) {
        return 'All milestones are paid out. Mark the job complete to close it.';
      }
      if (isExpert) return 'Work in progress. Mark the current milestone complete when finished.';
      if (isClient) return 'The expert is working on the current milestone. Funds stay in escrow until admin releases after completion.';
      return 'Work in progress.';
    }
    if (isClient) return 'Proposal accepted. Fund each milestone in order as work progresses (+ 5% fee per milestone).';
    if (isExpert) return 'Your proposal was accepted. Work begins after the client funds each milestone.';
    return 'Proposal accepted.';
  }
  if (canExpertQuote) {
    return isOpenJob
      ? 'Send a proposal with milestones. The client funds each milestone (+ 5% fee) from their wallet. Admin pays you per milestone after you mark it complete.'
      : 'Add milestone pricing for this booking. The client will review and fund each milestone (+ 5% fee) before work begins.';
  }
  if (isClient && isOpenJob) {
    return 'Compare proposals from experts. Chat before accepting. No price is set until you accept a proposal.';
  }
  if (isClient) {
    return 'The expert will propose milestones and costs. Accept their proposal, then fund each milestone from your wallet.';
  }
  if (isExpert && hasViewerQuote) {
    return 'Your proposal has been sent. Waiting for the client to accept and fund the first milestone.';
  }
  if (isExpert) return 'No action needed on your quote right now.';
  return 'Price is agreed via expert proposals before work begins.';
}

export function jobRoleForUser(
  job: { clientId: string; expertId: string; viewerIsClient?: boolean; viewerIsExpert?: boolean },
  userId?: string | null,
) {
  if (job.viewerIsClient != null || job.viewerIsExpert != null) {
    return {
      isClient: !!job.viewerIsClient,
      isExpert: !!job.viewerIsExpert,
    };
  }
  if (!userId) return { isClient: false, isExpert: false };
  const id = String(userId);
  return {
    isClient: String(job.clientId) === id,
    isExpert: String(job.expertId) === id,
  };
}

export const ACTIVE_JOB_STATUSES = [
  'requested',
  'quoted',
  'awaiting_payment',
  'confirmed',
  'in_progress',
  'pending_payout',
] as const;

export const PENDING_QUOTE_STATUSES = ['requested', 'quoted', 'awaiting_payment'] as const;
