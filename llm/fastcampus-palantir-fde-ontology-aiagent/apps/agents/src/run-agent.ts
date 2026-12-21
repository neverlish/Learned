import { AsyncLocalStorage } from "node:async_hooks";
import { createServer, type Server, type ServerResponse } from "node:http";
import { context, trace, type Span } from "@opentelemetry/api";
import { NodeSDK } from "@opentelemetry/sdk-node";
import { LangfuseSpanProcessor, isDefaultExportSpan } from "@langfuse/otel";
import * as ClaudeAgentSDKModule from "@anthropic-ai/claude-agent-sdk";
import { ClaudeAgentSDKInstrumentation } from "@arizeai/openinference-instrumentation-claude-agent-sdk";
import type { Options, SDKMessage } from "@anthropic-ai/claude-agent-sdk";
import { get_object } from "./tools/shared/getObject.ts";
import { buildSchemaBlock } from "./helpers/buildSchemaBlock.ts";
import { query_objects } from "./tools/shared/queryObjects.ts";

const viewerPort = 3455;
const ontologyMcpName = "ontology";
const callerIdentity = new AsyncLocalStorage<string>();

type ClaudeAgentSDKNamespace = typeof ClaudeAgentSDKModule;
type AgentTool = NonNullable<Parameters<typeof ClaudeAgentSDKModule.createSdkMcpServer>[0]["tools"]>[number];
const mutableClaudeAgentSDK = { ...ClaudeAgentSDKModule } as ClaudeAgentSDKNamespace;
let instrumentation: ClaudeAgentSDKInstrumentation | undefined;
let instrumentedClaudeAgentSDK: ClaudeAgentSDKNamespace | undefined;
let telemetrySdk: NodeSDK | undefined;
let telemetryStart: Promise<void> | undefined;
let fetchInterceptorInstalled = false;

type ViewerEvent = {
  type: "run_started" | "tool_call" | "tool_result" | "assistant_text" | "final_result" | "error" | "run_finished";
  timestamp: string;
  [key: string]: unknown;
};

