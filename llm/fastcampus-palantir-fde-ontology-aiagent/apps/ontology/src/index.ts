import "./course-clock.ts";
import { serve } from "@hono/node-server";
import { Hono } from "hono";
import { metaRoutes } from "./routes/meta.ts";
import { objectRoutes } from "./routes/objects.ts";
import { actionRoutes } from "./routes/actions.ts";

const app = new Hono();

app.get("/health", (c) => c.json({ status: "ok" }));
app.route("/api/objects", metaRoutes);
app.route("/api/objects", objectRoutes);
app.route("/api/objects", actionRoutes);

const port = Number(process.env.PORT ?? 3001);

serve({ fetch: app.fetch, port }, (info) => {
  console.log(`Ontology API listening on http://localhost:${info.port}`);
});
