import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Button, Callout, Dialog, DialogBody, DialogFooter, FormGroup, HTMLSelect, Icon, InputGroup, NumericInput, Spinner, Switch, Tag, Tooltip } from "@blueprintjs/core";
import { DateInput3 as DateInput } from "@blueprintjs/datetime2";
import type { IconName } from "@blueprintjs/icons";
import OntologyManager from "./OntologyManager";
import BatchInvestigationWorkspace from "./BatchInvestigationWorkspace";
import ProposalQueue from "./ProposalQueue";
import "@blueprintjs/core/lib/css/blueprint.css";
import "@blueprintjs/datetime2/lib/css/blueprint-datetime2.css";
import "./styles.css";

type ObjectType = { id: string; api_name: string; name: string; description: string | null; status: string; schema: string; datasource_table: string; instance_count: number };
type Property = { id: string; api_name: string; name: string; data_type: string; datasource_column: string; required: boolean; is_title: boolean; is_primary_key: boolean };
type LinkMeta = { id: string; api_name: string; name: string; inverse_api_name: string; inverse_name: string; source_type_id: string; target_type_id: string; cardinality: string };
type SchemaField = { type?: string; format?: string; title?: string; description?: string; enum?: unknown[]; minimum?: number; maximum?: number };
type Action = { id: string; api_name: string; name: string; description: string; parameter_schema: { type?: string; properties?: Record<string, SchemaField>; required?: string[] } };
type TypeMeta = { object_type: ObjectType; properties: Property[]; links: { outbound: LinkMeta[]; inbound: LinkMeta[] }; actions: Action[] };
type Instance = Record<string, unknown>;
type ResolvedLink = { api_name: string; name: string; cardinality: string; value: Instance | Instance[] | null };
type ObjectDetail = { type: string; data: Instance; links: Record<string, ResolvedLink> };
type Route = { type: string; id?: string };

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.error ?? `Request failed (${response.status})`); }
  return response.json() as Promise<T>;
}

function prettyValue(value: unknown, dataType: string): string {
  if (value === null || value === undefined || value === "") return "—";
  const kind = dataType.toLowerCase();
  if (value instanceof Date) return value.toLocaleString();
  if (typeof value === "string" && (kind.includes("date") || kind.includes("time"))) {
    const date = new Date(value);
    if (!Number.isNaN(date.getTime())) return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: kind.includes("time") ? "short" : undefined });
  }
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") {
    if (Array.isArray(value)) return value.map((entry) => String(entry)).join(", ");
    return JSON.stringify(value, null, 2);
  }
  if (typeof value === "number" || (typeof value === "string" && /^(int|numeric|decimal|float|double|real)/.test(kind))) {
    const number = Number(value);
    if (Number.isFinite(number)) return number.toLocaleString();
  }
  return String(value);
}

function objectLabel(instance: Instance, type: ObjectType | undefined, metadata: TypeMeta | undefined) {
  const title = metadata?.properties.find((property) => property.is_title);
  const value = title ? instance[title.datasource_column] : undefined;
  return value === null || value === undefined || value === "" ? `${type?.name ?? "Object"} ${String(instance.id ?? "")}` : String(value);
}

