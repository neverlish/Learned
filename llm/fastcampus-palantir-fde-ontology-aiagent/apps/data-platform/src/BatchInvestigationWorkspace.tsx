import { useEffect, useMemo, useState } from "react";
import { Button, Callout, HTMLSelect, Icon, Spinner, Switch, Tag } from "@blueprintjs/core";

type Batch = {
  id: string;
  recipe_id: string;
  current_sugar_level: string | number | null;
  days_fermenting: string | number | null;
  assigned_tank_id: string | null;
  status: string;
  planned_start: string | null;
  current_temperature: string | number | null;
  last_operator_note: string | null;
};
type SugarPoint = { day: number; sugarLevel: number };
type Recipe = { id: string; name: string; target_sugar_curve: SugarPoint[] };
type Maintenance = { id: string; target_type: string; target_id: string; type: string; status: string; started_at: string | null; completed_at: string | null; notes: string | null };
type BatchView = Batch & { recipeName: string; current: number | null; target: number | null; delta: number | null };
type BatchDetail = { type: string; data: Batch; links: Record<string, { value: unknown }> };
type AuditEntry = { action_name: string; actor: string; params: unknown; result: unknown; timestamp: string };

async function request<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

async function fetchAll<T>(type: string, filters?: Record<string, string>): Promise<T[]> {
  const pageSize = 500;
  const rows: T[] = [];
  for (let offset = 0; ; offset += pageSize) {
    const params = new URLSearchParams({ ...filters, limit: String(pageSize), offset: String(offset) });
    const page = await request<{ data: T[] }>(`/api/objects/${encodeURIComponent(type)}?${params}`);
    rows.push(...page.data);
    if (page.data.length < pageSize) return rows;
  }
}

