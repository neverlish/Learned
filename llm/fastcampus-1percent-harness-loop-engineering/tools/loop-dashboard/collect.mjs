#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude'), 'projects');
const prices = JSON.parse(fs.readFileSync(path.join(here, 'prices.json'), 'utf8'));
const emptyTokens = () => ({ input: 0, output: 0, cacheWrite5m: 0, cacheWrite1h: 0, cacheRead: 0 });
const num = (v) => Number.isFinite(Number(v)) ? Number(v) : 0;
const modelPrice = (model) => prices.models[model] ?? prices.models[model?.toLowerCase()];

function readTranscript(file, session) {
  let lines;
  try { lines = fs.readFileSync(file, 'utf8').split('\n'); } catch { return; }
  for (const line of lines) {
    if (!line.trim()) continue;
    let row;
    try { row = JSON.parse(line); } catch { continue; }
    if (row.type === 'ai-title' && row.aiTitle) session.title = row.aiTitle;
    if (row.type === 'queue-operation' && row.operation === 'enqueue') session.firings++;
    if (row.type === 'user' && typeof row.message?.content === 'string' && /\/loop\b/.test(row.message.content)) session.loopHint = true;
    if (row.type !== 'assistant' || !row.message?.usage) continue;
    const usage = row.message.usage;
    const id = row.message.id || `${file}:${row.timestamp}:${session.rawMessages.length}`;
    const cache5 = num(usage.cache_creation?.ephemeral_5m_input_tokens);
    const cache1 = num(usage.cache_creation?.ephemeral_1h_input_tokens);
    const totalCacheWrite = num(usage.cache_creation_input_tokens);
    const fallbackCache5 = cache5 + cache1 === 0 ? totalCacheWrite : cache5;
    const tokens = { input: num(usage.input_tokens), output: num(usage.output_tokens), cacheWrite5m: fallbackCache5, cacheWrite1h: cache5 + cache1 === 0 ? 0 : cache1, cacheRead: num(usage.cache_read_input_tokens) };
    const msg = { id, ts: row.timestamp || '', model: row.message.model || 'unknown', tokens, sidechain: Boolean(row.isSidechain) };
    const oldIndex = session.rawMessages.findIndex((item) => item.id === id);
    if (oldIndex >= 0) session.rawMessages[oldIndex] = msg;
    else session.rawMessages.push(msg);
  }
}

function costFor(message) {
  const price = modelPrice(message.model);
  if (!price || price.inputUsdPerMtok == null || price.outputUsdPerMtok == null) return null;
  const t = message.tokens;
  return t.input * price.inputUsdPerMtok / 1e6 + t.output * price.outputUsdPerMtok / 1e6 + t.cacheWrite5m * price.inputUsdPerMtok * 1.25 / 1e6 + t.cacheWrite1h * price.inputUsdPerMtok * 2 / 1e6 + t.cacheRead * price.inputUsdPerMtok * .1 / 1e6;
}

const sessions = new Map();
if (fs.existsSync(root)) {
  for (const project of fs.readdirSync(root, { withFileTypes: true }).filter((entry) => entry.isDirectory())) {
    const projectPath = path.join(root, project.name);
    for (const file of fs.readdirSync(projectPath).filter((name) => name.endsWith('.jsonl'))) {
      const sessionId = file.slice(0, -6);
      const session = { sessionId, slug: project.name, title: sessionId.slice(0, 8), firings: 0, loopHint: false, rawMessages: [] };
      readTranscript(path.join(projectPath, file), session);
      const subDir = path.join(projectPath, sessionId, 'subagents');
      if (fs.existsSync(subDir)) for (const agent of fs.readdirSync(subDir).filter((name) => name.endsWith('.jsonl'))) readTranscript(path.join(subDir, agent), session);
      session.rawMessages.sort((a, b) => a.ts.localeCompare(b.ts));
      const grouped = new Map();
      const tokens = emptyTokens();
      let costUsd = 0, hasUnpriced = false, subagentCostUsd = 0;
      const perMessage = [];
      for (const msg of session.rawMessages) {
        for (const key of Object.keys(tokens)) tokens[key] += msg.tokens[key];
        const cost = costFor(msg);
        if (cost == null) hasUnpriced = true; else { costUsd += cost; if (msg.sidechain) subagentCostUsd += cost; }
        const group = grouped.get(msg.model) || { model: msg.model, costUsd: 0, tokens: emptyTokens(), unpriced: false };
        for (const key of Object.keys(tokens)) group.tokens[key] += msg.tokens[key];
        if (cost == null) group.unpriced = true; else group.costUsd += cost;
        grouped.set(msg.model, group);
        perMessage.push({ ts: msg.ts, ctxTokens: msg.tokens.input + msg.tokens.cacheWrite5m + msg.tokens.cacheWrite1h + msg.tokens.cacheRead, costUsd: cost });
      }
      if (!session.rawMessages.length && !session.firings) continue;
      const timestamps = session.rawMessages.map((item) => item.ts).filter(Boolean).sort();
      sessions.set(`${project.name}/${sessionId}`, { sessionId, title: session.title, project: project.name, isLoop: session.firings > 0 || session.loopHint, firings: session.firings, messages: session.rawMessages.length, tokens, costUsd: hasUnpriced ? null : costUsd, knownCostUsd: costUsd, unpricedModels: [...grouped.values()].filter((g) => g.unpriced).map((g) => g.model), byModel: [...grouped.values()].map(({ unpriced, ...g }) => ({ ...g, costUsd: unpriced ? null : g.costUsd })), subagentCostUsd, firstSeen: timestamps[0] || null, lastSeen: timestamps.at(-1) || null, perMessage });
    }
  }
}
const data = { generatedAt: new Date().toISOString(), projects: [...new Set([...sessions.values()].map((s) => s.project))].sort().map((slug) => ({ slug, sessions: [...sessions.values()].filter((s) => s.project === slug).sort((a, b) => (b.knownCostUsd || 0) - (a.knownCostUsd || 0)) })) };
if (process.argv.includes('--json')) console.log(JSON.stringify(data));
else {
  const rows = data.projects.flatMap((project) => project.sessions).filter((session) => session.isLoop);
  console.log(`Loop sessions: ${rows.length} | Projects: ${new Set(rows.map((s) => s.project)).size}`);
  console.table(rows.map((s) => ({ title: s.title, project: s.project, firings: s.firings, messages: s.messages, tokens: Object.values(s.tokens).reduce((a, b) => a + b, 0), cost: s.costUsd == null ? 'unpriced' : `$${s.costUsd.toFixed(4)}` })));
}