function ObjectExplorer() {
  const [types, setTypes] = useState<ObjectType[]>([]);
  const [metaByType, setMetaByType] = useState<Record<string, TypeMeta>>({});
  const [route, setRoute] = useState<Route | null>(null);
  const [stack, setStack] = useState<Route[]>([]);
  const [instances, setInstances] = useState<Instance[]>([]);
  const [detail, setDetail] = useState<ObjectDetail | null>(null);
  const [query, setQuery] = useState("");
  const [tableQuery, setTableQuery] = useState("");
  const [searchAllTypes, setSearchAllTypes] = useState(false);
  const [searchGroups, setSearchGroups] = useState<Array<{ type: ObjectType; rows: Instance[] }>>([]);
  const [isSearching, setIsSearching] = useState(false);
  const allRowsCache = useRef<Record<string, Instance[]>>({});
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [viewLoading, setViewLoading] = useState(false);
  const [sortKey, setSortKey] = useState<string>("");
  const [sortDesc, setSortDesc] = useState(false);
  const [activeAction, setActiveAction] = useState<Action | null>(null);
  const [actionValues, setActionValues] = useState<Record<string, unknown>>({});
  const [actionResult, setActionResult] = useState<unknown>(undefined);
  const [actionError, setActionError] = useState("");
  const [submittingAction, setSubmittingAction] = useState(false);

  const currentMeta = route ? metaByType[route.type] : undefined;
  const titleProperty = currentMeta?.properties.find((property) => property.is_title);
  const visibleTypes = useMemo(() => types.filter((type) => `${type.name} ${type.api_name}`.toLowerCase().includes(query.toLowerCase())), [types, query]);
  const sortedInstances = useMemo(() => {
    if (!sortKey) return instances;
    return [...instances].sort((a, b) => String(a[sortKey] ?? "").localeCompare(String(b[sortKey] ?? ""), undefined, { numeric: true }) * (sortDesc ? -1 : 1));
  }, [instances, sortKey, sortDesc]);

  async function fetchAllInstances(apiName: string): Promise<Instance[]> {
    const cached = allRowsCache.current[apiName];
    if (cached) return cached;
    const rows: Instance[] = [];
    const pageSize = 500;
    for (let offset = 0; ; offset += pageSize) {
      const response = await request<{ data: Instance[] }>(`/api/objects/${encodeURIComponent(apiName)}?limit=${pageSize}&offset=${offset}`);
      rows.push(...response.data);
      if (response.data.length < pageSize) break;
    }
    allRowsCache.current[apiName] = rows;
    return rows;
  }

  useEffect(() => {
    Promise.all([
      request<{ data: ObjectType[] }>("/api/objects/meta/types"),
    ]).then(async ([typesResult]) => {
      const normalizedTypes = typesResult.data.map((type) => ({ ...type, instance_count: Number(type.instance_count ?? 0) }));
      setTypes(normalizedTypes);
      if (normalizedTypes[0]) setRoute({ type: normalizedTypes[0].api_name });
      const loaded = await Promise.all(normalizedTypes.map(async (type) => {
        const metadata = await request<TypeMeta>(`/api/objects/meta/types/${encodeURIComponent(type.api_name)}`);
        return [type.api_name, metadata] as const;
      }));
      setMetaByType(Object.fromEntries(loaded));
    }).catch((cause) => setError(cause instanceof Error ? cause.message : String(cause))).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!route) return;
    setViewLoading(true); setError(""); setDetail(null); setInstances([]);
    const url = route.id === undefined
      ? `/api/objects/${encodeURIComponent(route.type)}`
      : `/api/objects/${encodeURIComponent(route.type)}/${encodeURIComponent(route.id)}`;
    if (route.id === undefined) {
      request<{ data: Instance[] }>(url).then((result) => setInstances(result.data)).catch((cause) => setError(cause instanceof Error ? cause.message : String(cause))).finally(() => setViewLoading(false));
    } else {
      request<ObjectDetail>(url).then(setDetail).catch((cause) => setError(cause instanceof Error ? cause.message : String(cause))).finally(() => setViewLoading(false));
    }
  }, [route]);

  useEffect(() => {
    if (!tableQuery.trim()) { setSearchGroups([]); setIsSearching(false); return; }
    if (!route || route.id !== undefined || loading || !types.length) return;
    const candidateTypes = searchAllTypes ? types : types.filter((item) => item.api_name === route.type);
    if (candidateTypes.some((item) => !metaByType[item.api_name])) return;
    let cancelled = false;
    setIsSearching(true);
    const timer = window.setTimeout(async () => {
      try {
        const needle = tableQuery.trim().toLocaleLowerCase();
        const groups = await Promise.all(candidateTypes.map(async (item) => {
          const [rows, metadata] = await Promise.all([fetchAllInstances(item.api_name), Promise.resolve(metaByType[item.api_name])]);
          const searchable = metadata.properties.filter((property) => !/bool/i.test(property.data_type));
          const matches = rows.filter((row) => searchable.some((property) => {
            const value = row[property.datasource_column] ?? row[property.api_name];
            if (value === null || value === undefined || typeof value === "boolean") return false;
            const text = typeof value === "object" ? JSON.stringify(value) : String(value);
            return text.toLocaleLowerCase().includes(needle);
          }));
          return { type: item, rows: matches };
        }));
        if (!cancelled) setSearchGroups(groups.filter((group) => group.rows.length > 0));
      } catch (cause) {
        if (!cancelled) setError(cause instanceof Error ? cause.message : String(cause));
      } finally {
        if (!cancelled) setIsSearching(false);
      }
    }, 250);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [tableQuery, searchAllTypes, route, types, metaByType, loading]);

  function selectType(type: string) {
    setStack([]); setRoute({ type }); setSortKey(""); setQuery(""); setTableQuery("");
  }
  function openObject(type: string, id: unknown) {
    if (id === null || id === undefined) return;
    setStack((current) => [...current, route ?? { type }]);
    setRoute({ type, id: String(id) });
  }
  function goBack() {
    const previous = stack.at(-1);
    if (!previous) return;
    setStack((current) => current.slice(0, -1));
    setRoute(previous);
  }
  function toggleSort(key: string) {
    if (sortKey === key) setSortDesc((value) => !value);
    else { setSortKey(key); setSortDesc(false); }
  }
  function openAction(action: Action) {
    setActiveAction(action);
    setActionValues({});
    setActionResult(undefined);
    setActionError("");
  }
  async function submitAction(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeAction || !route?.id) return;
    const required = activeAction.parameter_schema.required ?? [];
    const missing = required.find((name) => actionValues[name] === undefined || actionValues[name] === null || actionValues[name] === "");
    if (missing) { setActionError(`${activeAction.parameter_schema.properties?.[missing]?.title ?? missing} is required.`); return; }
    setSubmittingAction(true); setActionError("");
    try {
      // The action route validates the request body itself against parameter_schema,
      // then passes that same object directly to the registered handler.
      const payload = { ...actionValues };
      for (const [name, field] of Object.entries(activeAction.parameter_schema.properties ?? {})) {
        if ((field.format === "date-time" || field.format === "datetime" || field.type === "datetime") && typeof payload[name] === "string" && payload[name]) {
          const date = new Date(payload[name] as string);
          if (!Number.isNaN(date.getTime())) payload[name] = date.toISOString();
        }
      }
      const result = await request<{ data: unknown }>(`/api/objects/${encodeURIComponent(route.type)}/${encodeURIComponent(route.id)}/actions/${encodeURIComponent(activeAction.api_name)}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      setActionResult(result.data);
      delete allRowsCache.current[route.type];
      const fresh = await request<ObjectDetail>(`/api/objects/${encodeURIComponent(route.type)}/${encodeURIComponent(route.id)}`);
      setDetail(fresh);
    } catch (cause) {
      setActionError(cause instanceof Error ? cause.message : String(cause));
    } finally { setSubmittingAction(false); }
  }

  const type = types.find((item) => item.api_name === route?.type);
  const breadcrumbs = stack.map((entry) => ({ route: entry, name: types.find((item) => item.api_name === entry.type)?.name ?? entry.type }));
  const relatedLinks = detail && currentMeta ? [
    ...currentMeta.links.outbound.map((link) => ({ key: link.api_name, label: link.name, typeId: link.target_type_id, direction: "OUTBOUND" })),
    ...currentMeta.links.inbound.map((link) => ({ key: link.inverse_api_name, label: link.inverse_name, typeId: link.source_type_id, direction: "INBOUND" })),
  ].map((metadata) => ({ ...metadata, resolved: detail.links[metadata.key] })).filter((entry) => entry.resolved) : [];

  return <div className="product-shell explorer-shell">
    <header className="topbar"><div className="brand"><span className="brand-mark"><Icon icon="layers" /></span><b>Foundry</b><span className="brand-divider">/</span><span>Data Platform</span></div><div className="topbar-right"><Tag minimal round>DEVELOPMENT</Tag><Button icon="help" minimal aria-label="Help" /><div className="avatar">JH</div></div></header>
    <div className="workspace explorer-workspace">
      <aside className="type-sidebar"><div className="type-sidebar-heading"><div><div className="eyebrow">ONTOLOGY</div><h2>Object types</h2></div></div><InputGroup className="type-search" leftIcon="search" placeholder="Find a type…" value={query} onChange={(event) => setQuery(event.currentTarget.value)} /><div className="type-list">
        {loading ? <div className="sidebar-loading"><Spinner size={22} /></div> : visibleTypes.map((item, index) => <button key={item.id} className={`type-row ${route?.type === item.api_name ? "selected" : ""}`} onClick={() => selectType(item.api_name)}><span className="type-icon"><Icon icon={(["database", "cube", "diagram-tree", "box", "layers", "application"] as IconName[])[index % 6]} /></span><span className="type-row-label"><strong>{item.name}</strong><small>{item.api_name}</small></span><span className="instance-count">{item.instance_count.toLocaleString()}</span></button>)}
        {!loading && !visibleTypes.length && <div className="empty-list">No object types found</div>}</div><div className="type-sidebar-footer"><Icon icon="info-sign" />{types.length} types <span>·</span> {types.reduce((sum, item) => sum + item.instance_count, 0).toLocaleString()} instances</div></aside>
      <main className="main-content explorer-content">
        <div className="breadcrumbs"><span>Object Explorer</span><Icon icon="chevron-right" size={12} />{breadcrumbs.map((crumb, index) => <span className="crumb-item" key={`${crumb.route.type}-${index}`}>{crumb.name}<Icon icon="chevron-right" size={10} /></span>)}<strong>{type?.name ?? "Select an object type"}</strong>{route?.id && <><Icon icon="chevron-right" size={12} /><span>{detail && currentMeta ? objectLabel(detail.data, type, currentMeta) : route.id}</span></>}</div>
        {error && <Callout className="error-callout" intent="danger">{error}<Button minimal small icon="cross" aria-label="Dismiss error" onClick={() => setError("")} /></Callout>}
        {loading || viewLoading ? <div className="page-loading"><Spinner /></div> : !route || !type ? <div className="empty-state"><Icon icon="search-template" size={36} /><h2>Choose an object type</h2><p>Select a type from the left rail to explore its instances.</p></div> : route.id === undefined ? <>
          <div className="explorer-heading"><div className="explorer-title-icon"><Icon icon="search-template" size={21} /></div><div><div className="section-kicker">OBJECT EXPLORER</div><h1>{type.name}</h1><p>{type.description || `Browse ${type.name.toLowerCase()} instances in the ontology.`}</p></div><div className="heading-count"><strong>{instances.length.toLocaleString()}</strong><span>instances loaded</span></div></div>
          <div className="list-toolbar"><div className="list-caption"><Icon icon="list-detail-view" /><span>{tableQuery.trim() ? searchAllTypes ? "Search results across all types" : `Search ${type.name}` : `All ${type.name}`}</span><Tag minimal>{tableQuery.trim() ? searchGroups.reduce((count, group) => count + group.rows.length, 0) : instances.length}</Tag></div><InputGroup className="table-search" leftIcon="search" placeholder="Search object properties…" value={tableQuery} onChange={(event) => setTableQuery(event.currentTarget.value)} /><Switch className="search-all-switch" checked={searchAllTypes} onChange={(event) => setSearchAllTypes(event.currentTarget.checked)} label="Search all types" /></div>
          {tableQuery.trim() ? isSearching ? <div className="search-progress"><Spinner size={22} /><span>Searching properties…</span></div> : searchGroups.length ? <div className="search-groups">{searchGroups.map((group) => {
            const groupMeta = metaByType[group.type.api_name];
            const groupTitle = groupMeta?.properties.find((property) => property.is_title);
            return <section className="search-result-group" key={group.type.api_name}><div className="search-group-heading"><span className="search-group-icon"><Icon icon="cube" /></span><div><strong>{group.type.name}</strong><small>{group.type.api_name}</small></div><Tag minimal>{group.rows.length} {group.rows.length === 1 ? "match" : "matches"}</Tag></div><div className="instance-table-wrap"><table className="instance-table"><thead><tr><th>{groupTitle?.name ?? "Object"}</th><th>Status</th><th>Type</th><th>Identifier</th></tr></thead><tbody>{group.rows.map((instance, index) => <tr key={`${group.type.api_name}-${String(instance.id ?? index)}`} onClick={() => openObject(group.type.api_name, instance.id)}><td><span className="instance-leading"><span className="record-glyph"><Icon icon="cube" /></span><strong>{groupTitle ? prettyValue(instance[groupTitle.datasource_column], groupTitle.data_type) : String(instance.id ?? "Untitled")}</strong></span></td><td><Tag className={`status-tag status-${String(instance.status ?? "unknown").toLowerCase().replace(/[^a-z0-9]+/g, "-")}`} minimal>{String(instance.status ?? "—")}</Tag></td><td><span className="type-result-name">{group.type.name}</span></td><td><code>{String(instance.id ?? "—")}</code></td></tr>)}</tbody></table></div></section>;
          })}</div> : <div className="search-no-results"><Icon icon="search" /><strong>No matching objects</strong><span>Try a different search term or enable search across all types.</span></div> : <><div className="instance-table-wrap"><table className="instance-table"><thead><tr><th onClick={() => titleProperty && toggleSort(titleProperty.api_name)}>{titleProperty?.name ?? "Object"}<Icon icon={sortKey === titleProperty?.api_name ? (sortDesc ? "sort-desc" : "sort-asc") : "double-caret-vertical"} /></th><th onClick={() => toggleSort("status")}>Status<Icon icon={sortKey === "status" ? (sortDesc ? "sort-desc" : "sort-asc") : "double-caret-vertical"} /></th><th>Identifier</th></tr></thead><tbody>
            {sortedInstances.map((instance, index) => <tr key={String(instance.id ?? index)} onClick={() => openObject(type.api_name, instance.id)}><td><span className="instance-leading"><span className="record-glyph"><Icon icon="cube" /></span><strong>{titleProperty ? prettyValue(instance[titleProperty.datasource_column], titleProperty.data_type) : String(instance.id ?? "Untitled")}</strong></span></td><td><Tag className={`status-tag status-${String(instance.status ?? "unknown").toLowerCase().replace(/[^a-z0-9]+/g, "-")}`} minimal>{String(instance.status ?? "—")}</Tag></td><td><code>{String(instance.id ?? "—")}</code></td></tr>)}
            {!sortedInstances.length && <tr><td className="table-empty-cell" colSpan={3}>No instances found for this object type.</td></tr>}
          </tbody></table></div><div className="table-footnote">Showing {instances.length.toLocaleString()} of {type.instance_count.toLocaleString()} total instances</div></>}
        </> : <>
          {detail && currentMeta && <>
            <div className="object-detail-heading"><div className="object-identity"><Button className="back-button" icon="arrow-left" minimal onClick={goBack} disabled={!stack.length}>Back</Button><span className="hero-icon"><Icon icon="cube" size={22} /></span><div className="title-copy"><div className="section-kicker">{type.name.toUpperCase()}</div><h1>{objectLabel(detail.data, type, currentMeta)}</h1><div className="api-line"><code>{route.type}/{route.id}</code>{detail.data.status !== undefined && <><span>·</span><Tag minimal intent="success">{String(detail.data.status)}</Tag></>}</div></div></div>
              <div className="action-strip">{currentMeta.actions.map((action) => {
                const disabledReason = action.api_name === "deferStart" && detail.data.status !== "queued"
                  ? "This action is available only for queued batches."
                  : "";
                return <Tooltip key={action.id} content={disabledReason || action.description || action.name}><span><Button className="object-action-button" icon="play" outlined disabled={Boolean(disabledReason)} onClick={() => openAction(action)}>{action.name}</Button></span></Tooltip>;
              })}</div>
            </div>
            <div className="detail-columns"><section className="detail-panel"><div className="detail-panel-heading"><div><div className="section-kicker">RECORD</div><h2>Properties <span className="count-pill">{currentMeta.properties.length}</span></h2></div><Icon icon="properties" /></div><div className="properties-list">
              {currentMeta.properties.map((property) => <div className="detail-property" key={property.id}><div className="detail-property-name">{property.name}{property.is_primary_key && <Icon icon="key" />}</div><div className={`detail-property-value ${typeof detail.data[property.datasource_column] === "object" && detail.data[property.datasource_column] !== null ? "structured-value" : ""}`}>{prettyValue(detail.data[property.datasource_column], property.data_type)}</div><code className="detail-property-api">{property.api_name}</code></div>)}
            </div></section>
            <section className="detail-panel"><div className="detail-panel-heading"><div><div className="section-kicker">RELATIONSHIPS</div><h2>Links <span className="count-pill">{relatedLinks.length}</span></h2></div><Icon icon="git-branch" /></div><div className="resolved-links">
              {relatedLinks.map((entry) => {
                const linkValue = entry.resolved?.value;
                const objects = (Array.isArray(linkValue) ? linkValue : linkValue ? [linkValue] : []);
                const linkedType = types.find((item) => item.id === entry.typeId);
                const linkedMeta = linkedType ? metaByType[linkedType.api_name] : undefined;
                return <div className="resolved-link-group" key={entry.key}><div className="resolved-link-label"><span>{entry.label}</span><Tag minimal>{entry.direction}</Tag></div>
                  {objects.length ? objects.map((object, index) => <button className="resolved-object" key={`${entry.key}-${String(object.id ?? index)}`} onClick={() => openObject(linkedType?.api_name ?? "", object.id)} disabled={!linkedType || object.id === undefined}><span className="linked-object-icon"><Icon icon="cube" /></span><span className="linked-object-copy"><strong>{objectLabel(object, linkedType, linkedMeta)}</strong><small>{linkedType?.name ?? "Linked object"} · {String(object.id ?? "")}</small></span><Icon className="linked-object-arrow" icon="arrow-top-right" /></button>) : <div className="no-linked-objects">No linked objects</div>}
                </div>;
              })}
              {!relatedLinks.length && <div className="detail-empty"><Icon icon="git-branch" /><span>No links are defined for this type.</span></div>}
            </div></section></div>
            <footer className="page-footer"><span>Object type <code>{type.api_name}</code></span><span>Instance ID <code>{route.id}</code></span><span>{currentMeta.properties.length} properties</span></footer>
          </>}
        </>}
        <Dialog className="action-dialog" isOpen={activeAction !== null} onClose={() => !submittingAction && setActiveAction(null)} title={activeAction?.name ?? "Run action"}>
          {activeAction && <>
            <DialogBody>
              {actionResult !== undefined ? <Callout className="action-success" intent="success" title="Action completed"><pre>{JSON.stringify(actionResult, null, 2)}</pre></Callout> : <>
                {activeAction.description && <p className="action-dialog-description">{activeAction.description}</p>}
                {actionError && <Callout className="action-form-error" intent="danger">{actionError}</Callout>}
                <form id="action-parameters-form" onSubmit={submitAction}>
                  {Object.entries(activeAction.parameter_schema.properties ?? {}).map(([name, field]) => {
                    const isRequired = (activeAction.parameter_schema.required ?? []).includes(name);
                    const label = field.title || name;
                    const current = actionValues[name];
                    const change = (value: unknown) => setActionValues((values) => ({ ...values, [name]: value }));
                    let control;
                    if (field.format === "date-time" || field.format === "datetime" || field.type === "datetime") {
                      control = <DateInput className="action-date-input" value={typeof current === "string" ? current : null} onChange={(value) => change(value ?? "")} placeholder="Choose date and time" />;
                    } else if (field.enum?.length) {
                      const selected = current === undefined ? "" : String(current);
                      control = <HTMLSelect fill value={selected} onChange={(event) => {
                        const raw = event.currentTarget.value;
                        const original = field.enum?.find((option) => String(option) === raw);
                        change(original);
                      }} options={[{ label: "Select an option…", value: "" }, ...field.enum.map((option) => ({ label: String(option), value: String(option) }))]} />;
                    } else if (field.type === "number" || field.type === "integer") {
                      control = <NumericInput fill value={typeof current === "number" || typeof current === "string" ? current : ""} min={field.minimum} max={field.maximum} onValueChange={(numberValue, stringValue) => change(stringValue === "" ? "" : Number.isFinite(numberValue) ? numberValue : stringValue)} placeholder={field.description || `Enter ${label.toLowerCase()}`} />;
                    } else {
                      control = <InputGroup value={typeof current === "string" ? current : ""} onChange={(event) => change(event.currentTarget.value)} placeholder={field.description || `Enter ${label.toLowerCase()}`} />;
                    }
                    return <FormGroup className="action-field" key={name} label={<>{label}{isRequired && <span className="required-mark"> *</span>}</>} labelFor={`action-field-${name}`} helperText={field.description && field.description !== label ? field.description : undefined}>{control}</FormGroup>;
                  })}
                  {!Object.keys(activeAction.parameter_schema.properties ?? {}).length && <p className="no-action-parameters">This action has no parameters.</p>}
                </form>
              </>}
            </DialogBody>
            <DialogFooter actions={actionResult !== undefined ? <Button intent="primary" onClick={() => setActiveAction(null)}>Done</Button> : <><Button minimal disabled={submittingAction} onClick={() => setActiveAction(null)}>Cancel</Button><Button intent="primary" type="submit" form="action-parameters-form" loading={submittingAction} icon="play">Run action</Button></>} />
          </>}
        </Dialog>
      </main>
    </div>
  </div>;
}

export default function App() {
  const [activeApp, setActiveApp] = useState<"manager" | "explorer" | "batch-investigation" | "proposals">("manager");
  return <div className="app-switcher-shell">
    <aside className="app-switcher"><div className="switcher-brand"><Icon icon="layers" /></div><div className="switcher-rule" />
      <Tooltip content="Ontology Manager" placement="right"><button aria-label="Ontology Manager" className={`switcher-button ${activeApp === "manager" ? "active" : ""}`} onClick={() => setActiveApp("manager")}><Icon icon="cube" /></button></Tooltip>
      <Tooltip content="Object Explorer" placement="right"><button aria-label="Object Explorer" className={`switcher-button ${activeApp === "explorer" ? "active" : ""}`} onClick={() => setActiveApp("explorer")}><Icon icon="search-template" /></button></Tooltip>
      <Tooltip content="Batch Investigation Workspace" placement="right"><button aria-label="Batch Investigation Workspace" className={`switcher-button ${activeApp === "batch-investigation" ? "active" : ""}`} onClick={() => setActiveApp("batch-investigation")}><Icon icon="timeline-area-chart" /></button></Tooltip>
      <Tooltip content="Proposals Queue" placement="right"><button aria-label="Proposals Queue" className={`switcher-button ${activeApp === "proposals" ? "active" : ""}`} onClick={() => setActiveApp("proposals")}><Icon icon="clipboard" /></button></Tooltip>
      <div className="switcher-spacer" /><Tooltip content="Settings" placement="right"><button aria-label="Settings" className="switcher-button"><Icon icon="cog" /></button></Tooltip>
    </aside>
    <div className="app-view">{activeApp === "manager" ? <OntologyManager /> : activeApp === "explorer" ? <ObjectExplorer /> : activeApp === "batch-investigation" ? <BatchInvestigationWorkspace /> : <ProposalQueue />}</div>
  </div>;
}
