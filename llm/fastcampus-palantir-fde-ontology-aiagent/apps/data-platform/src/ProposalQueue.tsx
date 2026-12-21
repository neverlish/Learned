import { useCallback, useEffect, useState } from "react";
import { Button, Callout, Icon, Spinner, Tag } from "@blueprintjs/core";

type Proposal = {
  id: string | number;
  type: string;
  target_id: string;
  params: unknown;
  rationale: string;
  status: string;
  proposed_by: string;
  proposed_at: string;
};

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) {
    const body = await response.json().catch(() => ({})) as { error?: string };
    throw new Error(body.error ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

function formatDate(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

function formatParams(value: unknown): string {
  if (typeof value === "string") return value;
  try { return JSON.stringify(value, null, 2); }
  catch { return String(value); }
}

export default function ProposalQueue() {
  const [proposals, setProposals] = useState<Proposal[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const refresh = useCallback(async () => {
    setLoadError("");
    try {
      const result = await request<{ data: Proposal[] }>("/api/objects/proposal/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filters: [{ property: "status", op: "eq", value: "pending" }], limit: 500 }),
      });
      setProposals(result.data);
      setErrors({});
    } catch (cause) {
      setLoadError(cause instanceof Error ? cause.message : String(cause));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void refresh(); }, [refresh]);

  async function decide(proposal: Proposal, decision: "approve" | "reject") {
    const id = String(proposal.id);
    setBusy((current) => ({ ...current, [id]: true }));
    setErrors((current) => { const next = { ...current }; delete next[id]; return next; });
    try {
      await request(`/api/objects/proposal/${encodeURIComponent(id)}/actions/${decision}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-caller-identity": "brewmaster-lee",
        },
        body: JSON.stringify({}),
      });
      await refresh();
    } catch (cause) {
      setErrors((current) => ({ ...current, [id]: cause instanceof Error ? cause.message : String(cause) }));
    } finally {
      setBusy((current) => ({ ...current, [id]: false }));
    }
  }

  return <div className="proposal-queue-shell">
    <header className="topbar"><div className="brand"><span className="brand-mark"><Icon icon="layers" /></span><b>Foundry</b><span className="brand-divider">/</span><span>Data Platform</span></div><div className="topbar-right"><Tag minimal round>DEVELOPMENT</Tag><Button icon="help" minimal aria-label="Help" /><div className="avatar">JH</div></div></header>
    <main className="proposal-queue-content">
      <div className="breadcrumbs"><span>Governance</span><Icon icon="chevron-right" size={12} /><strong>Proposals Queue</strong></div>
      {loadError && <Callout className="error-callout" intent="danger">{loadError}<Button minimal small icon="refresh" aria-label="Retry loading proposals" onClick={() => { setLoading(true); void refresh(); }} /></Callout>}
      <div className="proposal-queue-heading">
        <div className="proposal-queue-icon"><Icon icon="clipboard" size={21} /></div>
        <div><div className="section-kicker">REVIEW WORKFLOW</div><h1>Proposals Queue</h1><p>Review proposed production actions before they are run.</p></div>
        <div className="proposal-queue-count"><strong>{proposals.length}</strong><span>pending proposals</span></div>
        <Button icon="refresh" minimal onClick={() => { setLoading(true); void refresh(); }} disabled={loading}>Refresh</Button>
      </div>
      <div className="proposal-table-wrap">
        <table className="proposal-table">
          <thead><tr><th>Type</th><th>Target</th><th>Proposed By</th><th>Proposed At</th><th>Rationale</th><th>Parameters</th><th>Status</th><th>Review</th></tr></thead>
          <tbody>
            {loading ? <tr><td className="proposal-empty" colSpan={8}><Spinner size={22} /></td></tr> : proposals.map((proposal) => {
              const id = String(proposal.id);
              const isBusy = busy[id] === true;
              return <tr key={id}>
                <td><code className="proposal-type">{proposal.type}</code></td>
                <td><code>{proposal.target_id}</code></td>
                <td>{proposal.proposed_by}</td>
                <td className="proposal-date">{formatDate(proposal.proposed_at)}</td>
                <td className="proposal-rationale">{proposal.rationale}</td>
                <td><pre className="proposal-params">{formatParams(proposal.params)}</pre></td>
                <td><Tag className="proposal-status" minimal intent="warning">{proposal.status}</Tag></td>
                <td className="proposal-review-cell"><div className="proposal-review-actions">
                  <Button small intent="success" icon="tick" onClick={() => void decide(proposal, "approve")} disabled={isBusy}>Approve</Button>
                  <Button small intent="danger" icon="cross" onClick={() => void decide(proposal, "reject")} disabled={isBusy}>Reject</Button>
                </div>
                {isBusy && <Spinner size={16} />}
                {errors[id] && <div className="proposal-row-error" role="alert">{errors[id]}</div>}
                </td>
              </tr>;
            })}
            {!loading && !proposals.length && <tr><td className="proposal-empty" colSpan={8}><Icon icon="tick-circle" /><strong>No pending proposals</strong><span>New proposals will appear here for review.</span></td></tr>}
          </tbody>
        </table>
      </div>
    </main>
  </div>;
}
