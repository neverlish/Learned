import { useEffect, useMemo, useState } from "react";
import { Button, Callout, Card, EditableText, Icon, InputGroup, Spinner, Tag } from "@blueprintjs/core";
import type { IconName } from "@blueprintjs/icons";
import "@blueprintjs/core/lib/css/blueprint.css";
import "./styles.css";

type ObjectType = { id: string; api_name: string; name: string; description: string | null; status: string; schema: string; datasource_table: string; instance_count: number };
type Property = { id: string; api_name: string; name: string; data_type: string; required: boolean; is_title: boolean; is_primary_key: boolean };
type Link = { id: string; api_name: string; name: string; inverse_api_name: string; inverse_name: string; source_type_id: string; target_type_id: string; cardinality: string };
type Action = { id: string; api_name: string; name: string; description: string };
type Details = { object_type: ObjectType; properties: Property[]; links: { outbound: Link[]; inbound: Link[] }; actions: Action[] };
const icons: IconName[] = ["database", "cube", "diagram-tree", "box", "layers", "application"];

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.error ?? `Request failed (${response.status})`); }
  return response.json() as Promise<T>;
}

export default function OntologyManager() {
  const [types, setTypes] = useState<ObjectType[]>([]);
  const [selectedName, setSelectedName] = useState("");
  const [details, setDetails] = useState<Details | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const selectedType = types.find((type) => type.api_name === selectedName);
  const selected = details?.object_type
    ? { ...details.object_type, instance_count: selectedType?.instance_count ?? 0 }
    : selectedType;
  const shownTypes = useMemo(() => types.filter((type) => `${type.name} ${type.api_name}`.toLowerCase().includes(query.toLowerCase())), [types, query]);

  async function loadTypes(preferred?: string) {
    const result = await request<{ data: ObjectType[] }>("/api/objects/meta/types");
    const normalizedTypes = result.data.map((type) => ({ ...type, instance_count: Number(type.instance_count ?? 0) }));
    setTypes(normalizedTypes);
    const next = preferred || selectedName || normalizedTypes[0]?.api_name || "";
    setSelectedName(normalizedTypes.some((type) => type.api_name === next) ? next : normalizedTypes[0]?.api_name ?? "");
  }
  useEffect(() => { loadTypes().catch((cause) => setError(String(cause))).finally(() => setLoading(false)); }, []);
  useEffect(() => {
    if (!selectedName) return;
    setDetails(null);
    request<Details>(`/api/objects/meta/types/${encodeURIComponent(selectedName)}`).then(setDetails).catch((cause) => setError(String(cause)));
  }, [selectedName]);

  async function save(field: "display_name" | "description", value: string) {
    if (!selected) return;
    const body = field === "display_name" ? { display_name: value.trim() } : { description: value.trim() || null };
    if (field === "display_name" && !body.display_name) return;
    setSaving(true); setError("");
    try {
      const result = await request<{ object_type: ObjectType }>(`/api/objects/meta/types/${encodeURIComponent(selected.api_name)}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      setDetails((current) => current ? { ...current, object_type: { ...current.object_type, ...result.object_type } } : current);
      setTypes((current) => current.map((type) => type.api_name === result.object_type.api_name ? { ...type, ...result.object_type } : type));
    } catch (cause) { setError(cause instanceof Error ? cause.message : "Could not save changes"); }
    finally { setSaving(false); }
  }

  return <div className="manager-shell">
    <header className="topbar"><div className="brand"><span className="brand-mark"><Icon icon="layers" /></span><b>Foundry</b><span className="brand-divider">/</span><span>Data Platform</span></div><div className="topbar-right"><Tag minimal round>DEVELOPMENT</Tag><Button icon="help" minimal aria-label="Help" /><div className="avatar">JH</div></div></header>
    <div className="workspace">
      <aside className="type-sidebar"><div className="type-sidebar-heading"><div><div className="eyebrow">ONTOLOGY</div><h2>Object types</h2></div><Button icon="plus" minimal small aria-label="Add object type" disabled /></div><InputGroup className="type-search" leftIcon="search" placeholder="Find a type…" value={query} onChange={(event) => setQuery(event.currentTarget.value)} /><div className="type-list">
        {loading ? <div className="sidebar-loading"><Spinner size={22} /></div> : shownTypes.map((type, index) => <button key={type.id} className={`type-row ${selectedName === type.api_name ? "selected" : ""}`} onClick={() => setSelectedName(type.api_name)}><span className="type-icon"><Icon icon={icons[index % icons.length]} /></span><span className="type-row-label"><strong>{type.name}</strong><small>{type.api_name}</small></span><span className="instance-count">{type.instance_count.toLocaleString()}</span></button>)}
        {!loading && !shownTypes.length && <div className="empty-list">No object types found</div>}</div><div className="type-sidebar-footer"><Icon icon="info-sign" />{types.length} types <span>·</span> {types.reduce((sum, type) => sum + type.instance_count, 0).toLocaleString()} instances</div></aside>
      <main className="main-content"><div className="breadcrumbs"><span>Ontology</span><Icon icon="chevron-right" size={12} />{selected?.name ?? "Object type"}</div>
        {error && <Callout className="error-callout" intent="danger">{error}<Button className="error-dismiss" minimal small icon="cross" aria-label="Dismiss error" onClick={() => setError("")} /></Callout>}
        {loading || (selectedName && !details) ? <div className="page-loading"><Spinner /></div> : !selected ? <div className="empty-state"><Icon icon="diagram-tree" size={36} /><h2>No object types yet</h2><p>Object types from your ontology will appear here.</p></div> : <>
          <div className="title-row"><span className="hero-icon"><Icon icon="cube" size={22} /></span><div className="title-copy"><div className="title-line"><EditableText className="page-title-edit" value={selected.name} onConfirm={(value) => save("display_name", value)} selectAllOnFocus /></div><div className="api-line"><code>{selected.api_name}</code><span>·</span><span>{selected.instance_count.toLocaleString()} instances</span><span>·</span><Tag minimal intent="success">{selected.status}</Tag>{saving && <small>Saving…</small>}</div></div><Button icon="refresh" minimal onClick={() => loadTypes(selectedName).catch((cause) => setError(String(cause)))}>Refresh</Button></div>
          <section className="description-section"><div className="section-kicker">DESCRIPTION</div><EditableText className="description-edit" multiline minLines={1} maxLines={4} placeholder="Add a description for this object type…" value={selected.description ?? ""} onConfirm={(value) => save("description", value)} /></section>
          <div className="overview-strip"><div className="overview-metric"><span className="metric-icon blue"><Icon icon="properties" /></span><div><strong>{details?.properties.length ?? 0}</strong><span>Properties</span></div></div><div className="overview-metric"><span className="metric-icon purple"><Icon icon="git-branch" /></span><div><strong>{(details?.links.outbound.length ?? 0) + (details?.links.inbound.length ?? 0)}</strong><span>Links</span></div></div><div className="overview-metric"><span className="metric-icon amber"><Icon icon="play" /></span><div><strong>{details?.actions.length ?? 0}</strong><span>Actions</span></div></div><div className="overview-metric"><span className="metric-icon green"><Icon icon="database" /></span><div><strong>{selected.datasource_table}</strong><span>Backing table</span></div></div></div>
          <section className="content-section"><div className="section-heading"><div><div className="section-kicker">SCHEMA</div><h2>Properties <span className="count-pill">{details?.properties.length ?? 0}</span></h2></div><Button icon="plus" small outlined disabled>Add property</Button></div><Card className="table-card"><div className="property-table property-header"><span>NAME</span><span>API NAME</span><span>TYPE</span><span>FLAGS</span></div>{details?.properties.map((property) => <div className="property-table property-row" key={property.id}><span className="property-name"><span className="property-glyph"><Icon icon={property.is_primary_key ? "key" : "property"} /></span>{property.name}</span><code>{property.api_name}</code><Tag minimal>{property.data_type}</Tag><span className="property-flags">{property.is_primary_key && <Tag minimal intent="primary">Primary key</Tag>}{property.is_title && <Tag minimal intent="success">Title</Tag>}{property.required && <Tag minimal>Required</Tag>}</span></div>)}{!details?.properties.length && <div className="table-empty">No properties defined.</div>}</Card></section>
          <section className="content-section"><div className="section-heading"><div><div className="section-kicker">RELATIONSHIPS</div><h2>Links <span className="count-pill">{(details?.links.outbound.length ?? 0) + (details?.links.inbound.length ?? 0)}</span></h2></div></div><Card className="link-card">
            {details?.links.outbound.map((link) => { const target = types.find((type) => type.id === link.target_type_id); return <div className="link-row" key={`out-${link.id}`}><span className="link-direction"><Icon icon="arrow-right" /></span><div className="link-label"><strong>{link.name}</strong><small>{link.api_name} · {link.cardinality.replaceAll("_", " ")}</small></div><Icon className="link-chevron" icon="chevron-right" /><div className="linked-type"><span className="mini-type-icon"><Icon icon="cube" /></span><span><strong>{target?.name ?? "Unknown type"}</strong><small>{target?.api_name}</small></span></div><Tag minimal>OUTBOUND</Tag></div>; })}
            {details?.links.inbound.map((link) => { const source = types.find((type) => type.id === link.source_type_id); return <div className="link-row" key={`in-${link.id}`}><span className="link-direction inbound"><Icon icon="arrow-left" /></span><div className="link-label"><strong>{link.inverse_name}</strong><small>{link.inverse_api_name} · {link.cardinality.replaceAll("_", " ")}</small></div><Icon className="link-chevron" icon="chevron-right" /><div className="linked-type"><span className="mini-type-icon"><Icon icon="cube" /></span><span><strong>{source?.name ?? "Unknown type"}</strong><small>{source?.api_name}</small></span></div><Tag minimal>INBOUND</Tag></div>; })}
            {!details?.links.outbound.length && !details?.links.inbound.length && <div className="table-empty">No links defined for this object type.</div>}</Card></section>
          <section className="content-section"><div className="section-heading"><div><div className="section-kicker">OPERATIONS</div><h2>Actions <span className="count-pill">{details?.actions.length ?? 0}</span></h2></div></div><Card className="actions-card">{details?.actions.map((action) => <div className="action-row" key={action.id}><span className="action-icon"><Icon icon="play" /></span><div><strong>{action.name}</strong><small>{action.api_name}{action.description ? ` · ${action.description}` : ""}</small></div><Icon className="action-arrow" icon="arrow-top-right" /></div>)}{!details?.actions.length && <div className="table-empty">No actions defined for this object type.</div>}</Card></section>
          <footer className="page-footer"><span>Source <code>{selected.schema}.{selected.datasource_table}</code></span><span>Type ID <code>{selected.id}</code></span></footer>
        </>}
      </main>
    </div>
  </div>;
}
