import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

const queryObjectsSchema = {
  type: z.string().min(1).describe("Object type API name, such as batch or objectType."),
  filters: z.array(z.object({
    property: z.string().min(1),
    op: z.enum(["eq", "neq", "gt", "gte", "lt", "lte", "in", "contains", "isNull", "isNotNull"]),
    value: z.unknown().optional(),
  })).optional().describe("Property filters to apply to the object query."),
  limit: z.number().int().min(1).max(500).optional().describe("Maximum number of results to return (1-500)."),
};

export const query_objects = tool(
  "query_objects",
  "Query object instances by type, with optional property filters and a result limit.",
  queryObjectsSchema,
  async ({ type, filters, limit }) => {
    const honoUrl = (process.env.HONO_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(`${honoUrl}/api/objects/${encodeURIComponent(type)}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filters, limit }),
      });
    } catch (cause) {
      return {
        isError: true,
        content: [{ type: "text", text: `Could not reach the ontology API at ${honoUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }],
      };
    }

    const result = await response.json().catch(() => null) as { data?: unknown; error?: string } | null;
    if (!response.ok) {
      return {
        isError: true,
        content: [{ type: "text", text: result?.error ?? `Ontology API request failed (${response.status})` }],
      };
    }

    return {
      content: [{ type: "text", text: JSON.stringify(result?.data ?? result, null, 2) }],
    };
  },
);
