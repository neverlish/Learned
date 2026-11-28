#!/usr/bin/env node
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const here = path.dirname(fileURLToPath(import.meta.url));
const port = Number(process.env.PORT || 3170);
let cached = null, cachedAt = 0;
const server = http.createServer((req, res) => {
  if (req.url === '/api/sessions') {
    if (!cached || Date.now() - cachedAt > 5000) {
      const result = spawnSync(process.execPath, [path.join(here, 'collect.mjs'), '--json'], { encoding: 'utf8', maxBuffer: 50 * 1024 * 1024 });
      if (result.status !== 0) { res.writeHead(500, { 'content-type': 'application/json; charset=utf-8' }); res.end(JSON.stringify({ error: result.stderr || '수집에 실패했습니다.' })); return; }
      cached = result.stdout; cachedAt = Date.now();
    }
    res.writeHead(200, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'access-control-allow-origin': '*' }); res.end(cached); return;
  }
  if (req.url === '/' || req.url === '/index.html') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' }); res.end(fs.readFileSync(path.join(here, 'dashboard.html'))); return;
  }
  if (req.url === '/favicon.ico') { res.writeHead(204); res.end(); return; }
  res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }); res.end('Not found');
});
server.listen(port, '127.0.0.1', () => console.log(`Loop dashboard: http://127.0.0.1:${port}`));
