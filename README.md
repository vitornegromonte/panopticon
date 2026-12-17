# 👁️ Panopticon - Discord Analytics

A Discord bot collects messages from one server. A dashboard shows activity and
collaboration. A small language model (SLM) can score members against a rubric.
Scores are assistive evidence. A human makes the final decision.

The dashboard is in Brazilian Portuguese. The screenshots show synthetic data.

![Visão geral: indicadores, mensagens por dia e participação por canal](docs/screenshots/visao-geral.png)

| Atividade | Rede de colaboração |
| --- | --- |
| ![Ritmo de atividade por dia da semana e hora](docs/screenshots/atividade.png) | ![Grafo de colaboração com um membro selecionado](docs/screenshots/rede.png) |

![Painel do membro com métricas, histórico e notas com evidências](docs/screenshots/membro.png)

## Requirements

- Python 3.12 or newer. This project uses `uv`.
- A Discord application with the Message Content intent.
- An OpenAI-compatible chat endpoint for the judge. The default is OpenRouter
  at `https://openrouter.ai/api/v1`. You need an OpenRouter API key.
- [bun](https://bun.sh), only if you change the dashboard source in `web/`.

## Discord setup

1. Create an application at <https://discord.com/developers/applications>.
2. Open **Bot** and enable **Message Content Intent**.
3. Invite the bot with **View Channels** and **Read Message History**.
4. Copy `.env.example` to `.env` and set `DISCORD_TOKEN`.
5. Keep `.env` private: `chmod 600 .env`.

The bot stores messages from the guilds it joins. Use it in one server only.

## Install and run

```sh
uv sync
uv run discord-analytics
```

This starts the bot and the dashboard on <http://127.0.0.1:8000>.

Read older history once:

```sh
uv run discord-analytics-backfill --days 90
```

The backfill reads text channels. It skips threads and forums.

## Evaluation

Edit `rubric.json` before the first run. Each variable has a description and
anchors for scores 1, 3, and 5. The rubric is the selection criteria, so define
it with the people who own the process.

```sh
uv run discord-analytics-eval --days 7
```

The evaluator scores members with at least 10 messages. It uses a window that
ends at UTC midnight. A second run on the same day replaces the same rows.
Scores are versioned by the rubric and the prompt. The log line `Scored N
members` counts the members it tried. Look for `Skipped` lines to find failures.

The judge uses OpenRouter by default. Create a key at <https://openrouter.ai/keys>
and set it in `.env`:

```sh
JUDGE_BASE_URL=https://openrouter.ai/api/v1
JUDGE_MODEL=openai/gpt-4o-mini
JUDGE_API_KEY=your-openrouter-key
```

Set `JUDGE_MODEL` to any model ID from the OpenRouter model list. Each request
goes to OpenRouter, which forwards it to the model provider. Check the provider
data-use terms before you send member messages.

### Reasoning models and rate limits

Some models think before they answer. Their thinking tokens count against
`JUDGE_MAX_TOKENS`. If the cap is too low, the reply is empty and the log says
`finish reason: length`. Raise the cap. A small reasoning model such as
`liquid/lfm-3-1.7b:free` needs about 12000:

```sh
JUDGE_MODEL=liquid/lfm-3-1.7b:free
JUDGE_MAX_TOKENS=12000
```

Free models share a rate limit with other users. When the provider answers
`429`, the judge waits and tries again. It uses the `Retry-After` header, or
waits 2, 4, 8, 16, and 32 seconds. No single wait is longer than 60 seconds. If
the limit lasts, the evaluator skips that member and goes on. Run the evaluator
again later, or use your own provider key.

### Use Ollama

Ollama runs a model on your machine. Start Ollama, then set:

```sh
JUDGE_BASE_URL=http://localhost:11434/v1
JUDGE_MODEL=qwen3:8b
JUDGE_API_KEY=ollama
```

A local 4B to 8B model works for small servers. Large batches on CPU are slow.

### Use Gemini

Gemini has an OpenAI-compatible endpoint. The same client works without code
changes. Get a key from Google AI Studio, then set these values in `.env`:

```sh
JUDGE_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
JUDGE_MODEL=gemini-2.5-flash
JUDGE_API_KEY=your-google-ai-studio-key
JUDGE_MAX_TOKENS=8192
```

Gemini counts thinking tokens against the output cap. Keep the cap high, or the
reply can be empty. Check the current model list, because Google retires old
model names.

Gemini is a cloud service. Each request sends member messages to Google. Check
the data-use terms of your tier and tell members before you send content. The
free tier has rate limits. The evaluator sends one request per member.

## Dashboard

The dashboard shows:

- total messages, active members, channels, and average length;
- messages per day, channel share, activity by weekday and hour, and a heatmap;
- top members, replies and mentions sent, and messages against reach;
- a network graph of replies and mentions, with a tie-strength filter;
- a member panel with collaboration metrics and evaluation scores with evidence.

The dashboard is one page with a sticky menu: overview, activity, network, and
members. Click a member in a chart, a table, or the graph to open the member
panel. The 7, 30, and 90 day range is in the URL (`?days=30`), and so is the open
member (`?member=ID`), so you can share a link. Old `/member` and `/network`
links redirect to the page.

The dashboard has no login. Bind it to `127.0.0.1`. On a remote host, use an SSH
tunnel:

```sh
ssh -L 8000:127.0.0.1:8000 user@host
```

## Privacy and law

The database holds personal data. Message content is sensitive.

- Tell members what you collect and why. Get consent where the law requires it.
- Process only channels that the selection process needs.
- Use the scores as evidence. Do not let a model make the decision alone.
- Delete a user's data on request:

```sh
uv run discord-analytics-delete-user USER_ID
```

- Set a retention period and delete old rows when it ends.
- Do not use the message content to train an AI model.

Check the Discord Developer Policy and your local law (for example LGPD or
GDPR). Get legal advice for a selection process.

## Development

```sh
uv run pytest
uv run ruff check .
uv run mypy
```

The dashboard source is in `web/`: Vue 3, TypeScript, Vite, Tailwind, and
[shadcn-vue](https://www.shadcn-vue.com). Use `bun`, not npm.

```sh
cd web
bun install
bun run dev     # dev server with API proxy to 127.0.0.1:8000
bun run build   # type-check, then write to ../static
```

Commit the build in `static/`, so the server does not need Node. The design
tokens (colors and radius) are CSS variables at the top of `web/src/style.css`.
Add a shadcn component with `bunx shadcn-vue@latest add <name>`.

## Run with systemd

Copy `deploy/discord-analytics.service` to `/etc/systemd/system/`. Check the
paths and the user. Then run:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now discord-analytics
```

## Limitations

- Backfill ignores threads, forums, and direct messages.
- The dashboard does not filter by guild yet.
- The dashboard loads the Inter font from Google Fonts. Without internet access,
  the browser uses a system font.
- There is no automatic retention job. Delete old data on a schedule that you
  control.
