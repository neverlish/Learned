import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { loadEnv } from "vite";

const repoRoot = fileURLToPath(new URL("../../", import.meta.url));

export default defineConfig(({ mode }) => ({
  envDir: repoRoot,
  define: {
    "import.meta.env.COURSE_NOW": JSON.stringify(loadEnv(mode, repoRoot, "").COURSE_NOW ?? ""),
  },
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:3001" } },
}));
