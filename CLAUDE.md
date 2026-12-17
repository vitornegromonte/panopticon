# Project instructions

<!-- agent-kit:start -->
@.agents/base/AGENT.md
@.agents/project/AGENT.md
@.agents/python/AGENT.md
@.agents/fastapi/AGENT.md
@.agents/testing/AGENT.md
<!-- agent-kit:end -->

## Project notes

- Stack: Python 3.14, discord.py, FastAPI + uvicorn, stdlib sqlite3 (WAL), httpx,
  networkx, pydantic-settings. These dependencies are pre-approved. Ask before
  adding others.
- The dashboard is a single page: Vue 3, TypeScript, Vite, Tailwind, and
  shadcn-vue. Source is in `web/`. Use `bun`, never npm. `bun run build` in
  `web/` writes the build to `static/`, and FastAPI serves it. Commit the build
  output, so the server needs no Node at run time. Do not edit files in
  `static/` by hand. Ask before adding frontend dependencies. Add shadcn
  components with `bunx shadcn-vue@latest add <name>`. The JS testing rules do
  not apply.
- Schema: `src/discord_analytics/db/schema.sql` with `PRAGMA user_version`.
  Do not add Alembic.
- Scores are assistive evidence. The system never makes a selection decision.
- Message content is sensitive. Do not log it outside the DB. Honor deletion
  requests.
