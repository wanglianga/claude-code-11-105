import type {
  Ballot,
  Choice,
  Credential,
  Delegation,
  Denial,
  LedgerRow,
  Note,
  Person,
  Proposal,
  Recusal,
  RegisterEntry,
  ReviewCase,
  ShareView,
  TallySnapshot,
  TallyVersion,
} from "./types";

const TOKEN_KEY = "vote_demo_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const resp = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await resp.text();
  const data = text ? JSON.parse(text) : null;
  if (!resp.ok) {
    throw new ApiError(resp.status, data?.detail ?? `HTTP ${resp.status}`);
  }
  return data as T;
}

export const api = {
  login: (code: string, password: string) =>
    request<{ token: string; person: Person }>("POST", "/api/auth/login", { code, password }),
  me: () => request<Person>("GET", "/api/auth/me"),
  register: () => request<RegisterEntry[]>("GET", "/api/register"),
  persons: () => request<Person[]>("GET", "/api/persons"),
  proposals: () => request<Proposal[]>("GET", "/api/proposals"),
  recusals: (pid: number) => request<Recusal[]>("GET", `/api/proposals/${pid}/recusals`),
  recusalLogs: (pid: number) =>
    request<
      Array<{ id: number; old_version: number; new_version: number; change: Record<string, unknown> }>
    >("GET", `/api/proposals/${pid}/recusal-logs`),
  attendance: (pid: number) =>
    request<Array<{ person_id: number; code: string; name: string; role: string }>>(
      "GET",
      `/api/proposals/${pid}/attendance`,
    ),
  shareView: (pid: number, personCode: string) =>
    request<ShareView>("GET", `/api/proposals/${pid}/share-view?person_code=${personCode}`),
  tally: (pid: number) => request<TallySnapshot>("GET", `/api/proposals/${pid}/tally`),
  tallyVersions: (pid: number) =>
    request<TallyVersion[]>("GET", `/api/proposals/${pid}/tally-versions`),

  createDelegation: (proposal_id: number, proxy_code: string, shares: number) =>
    request<Delegation>("POST", "/api/delegations", { proposal_id, proxy_code, shares }),
  confirmDelegation: (delegation_id: number) =>
    request<Delegation>("POST", "/api/delegations/confirm", { delegation_id }),
  revokeDelegation: (delegation_id: number) =>
    request<Delegation>("POST", "/api/delegations/revoke", { delegation_id }),
  delegations: () => request<Delegation[]>("GET", "/api/delegations"),

  issueCredential: (proposal_id: number, holder_code: string, shares: number) =>
    request<Credential>("POST", "/api/credentials/issue", { proposal_id, holder_code, shares }),
  voidCredential: (credential_id: number, reason: string) =>
    request<Credential>("POST", "/api/credentials/void", { credential_id, reason }),
  credentials: () => request<Credential[]>("GET", "/api/credentials"),

  voteCredential: (token: string, choice: Choice) =>
    request<Ballot>("POST", "/api/votes/credential", { token, choice }),
  voteOnline: (proposal_id: number, shareholder_code: string, choice: Choice, shares: number) =>
    request<Ballot>("POST", "/api/votes/online", {
      proposal_id,
      shareholder_code,
      choice,
      shares,
    }),
  ballots: (proposal_id?: number) =>
    request<Ballot[]>("GET", `/api/ballots${proposal_id ? `?proposal_id=${proposal_id}` : ""}`),

  upsertRecusal: (proposal_id: number, person_code: string, shares: number, reason?: string) =>
    request<Recusal>("POST", "/api/secretary/recusals/upsert", {
      proposal_id,
      person_code,
      shares,
      reason,
    }),
  removeRecusal: (proposal_id: number, person_code: string) =>
    request<{ ok: boolean }>("POST", "/api/secretary/recusals/remove", {
      proposal_id,
      person_code,
    }),
  approveAttendance: (proposal_id: number, person_codes: string[]) =>
    request<{ ok: boolean }>("POST", "/api/secretary/attendance", {
      proposal_id,
      person_codes,
    }),
  adjustDeadline: (proposal_id: number, new_deadline: string) =>
    request<Proposal>("POST", "/api/secretary/deadline", { proposal_id, new_deadline }),
  seal: (proposal_id: number) =>
    request<TallySnapshot>("POST", "/api/secretary/seal", { proposal_id }),

  createReview: (proposal_id: number, title: string, detail: string) =>
    request<ReviewCase>("POST", "/api/reviews", { proposal_id, title, detail }),
  resolveReview: (case_id: number, resolution: string) =>
    request<ReviewCase>("POST", "/api/reviews/resolve", { case_id, resolution }),
  reviews: () => request<ReviewCase[]>("GET", "/api/reviews"),

  notes: (proposal_id?: number) =>
    request<Note[]>("GET", `/api/notes${proposal_id ? `?proposal_id=${proposal_id}` : ""}`),
  denials: (proposal_id?: number) =>
    request<Denial[]>("GET", `/api/denials${proposal_id ? `?proposal_id=${proposal_id}` : ""}`),
  auditBallots: (proposal_id: number) =>
    request<Ballot[]>("GET", `/api/audit/ballots?proposal_id=${proposal_id}`),
  auditLedger: (proposal_id: number) =>
    request<LedgerRow[]>("GET", `/api/audit/ledger?proposal_id=${proposal_id}`),
  auditDenials: (proposal_id?: number) =>
    request<Denial[]>("GET", `/api/audit/denials${proposal_id ? `?proposal_id=${proposal_id}` : ""}`),
};
