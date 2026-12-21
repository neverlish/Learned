type ObjectType = {
  id: string;
  api_name: string;
  name: string;
  description?: string | null;
};

type Property = {
  api_name: string;
  name: string;
  data_type: string;
  description?: string | null;
  is_title?: boolean;
  is_primary_key?: boolean;
};

type Link = {
  api_name: string;
  name: string;
  inverse_api_name?: string | null;
  source_type_id: string;
  target_type_id: string;
  description?: string | null;
};

type Action = {
  api_name: string;
  name: string;
  description?: string | null;
  parameter_schema?: unknown;
};

type TypeMetadata = {
  object_type: ObjectType;
  properties: Property[];
  links: { outbound: Link[]; inbound: Link[] };
  actions: Action[];
};

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Ontology metadata request failed (${response.status}): ${url}`);
  return response.json() as Promise<T>;
}

/** Fetch the ontology's current type metadata and render it as model-readable context. */
export async function buildSchemaBlock(): Promise<string> {
  const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
  const { data: types } = await getJson<{ data: ObjectType[] }>(`${ontologyUrl}/api/objects/meta/types`);
  const metadata = await Promise.all(types.map((type) =>
    getJson<TypeMetadata>(`${ontologyUrl}/api/objects/meta/types/${encodeURIComponent(type.api_name)}`),
  ));
  const typeById = new Map(metadata.map(({ object_type }) => [object_type.id, object_type]));

  const lines = ["Ontology schema", "The API names below are the identifiers expected by ontology tools."];
  for (const { object_type: type, properties, links, actions } of metadata) {
    lines.push("", `## ${type.name} (type: ${type.api_name})`);
    if (type.description) lines.push(type.description);

    lines.push("Properties:");
    if (!properties.length) lines.push("- (none)");
    for (const property of properties) {
      const flags = [property.is_title && "title", property.is_primary_key && "primary key"].filter(Boolean);
      lines.push(`- ${property.api_name} (${property.data_type})${flags.length ? ` [${flags.join(", ")}]` : ""}${property.name !== property.api_name ? ` — ${property.name}` : ""}${property.description ? `: ${property.description}` : ""}`);
    }

    lines.push("Links:");
    const describeLink = (link: Link, direction: "outbound" | "inbound") => {
      const targetId = direction === "outbound" ? link.target_type_id : link.source_type_id;
      const target = typeById.get(targetId);
      const name = direction === "outbound" ? link.api_name : link.inverse_api_name || link.api_name;
      const arrow = direction === "outbound" ? "→" : "←";
      return `- ${name} ${arrow} ${target ? `${target.name} (type: ${target.api_name})` : `unknown type (${targetId})`}${link.description ? `: ${link.description}` : ""}`;
    };
    const allLinks = [
      ...links.outbound.map((link) => describeLink(link, "outbound")),
      ...links.inbound.map((link) => describeLink(link, "inbound")),
    ];
    lines.push(...(allLinks.length ? allLinks : ["- (none)"]));

    lines.push("Actions:");
    lines.push(...(actions.length
      ? actions.map((action) => `- ${action.api_name}${action.name !== action.api_name ? ` — ${action.name}` : ""}${action.description ? `: ${action.description}` : ""}${action.parameter_schema ? `; parameters: ${JSON.stringify(action.parameter_schema)}` : ""}`)
      : ["- (none)"]));
  }
  return lines.join("\n");
}