const viewerHtml = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Ontology Agent Run</title>
  <style>
    :root{color-scheme:dark;--bg:#10151d;--panel:#171f2a;--line:#293646;--text:#e8eef5;--muted:#9aabbd;--blue:#5bb8ff;--green:#61d6a0;--amber:#f3bf65;--red:#ff7c78}
    *{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 15% 0%,#1d2c3d 0,transparent 48%),var(--bg);color:var(--text);font:14px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
    header{position:sticky;top:0;z-index:2;padding:22px max(24px,calc((100vw - 980px)/2));border-bottom:1px solid var(--line);background:#111923ed;backdrop-filter:blur(12px)}
    .eyebrow{color:var(--blue);font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase}h1{font-size:22px;margin:5px 0 2px}#state{color:var(--muted);font-size:12px}
    main{max-width:980px;margin:28px auto;padding:0 24px 80px}.event{margin:12px 0;padding:16px 18px;background:var(--panel);border:1px solid var(--line);border-radius:12px;box-shadow:0 8px 26px #0002;animation:appear .2s ease-out}
    @keyframes appear{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}.event-head{display:flex;align-items:center;gap:10px;margin-bottom:9px}.badge{padding:3px 8px;border-radius:20px;background:#253447;color:var(--blue);font-size:10px;font-weight:750;letter-spacing:.06em;text-transform:uppercase}.tool_call .badge{color:var(--amber);background:#45371f}.tool_result .badge{color:var(--green);background:#1d3d32}.final_result .badge{color:var(--green);background:#1d3d32}.error .badge{color:var(--red);background:#452a2c}.time{margin-left:auto;color:#73869a;font-size:11px}.title{font-weight:650}.body{white-space:pre-wrap;overflow-wrap:anywhere;color:#d2dce6}.body:empty{display:none}pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;color:#c9d8e7;font:12px/1.55 ui-monospace,SFMono-Regular,Menlo,monospace}.content{padding-top:4px}.empty{margin-top:25vh;text-align:center;color:var(--muted)}
  </style>
</head>
<body><header><div class="eyebrow">Ontology Agent</div><h1 id="identity">Waiting for run</h1><div id="state">Connecting to live event stream…</div></header><main id="events"><div class="empty" id="empty">Agent activity will appear here.</div></main>
<script>
  const events=document.querySelector('#events'),state=document.querySelector('#state'),identity=document.querySelector('#identity'),empty=document.querySelector('#empty');
  const stream=new EventSource('/events');
  const esc=value=>typeof value==='string'?value:JSON.stringify(value,null,2);
  stream.onopen=()=>{state.textContent='Live event stream connected';};
  stream.onerror=()=>{state.textContent='Waiting for agent events…';};
  stream.onmessage=({data})=>{let event;try{event=JSON.parse(data)}catch{return}if(empty)empty.remove();if(event.identity)identity.textContent=event.identity;
    const card=document.createElement('article');card.className='event '+event.type;
    const head=document.createElement('div');head.className='event-head';const badge=document.createElement('span');badge.className='badge';badge.textContent=event.type.replaceAll('_',' ');head.append(badge);
    const title=document.createElement('span');title.className='title';title.textContent=event.name||event.message||event.title||'';head.append(title);
    const time=document.createElement('span');time.className='time';time.textContent=new Date(event.timestamp).toLocaleTimeString();head.append(time);card.append(head);
    if(event.text){const body=document.createElement('div');body.className='body';body.textContent=event.text;card.append(body)}
    const details=event.input??event.result??event.params;
    if(details!==undefined){const content=document.createElement('div');content.className='content';const pre=document.createElement('pre');pre.textContent=esc(details);content.append(pre);card.append(content)}
    events.append(card);window.scrollTo({top:document.body.scrollHeight,behavior:'smooth'});
    if(event.type==='run_finished')state.textContent='Run complete';else if(event.type==='error')state.textContent='Run ended with an error';else if(event.type==='run_started')state.textContent='Agent is working';
  };
</script></body></html>`;

let currentViewer: { server: Server; clients: Set<ServerResponse>; closed: Promise<void> } | undefined;

function emitEvent(clients: Set<ServerResponse>, event: ViewerEvent): void {
  const frame = `data: ${JSON.stringify(event)}\n\n`;
  for (const client of clients) {
    if (client.destroyed) clients.delete(client);
    else client.write(frame);
  }
}

async function startViewer(): Promise<NonNullable<typeof currentViewer>> {
  if (currentViewer) throw new Error(`The agent event viewer already has an active run at http://localhost:${viewerPort}`);
  const clients = new Set<ServerResponse>();
  let resolveClosed!: () => void;
  const closed = new Promise<void>((resolve) => { resolveClosed = resolve; });
  const server = createServer((request, response) => {
    const pathname = new URL(request.url || "/", `http://localhost:${viewerPort}`).pathname;
    if (pathname === "/") {
      response.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" });
      response.end(viewerHtml);
      return;
    }
    if (pathname === "/events") {
      response.writeHead(200, {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache, no-transform",
        Connection: "keep-alive",
      });
      response.write(": connected\n\n");
      clients.add(response);
      response.on("close", () => clients.delete(response));
      return;
    }
    response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    response.end("Not found");
  });
  currentViewer = { server, clients, closed };
  server.once("close", () => {
    currentViewer = undefined;
    resolveClosed();
  });
  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(viewerPort, "0.0.0.0", () => {
      server.removeListener("error", reject);
      resolve();
    });
  }).catch((error: unknown) => {
    currentViewer = undefined;
    throw new Error(`Could not start the agent event viewer on port ${viewerPort}: ${error instanceof Error ? error.message : String(error)}`);
  });
  return currentViewer;
}

function installFetchInterceptor(): void {
  if (fetchInterceptorInstalled) return;
  const originalFetch = globalThis.fetch.bind(globalThis);
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const identity = callerIdentity.getStore();
    const ontologyUrl = (process.env.ONTOLOGY_URL || "http://localhost:3456").replace(/\/+$/, "");
    const requestUrl = input instanceof Request ? input.url : String(input);
    if (!identity || !requestUrl.startsWith(ontologyUrl)) return originalFetch(input, init);

    const headers = new Headers(input instanceof Request ? input.headers : undefined);
    new Headers(init?.headers).forEach((value, name) => headers.set(name, value));
    headers.set("x-caller-identity", identity);
    return originalFetch(input, { ...init, headers });
  }) as typeof fetch;
  fetchInterceptorInstalled = true;
}

async function initializeTelemetry(): Promise<void> {
  if (telemetryStart) return telemetryStart;
  instrumentation = new ClaudeAgentSDKInstrumentation();
  telemetrySdk = new NodeSDK({
    spanProcessors: [new LangfuseSpanProcessor({
      shouldExportSpan: ({ otelSpan }) =>
        isDefaultExportSpan(otelSpan) ||
        otelSpan.instrumentationScope.name === "agents.run-agent" ||
        otelSpan.instrumentationScope.name === "@arizeai/openinference-instrumentation-claude-agent-sdk",
    })],
    instrumentations: [instrumentation],
  });
  telemetryStart = Promise.resolve(telemetrySdk.start()).then(() => {
    instrumentedClaudeAgentSDK = instrumentation!.manuallyInstrument(mutableClaudeAgentSDK);
  });
  await telemetryStart;
}

function addRuntimeContextToSystemPrompt(
  systemPrompt: Options["systemPrompt"],
  schemaBlock: string,
  courseNow: string | undefined,
): Options["systemPrompt"] {
  const dateInstruction = courseNow
    ? `COURSE_NOW override date: ${courseNow}. Treat COURSE_NOW as the date to use for all time-relative reasoning about ontology data.`
    : "COURSE_NOW is not set. Use the current date for time-relative reasoning about ontology data.";
  const contextPrefix = `<ontology-schema>\n${schemaBlock}\n</ontology-schema>\n\n${dateInstruction}`;
  if (typeof systemPrompt === "string") return `${contextPrefix}\n\n${systemPrompt}`;
  if (Array.isArray(systemPrompt)) return [contextPrefix, ...systemPrompt];
  if (systemPrompt?.type === "preset") {
    return { ...systemPrompt, append: [contextPrefix, systemPrompt.append].filter(Boolean).join("\n\n") };
  }
  return { type: "preset", preset: "claude_code", append: contextPrefix };
}

