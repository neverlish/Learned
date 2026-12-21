export const PROPOSAL_STATUSES = ["pending", "escalated", "approved", "rejected"] as const;
export type ProposalStatus = (typeof PROPOSAL_STATUSES)[number];

export const FLAG_SEVERITIES = ["low", "medium", "high"] as const;
export type FlagSeverity = (typeof FLAG_SEVERITIES)[number];

export const FLAG_STATUSES = ["open", "resolved", "dismissed"] as const;
export type FlagStatus = (typeof FLAG_STATUSES)[number];
