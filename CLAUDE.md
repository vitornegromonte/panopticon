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
- No TypeScript and no JS frontend. The dashboard is static HTML with CDN
  libraries. The JS testing rules do not apply.
- Schema: `src/discord_analytics/db/schema.sql` with `PRAGMA user_version`.
  Do not add Alembic.
- Scores are assistive evidence. The system never makes a selection decision.
- Message content is sensitive. Do not log it outside the DB. Honor deletion
  requests.
