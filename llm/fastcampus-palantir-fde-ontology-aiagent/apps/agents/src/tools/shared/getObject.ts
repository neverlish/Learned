import { tool } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";

export const get_object = tool(
  "get_object",
  "Get a single object instance and its resolved links by object type and ID.",
  {
    type: z.string().min(1).describe("Object type API name, such as batch or objectType."),
    id: z.string().min(1).describe("The object's domain ID."),
  },
  async ({ type, id }) => {
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    let response: Response;
    try {
      response = await fetch(`${ontologyUrl}/api/objects/${encodeURIComponent(type)}/${encodeURIComponent(id)}`);
    } catch (cause) {
      return {
        isError: true,
        content: [{ type: "text", text: `Could not reach the ontology API at ${ontologyUrl}: ${cause instanceof Error ? cause.message : String(cause)}` }],
      };
    }

    const result = await response.json().catch(() => null) as { error?: string } | Record<string, unknown> | null;
    if (!response.ok) {
      const errorMessage = result && "error" in result && typeof result.error === "string"
        ? result.error
        : `Ontology API request failed (${response.status})`;
      return {
        isError: true,
        content: [{ type: "text", text: errorMessage }],
      };
    }

    return {
      content: [{ type: "text", text: JSON.stringify(result, null, 2) }],
    };
  },
);