function event(type: ViewerEvent["type"], payload: Record<string, unknown> = {}): ViewerEvent {
  return { type, timestamp: new Date().toISOString(), ...payload };
}

function record(value: unknown): Record<string, unknown> | undefined {
  return value && typeof value === "object" ? value as Record<string, unknown> : undefined;
}

function collectStreamEvent(message: SDKMessage, clients: Set<ServerResponse>): string | undefined {
  if (message.type === "assistant") {
    for (const block of message.message.content) {
      if (block.type === "text" && block.text.trim()) {
        emitEvent(clients, event("assistant_text", { text: block.text }));
      } else if (block.type === "tool_use") {
        emitEvent(clients, event("tool_call", { name: block.name, toolUseId: block.id, input: block.input }));
      }
    }
  } else if (message.type === "user" && Array.isArray(message.message.content)) {
    for (const item of message.message.content) {
      const block = record(item);
      if (block?.type === "tool_result") {
        const result = block.content;
        emitEvent(clients, event("tool_result", {
          toolUseId: block.tool_use_id,
          result: typeof result === "string" ? result : result ?? message.tool_use_result,
          isError: block.is_error === true,
        }));
      }
    }
  } else if (message.type === "result") {
    const resultMessage = message as Extract<SDKMessage, { type: "result" }> & { result?: string; is_error?: boolean };
    const resultText = resultMessage.result ?? JSON.stringify(resultMessage);
    emitEvent(clients, event("final_result", { text: resultText, subtype: resultMessage.subtype }));
    return resultText;
  }
  return undefined;
}

export type RunAgentArguments = {
  identity: string;
  prompt: string;
  tools: AgentTool[];
  options?: Options;
};

/** Run a constrained ontology agent and stream its activity on localhost:3455. */
export async function runAgent({ identity, prompt, tools, options = {} }: RunAgentArguments): Promise<string> {
  if (!identity.trim()) throw new Error("runAgent requires a non-empty identity");
  installFetchInterceptor();
  const viewer = await startViewer();
  try {
    await initializeTelemetry();
  } catch (error) {
    viewer.server.close();
    await viewer.closed;
    throw error;
  }
  let span: Span | undefined;
  let finalResult = "";
  let failure: unknown;
  emitEvent(viewer.clients, event("run_started", { identity }));

  try {
    await callerIdentity.run(identity, async () => {
      const schemaBlock = await buildSchemaBlock();
      const courseNow = process.env.COURSE_NOW;
      const mcpServer = ClaudeAgentSDKModule.createSdkMcpServer({
        name: ontologyMcpName,
        version: "1.0.0",
        tools,
      });
      const allowedTools = new Set(tools.map((tool) => `mcp__${ontologyMcpName}__${tool.name}`));
      const agentOptions: Options = {
        ...options,
        tools: [],
        allowedTools: [...allowedTools],
        disallowedTools: [...new Set([...(options.disallowedTools ?? []), "Bash", "Read"])],
        permissionMode: "dontAsk",
        strictMcpConfig: true,
        agents: {},
        plugins: [],
        settingSources: [],
        mcpServers: { [ontologyMcpName]: mcpServer },
        canUseTool: async (toolName, input, permissionOptions) => {
          if (allowedTools.has(toolName) && permissionOptions.mcpServer?.source === "sdk" && permissionOptions.mcpServer.name === ontologyMcpName) {
            return { behavior: "allow", updatedInput: input };
          }
          return { behavior: "deny", message: `Tool ${toolName} is not permitted. Use only the ontology tools.` };
        },
        systemPrompt: addRuntimeContextToSystemPrompt(options.systemPrompt, schemaBlock, courseNow),
      };

      const tracer = trace.getTracer("agents.run-agent");
      await tracer.startActiveSpan(identity, { attributes: { "langfuse.trace.name": identity } }, async (activeSpan) => {
        span = activeSpan;
        try {
          const tracedContext = trace.setSpan(context.active(), activeSpan);
          await context.with(tracedContext, async () => {
            for await (const message of instrumentedClaudeAgentSDK!.query({ prompt, options: agentOptions })) {
              finalResult = collectStreamEvent(message, viewer.clients) ?? finalResult;
            }
          });
        } finally {
          activeSpan.end();
        }
      });
    });
    return finalResult;
  } catch (error) {
    failure = error;
    span?.recordException(error instanceof Error ? error : new Error(String(error)));
    emitEvent(viewer.clients, event("error", { message: error instanceof Error ? error.message : String(error) }));
    throw error;
  } finally {
    emitEvent(viewer.clients, event("run_finished", { identity, failed: failure !== undefined }));
    for (const client of viewer.clients) client.end();
    viewer.server.close();
    await viewer.closed;
    if (telemetrySdk) {
      try {
        await telemetrySdk.shutdown();
      } catch (error) {
        console.error("Telemetry shutdown failed:", error instanceof Error ? error.message : String(error));
      }
    }
  }
}
