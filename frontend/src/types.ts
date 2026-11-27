export type Role = "shareholder" | "proxy" | "secretary" | "auditor";

export interface Person {
  id: number;
  code: string;
  name: string;
  role: Role;
}

export interface RegisterEntry {
  person: Person;
  share_class: string;
  shares: number;
}

export interface Proposal {
  id: number;
  code: string;
  title: string;
  detail: string;
  eligible_classes: string;
  pass_rule: string;
  deadline: string;
  status: "open" | "sealed";
  sealed_at?: string | null;
}

export interface Recusal {
  id: number;
  person_id: number;
  person_code: string;
  person_name: string;
  shares: number;
  reason: string;
  version: number;
  effective_at: string;
}

export interface Delegation {
  id: number;
  proposal_id: number;
  shareholder: Person;
  proxy: Person;
  shares: number;
  status: "pending" | "confirmed" | "revoked";
  confirmed_at?: string | null;
  revoked_at?: string | null;
  created_at: string;
}

export interface Credential {
  id: number;
  token: string;
  proposal_id: number;
  shareholder_id: number;
  holder_id: number;
  holder_name: string;
  shares: number;
  status: "issued" | "voided";
  voided_at?: string | null;
  void_reason?: string | null;
  created_at: string;
}

export type Choice = "for" | "against" | "abstain";

export interface Ballot {
  id: number;
  proposal_id: number;
  shareholder_id: number;
  voter_id: number;
  credential_id?: number | null;
  delegation_id?: number | null;
  mode: "credential" | "online";
  choice: Choice;
  shares: number;
  status: "active" | "withdrawn" | "late_rejected";
  rejected_reason?: string | null;
  submitted_at: string;
  resolved_at?: string | null;
}

export interface TallySnapshot {
  proposal_id: number;
  version: number;
  trigger: string;
  status: "open" | "sealed";
  eligible_total: number;
  recused_shares: number;
  absent_shares: number;
  attending_base: number;
  active_shares: number;
  for_shares: number;
  against_shares: number;
  abstain_shares: number;
  participating_shares: number;
  passed: boolean | null;
  rule: string;
  generated_at: string;
}

export interface TallyVersion {
  id: number;
  version: number;
  trigger: string;
  snapshot: TallySnapshot;
  created_at: string;
}

export interface ShareView {
  proposal_id: number;
  shareholder_id: number;
  register_shares: number;
  recused_shares: number;
  attending: boolean;
  delegated_confirmed: number;
  self_available: number;
  proxy_available_breakdown: Array<{
    proxy_id: number;
    proxy_code: string;
    proxy_name: string;
    delegated_shares: number;
    used_shares: number;
    available: number;
  }>;
  self_used: number;
  proxy_used_breakdown: Array<{ proxy_code: string; used_shares: number }>;
}

export interface Note {
  id: number;
  proposal_id?: number | null;
  recipient_id?: number | null;
  title: string;
  body: string;
  created_at: string;
}

export interface Denial {
  id: number;
  proposal_id?: number | null;
  actor_id?: number | null;
  endpoint: string;
  payload_json: string;
  reason_code: string;
  reason_detail: string;
  created_at: string;
}

export interface ReviewCase {
  id: number;
  proposal_id: number;
  requester_id: number;
  title: string;
  detail: string;
  status: "open" | "resolved";
  resolution?: string | null;
  created_at: string;
  resolved_at?: string | null;
}

export interface LedgerRow {
  voter_id: number;
  voter_code: string;
  voter_name: string;
  shareholder_id: number;
  shareholder_code: string;
  used_shares: number;
}
