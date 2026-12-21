type ProposedAction = {
  type: "batch.extendRest" | "batch.scheduleEarlyTransfer";
  targetId: string;
  params: Record<string, unknown>;
  rationale: string;
};

export async function createPlanningProposal(proposal: ProposedAction): Promise<string> {
  const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
  const courseNow = process.env.COURSE_NOW || new Date().toISOString();
  if (Number.isNaN(Date.parse(courseNow))) throw new Error("COURSE_NOW is not a valid datetime.");

  const response = await fetch(`${ontologyUrl}/api/objects/proposal`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      type: proposal.type,
      targetId: proposal.targetId,
      params: proposal.params,
      rationale: proposal.rationale,
      status: "pending",
      proposedBy: "planning-agent",
      proposedAt: courseNow,
    }),
  });
  const result = await response.json().catch(() => null) as { data?: { id?: unknown }; error?: string } | null;
  if (!response.ok) throw new Error(result?.error ?? `Ontology API request failed (${response.status})`);
  if (typeof result?.data?.id !== "string" && typeof result?.data?.id !== "number") {
    throw new Error("Proposal was created, but the API did not return its ID.");
  }
  return String(result.data.id);
}