function numeric(value: string | number | null): number | null {
  if (value === null || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function targetAt(curve: SugarPoint[] | null | undefined, day: number | null): number | null {
  if (!curve?.length || day === null) return null;
  const points = [...curve].sort((a, b) => a.day - b.day);
  if (day <= points[0].day) return points[0].sugarLevel;
  for (let index = 1; index < points.length; index += 1) {
    const previous = points[index - 1];
    const next = points[index];
    if (day <= next.day) {
      const progress = (day - previous.day) / (next.day - previous.day);
      return previous.sugarLevel + progress * (next.sugarLevel - previous.sugarLevel);
    }
  }
  return points.at(-1)?.sugarLevel ?? null;
}

function formatNumber(value: number | null, digits = 3): string {
  return value === null ? "—" : value.toLocaleString(undefined, { maximumFractionDigits: digits });
}

function statusClass(status: string): string {
  return `status-${status.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
}

function record(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : null;
}

function relatedRecords(value: unknown): Record<string, unknown>[] {
  if (Array.isArray(value)) return value.map(record).filter((item): item is Record<string, unknown> => item !== null);
  const one = record(value);
  return one ? [one] : [];
}

function dateLabel(value: unknown): string {
  if (typeof value !== "string" || !value) return "—";
  const instant = new Date(value);
  return Number.isNaN(instant.getTime()) ? value : instant.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

function valueLabel(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "number") return value.toLocaleString(undefined, { maximumFractionDigits: 3 });
  return String(value);
}

export default function BatchInvestigationWorkspace() {
  const [batches, setBatches] = useState<BatchView[]>([]);
  const [recentTankIds, setRecentTankIds] = useState<Set<string>>(new Set());
  const [statusFilter, setStatusFilter] = useState("");
  const [tankFilter, setTankFilter] = useState("");
  const [behindOnly, setBehindOnly] = useState(false);
  const [selectedId, setSelectedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedDetail, setSelectedDetail] = useState<BatchDetail | null>(null);
  const [tankMaintenance, setTankMaintenance] = useState<Maintenance[]>([]);
  const [auditEntries, setAuditEntries] = useState<AuditEntry[]>([]);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [batchRows, recipes, maintenance] = await Promise.all([
          fetchAll<Batch>("batch"),
          fetchAll<Recipe>("recipe"),
          fetchAll<Maintenance>("maintenanceLog"),
        ]);
        const recipeById = new Map(recipes.map((recipe) => [recipe.id, recipe]));
        const courseNowValue = import.meta.env.COURSE_NOW;
        const courseNow = courseNowValue ? Date.parse(courseNowValue) : Date.now();
        const sevenDaysAgo = courseNow - 7 * 24 * 60 * 60 * 1000;
        const maintainedTanks = new Set(maintenance.filter((record) => {
          if (record.target_type.toLowerCase() !== "tank") return false;
          const instant = Date.parse(record.started_at ?? record.completed_at ?? "");
          return Number.isFinite(instant) && instant >= sevenDaysAgo && instant <= courseNow;
        }).map((record) => record.target_id));
        const views = batchRows.map((batch): BatchView => {
          const current = numeric(batch.current_sugar_level);
          const days = numeric(batch.days_fermenting);
          const target = targetAt(recipeById.get(batch.recipe_id)?.target_sugar_curve, days);
          return {
            ...batch,
            recipeName: recipeById.get(batch.recipe_id)?.name ?? batch.recipe_id,
            current,
            target,
            delta: current !== null && target !== null ? current - target : null,
          };
        });
        if (!cancelled) {
          setBatches(views);
          setRecentTankIds(maintainedTanks);
          if (views[0]) setSelectedId(views[0].id);
        }
      } catch (cause) {
        if (!cancelled) setError(cause instanceof Error ? cause.message : String(cause));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    const selectedBatch = batches.find((batch) => batch.id === selectedId);
    if (!selectedBatch) return;
    let cancelled = false;
    setDetailLoading(true);
    setDetailError("");
    setSelectedDetail(null);
    setTankMaintenance([]);
    setAuditEntries([]);
    const tankId = selectedBatch.assigned_tank_id;
    Promise.all([
      request<BatchDetail>(`/api/objects/batch/${encodeURIComponent(selectedId)}`),
      tankId ? fetchAll<Maintenance>("maintenanceLog", { targetType: "tank", targetId: tankId }) : Promise.resolve([] as Maintenance[]),
      request<{ data: AuditEntry[] }>(`/api/objects/batch/${encodeURIComponent(selectedId)}/audit`),
    ]).then(([batchDetail, maintenanceRows, audit]) => {
      if (cancelled) return;
      setSelectedDetail(batchDetail);
      setTankMaintenance(maintenanceRows);
      setAuditEntries(audit.data);
    }).catch((cause) => {
      if (!cancelled) setDetailError(cause instanceof Error ? cause.message : String(cause));
    }).finally(() => {
      if (!cancelled) setDetailLoading(false);
    });
    return () => { cancelled = true; };
  }, [batches, selectedId]);

  const fermenting = useMemo(() => batches.filter((batch) => batch.status.toLowerCase() === "fermenting"), [batches]);
  const behindCount = fermenting.filter((batch) => batch.delta !== null && batch.delta >= 0.008).length;
  const maintenanceCount = fermenting.filter((batch) => batch.assigned_tank_id && recentTankIds.has(batch.assigned_tank_id)).length;
  const statuses = [...new Set(batches.map((batch) => batch.status))].sort();
  const tanks = [...new Set(batches.map((batch) => batch.assigned_tank_id).filter((tank): tank is string => Boolean(tank)))].sort();
  const filtered = batches.filter((batch) => {
    if (statusFilter && batch.status !== statusFilter) return false;
    if (tankFilter && batch.assigned_tank_id !== tankFilter) return false;
    if (behindOnly && !(batch.status.toLowerCase() === "fermenting" && batch.delta !== null && batch.delta >= 0.008)) return false;
    return true;
  });
  const detailBatch = selectedDetail?.data;
  const selectedListBatch = batches.find((batch) => batch.id === selectedId);
  const recipeDetail = selectedDetail ? record(selectedDetail.links.recipe?.value) : null;
  const tankDetail = selectedDetail ? record(selectedDetail.links.assignedTank?.value) : null;
  const qualityTests = selectedDetail ? relatedRecords(selectedDetail.links.qualityTests?.value) : [];
  const courseNowText = import.meta.env.COURSE_NOW;
  const courseNow = courseNowText ? Date.parse(courseNowText) : Date.now();
  const daysFermenting = detailBatch ? numeric(detailBatch.days_fermenting) : null;
  const fermentationStart = daysFermenting !== null
    ? courseNow - daysFermenting * 24 * 60 * 60 * 1000
    : detailBatch?.planned_start ? Date.parse(detailBatch.planned_start) : Number.NaN;
  const maintenanceInWindow = (maintenance: Maintenance) => {
    const timestamp = Date.parse(maintenance.started_at ?? maintenance.completed_at ?? "");
    return Number.isFinite(timestamp) && Number.isFinite(fermentationStart) && timestamp >= fermentationStart && timestamp <= courseNow;
  };
  const targetSugar = recipeDetail ? targetAt(recipeDetail.target_sugar_curve as SugarPoint[] | undefined, daysFermenting) : null;

  return <div className="product-shell investigation-shell">
    <header className="topbar"><div className="brand"><span className="brand-mark"><Icon icon="layers" /></span><b>Foundry</b><span className="brand-divider">/</span><span>Data Platform</span></div><div className="topbar-right"><Tag minimal round>DEVELOPMENT</Tag><Button icon="help" minimal aria-label="Help" /><div className="avatar">JH</div></div></header>
    <main className="investigation-content">
      <div className="breadcrumbs"><span>Operations</span><Icon icon="chevron-right" size={12} /><strong>Batch Investigation</strong></div>
      <div className="investigation-heading"><div className="investigation-mark"><Icon icon="timeline-area-chart" size={22} /></div><div><div className="section-kicker">MANUFACTURING / FERMENTATION</div><h1>Batch Investigation</h1><p>Monitor fermentation progress and spot batches that need attention.</p></div><Button icon="refresh" minimal onClick={() => window.location.reload()}>Refresh data</Button></div>
      {error && <Callout className="error-callout" intent="danger">{error}</Callout>}
      <div className="investigation-metrics">
        <article className="investigation-metric"><div className="metric-topline"><span>FERMENTING BATCHES</span><span className="metric-icon blue"><Icon icon="flame" /></span></div><strong>{loading ? "—" : fermenting.length.toLocaleString()}</strong><small>Currently in active fermentation</small></article>
        <article className="investigation-metric metric-alert"><div className="metric-topline"><span>BEHIND TARGET</span><span className="metric-icon amber"><Icon icon="warning-sign" /></span></div><strong>{loading ? "—" : behindCount.toLocaleString()}</strong><small>Fermenting batches ≥ 0.008 above target</small></article>
        <article className="investigation-metric"><div className="metric-topline"><span>RECENT TANK MAINTENANCE</span><span className="metric-icon green"><Icon icon="wrench" /></span></div><strong>{loading ? "—" : maintenanceCount.toLocaleString()}</strong><small>Active batches with tank service · last 7 days</small></article>
      </div>

      <div className="investigation-grid">
        <section className="batch-list-panel">
          <div className="batch-panel-heading"><div><div className="section-kicker">PRODUCTION MONITOR</div><h2>Batch overview <span className="count-pill">{filtered.length}</span></h2></div><div className="batch-filters"><HTMLSelect aria-label="Filter by status" value={statusFilter} onChange={(event) => setStatusFilter(event.currentTarget.value)} options={[{ label: "All statuses", value: "" }, ...statuses.map((status) => ({ label: status, value: status }))]} /><HTMLSelect aria-label="Filter by tank" value={tankFilter} onChange={(event) => setTankFilter(event.currentTarget.value)} options={[{ label: "All tanks", value: "" }, ...tanks.map((tank) => ({ label: tank, value: tank }))]} /><Switch className="behind-toggle" checked={behindOnly} onChange={(event) => setBehindOnly(event.currentTarget.checked)} label="Behind target only" /></div></div>
          {loading ? <div className="investigation-loading"><Spinner /></div> : <div className="batch-table-wrap"><table className="batch-table"><thead><tr><th> BATCH ID</th><th>RECIPE</th><th>SUGAR LEVEL <span>VS TARGET</span></th><th>DAYS</th><th>TANK</th><th>STATUS</th></tr></thead><tbody>
            {filtered.map((batch) => {
              const distance = batch.delta === null ? null : Math.abs(batch.delta);
              const level = distance === null ? "unknown" : distance <= 0.005 ? "good" : distance <= 0.008 ? "watch" : "critical";
              return <tr className={selectedId === batch.id ? "selected" : ""} key={batch.id} onClick={() => setSelectedId(batch.id)}><td><strong className="batch-id">{batch.id}</strong></td><td><span className="recipe-name">{batch.recipeName}</span></td><td><span className={`sugar-compare ${level}`}><strong>{formatNumber(batch.current)}</strong><span> / {formatNumber(batch.target)}</span>{batch.delta !== null && <small>{batch.delta > 0 ? "+" : ""}{formatNumber(batch.delta)} vs target</small>}</span></td><td>{formatNumber(numeric(batch.days_fermenting), 1)}</td><td>{batch.assigned_tank_id ? <span className="tank-cell"><Icon icon="tank" />{batch.assigned_tank_id}</span> : <span className="muted-value">Unassigned</span>}</td><td><Tag minimal className={`batch-status ${statusClass(batch.status)}`}>{batch.status}</Tag></td></tr>;
            })}
            {!filtered.length && <tr><td colSpan={6} className="batch-empty">No batches match the selected filters.</td></tr>}
          </tbody></table></div>}
          <div className="batch-panel-footer"><span><i className="legend-dot good" />Within 0.005</span><span><i className="legend-dot watch" />Within 0.008</span><span><i className="legend-dot critical" />Beyond target</span><small>{batches.length} batches loaded</small></div>
        </section>
        <aside className="investigation-detail-panel">
          <div className="detail-panel-top"><div><div className="section-kicker">BATCH INVESTIGATION</div><h2>{detailBatch?.id ?? selectedId ?? "Batch detail"}</h2></div>{detailLoading && <Spinner size={18} />}</div>
          {detailError && <Callout className="detail-fetch-error" intent="danger">{detailError}</Callout>}
          {!selectedId ? <div className="detail-panel-empty"><Icon icon="search-template" /><span>Select a batch to inspect its production context.</span></div> : detailLoading && !selectedDetail ? <div className="detail-panel-loading"><Spinner /></div> : selectedDetail && detailBatch ? <div className="detail-sections">
            <details className="detail-section" open><summary><span><Icon icon="cube" />Batch</span><Icon className="section-chevron" icon="chevron-down" /></summary><div className="detail-section-body">
              <div className="detail-pair"><span>Sugar level</span><strong>{valueLabel(detailBatch.current_sugar_level)}</strong></div>
              <div className="detail-pair"><span>Temperature</span><strong>{valueLabel(detailBatch.current_temperature)}{detailBatch.current_temperature !== null ? " °C" : ""}</strong></div>
              <div className="detail-pair"><span>Days fermenting</span><strong>{valueLabel(detailBatch.days_fermenting)}</strong></div>
              <div className="detail-pair"><span>Planned start</span><strong>{dateLabel(detailBatch.planned_start)}</strong></div>
              <div className="detail-note"><span>Last operator note</span><p>{valueLabel(detailBatch.last_operator_note)}</p></div>
            </div></details>
            <details className="detail-section" open><summary><span><Icon icon="book" />Recipe</span><Icon className="section-chevron" icon="chevron-down" /></summary><div className="detail-section-body">
              <div className="detail-pair"><span>Name</span><strong>{valueLabel(recipeDetail?.name)}</strong></div>
              <div className="detail-pair"><span>Fermentation days</span><strong>{valueLabel(recipeDetail?.fermentation_days)}</strong></div>
              <div className="detail-note"><span>Sensitivity notes</span><p>{valueLabel(recipeDetail?.notes)}</p></div>
              <div className="target-sugar-highlight"><span><Icon icon="timeline-area-chart" />Target sugar at day {daysFermenting === null ? "—" : formatNumber(daysFermenting, 1)}</span><strong>{formatNumber(targetSugar)}</strong><small>Current level {formatNumber(numeric(detailBatch.current_sugar_level))}</small></div>
            </div></details>
            <details className="detail-section" open><summary><span><Icon icon="tank" />Tank + Maintenance</span><Icon className="section-chevron" icon="chevron-down" /></summary><div className="detail-section-body">
              {tankDetail ? <div className="tank-summary"><span className="tank-summary-icon"><Icon icon="tank" /></span><span><strong>{valueLabel(tankDetail.name)}</strong><small>{selectedListBatch?.assigned_tank_id ?? "Tank"}</small></span><Tag minimal className={`batch-status ${statusClass(String(tankDetail.status ?? "unknown"))}`}>{valueLabel(tankDetail.status)}</Tag></div> : <div className="detail-muted">No tank is assigned to this batch.</div>}
              <div className="maintenance-heading"><span>Maintenance history</span><Tag minimal>{tankMaintenance.length}</Tag></div>
              {tankMaintenance.length ? <div className="maintenance-history">{[...tankMaintenance].sort((a, b) => Date.parse(b.started_at ?? "") - Date.parse(a.started_at ?? "")).map((item) => <article className="maintenance-item" key={item.id}><div className="maintenance-item-top"><strong>{item.type}</strong>{maintenanceInWindow(item) && <Tag minimal intent="warning">Within fermentation window</Tag>}</div><div className="maintenance-item-meta"><span>{dateLabel(item.started_at)}</span><Tag minimal>{item.status}</Tag></div>{item.notes && <p>{item.notes}</p>}</article>)}</div> : <div className="detail-muted">No maintenance records for this tank.</div>}
            </div></details>
            <details className="detail-section" open><summary><span><Icon icon="lab-test" />Quality Tests</span><Icon className="section-chevron" icon="chevron-down" /></summary><div className="detail-section-body">
              {qualityTests.length ? <div className="quality-test-list">{[...qualityTests].sort((a, b) => Date.parse(String(b.test_date ?? "")) - Date.parse(String(a.test_date ?? ""))).map((test, index) => <article className="quality-test-item" key={String(test.id ?? index)}><div className="quality-test-top"><strong>{dateLabel(test.test_date)}</strong><span>Tested by {valueLabel(test.tested_by)}</span></div><div className="quality-test-values"><span><small>pH</small><b>{valueLabel(test.ph)}</b></span><span><small>Sugar level</small><b>{valueLabel(test.sugar_level)}</b></span></div>{test.notes !== null && test.notes !== undefined && test.notes !== "" && <p>{String(test.notes)}</p>}</article>)}</div> : <div className="detail-muted">No quality tests linked to this batch.</div>}
            </div></details>
            <details className="detail-section audit-section" open><summary><span><Icon icon="history" />Audit</span><Icon className="section-chevron" icon="chevron-down" /></summary><div className="detail-section-body">
              {auditEntries.length ? <div className="audit-list">{auditEntries.map((entry, index) => <details className="audit-entry" key={`${entry.timestamp}-${index}`}><summary><span className="audit-entry-name"><strong>{entry.action_name}</strong><small>{entry.actor}</small></span><time>{dateLabel(entry.timestamp)}</time><Icon className="audit-chevron" icon="chevron-down" /></summary><div className="audit-entry-body"><span>Parameters</span><pre>{JSON.stringify(entry.params, null, 2) ?? "null"}</pre><span>Result</span><pre>{JSON.stringify(entry.result, null, 2) ?? "null"}</pre></div></details>)}</div> : <div className="detail-muted">No audit entries for this batch.</div>}
            </div></details>
          </div> : <div className="detail-panel-empty"><Icon icon="search-template" /><span>Batch details are unavailable.</span></div>}
        </aside>
      </div>
      <footer className="page-footer"><span>Time reference <code>{import.meta.env.COURSE_NOW || "Local time"}</code></span><span>Data source <code>manufacturing.batch</code></span></footer>
    </main>
  </div>;
}
