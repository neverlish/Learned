## Project Overview

`order-ops` is a repository for practicing developer workflows using a small application that connects order, payment, inventory, and admin functions. The application is built with TypeScript on Node.js using Express, and stores products and orders in in-memory maps and payment attempts in an in-memory array.

## Before Editing

- Read `labs/CONVENTIONS.md` before choosing where to put repository artifacts; keep lab materials under `labs/` unchanged during lab work.
- Inspect task-relevant notes, source files, and tests. Separate code-confirmed behavior from assumptions and policy, and leave unresolved policy decisions to the user.

## Commands

Package scripts (`package.json`):

- `npm run dev` — run the development server with file watching.
- `npm start` — run the server once.
- `npm test` — run Vitest.
- `npm run lint` — lint `src/` and `tests/` with ESLint.
- `npm run typecheck` — run TypeScript checking without emitting files.

Lab checks documented in `INTRO.md`:

- `node labs/tools/check.mjs env` — check the lab environment.
- `node labs/tools/check.mjs NN` — run the cumulative self-check through lab `NN`.
