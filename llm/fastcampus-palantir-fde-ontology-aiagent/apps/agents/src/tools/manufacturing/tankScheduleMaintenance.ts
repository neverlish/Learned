import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const tank_schedule_maintenance = tool(
  "tank_schedule_maintenance",
  "Take a tank offline and schedule maintenance for it.",
  {
    tankId: z.string().min(1).describe("Domain ID of the tank, such as T-7."),
    type: z.enum(["inspection", "preventive", "corrective", "cleaning"])
      .describe("Type of maintenance to schedule."),
    plannedAt: z.string().datetime().describe("Planned maintenance datetime in ISO 8601 format."),
    notes: z.string().describe("Short reason or notes for the maintenance."),
  },
  async ({ tankId, type, plannedAt, notes }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(
        `${ontologyUrl}/api/objects/tank/${encodeURIComponent(tankId)}/actions/scheduleMaintenance`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ type, plannedAt, notes }),
        },
      );
    } catch (cause) {
      return {
        isError: true,
        content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }],
      };
    }

    const result = await response.json().catch(() => null) as { data?: unknown; error?: string } | null;
    if (!response.ok) {
      return {
        isError: true,
        content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }],
      };
    }
    return { content: [{ type: "text", text: JSON.stringify(result?.data ?? result, null, 2) }] };
  },
);
