# 👁️ Panopticon - Discord Analytics

A Discord bot collects messages from one server. A dashboard shows activity and
collaboration. A small language model (SLM) can score members against a rubric.
Scores are assistive evidence. A human makes the final decision.

## Requirements

- Python 3.12 or newer. This project uses `uv`.
- A Discord application with the Message Content intent.
- An OpenAI-compatible chat endpoint for the SLM. The default is Ollama at
  `http://localhost:11434/v1`. Install Ollama before you run the evaluator.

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
Scores are versioned by the rubric and the prompt.

Start Ollama first, or set `JUDGE_BASE_URL` to another OpenAI-compatible
endpoint. Set `JUDGE_MODEL` to the model name. A local 4B to 8B model works for
small servers. Large batches on CPU are slow.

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
- messages per day, top members, top channels, and activity by hour;
- per-member collaboration metrics and evaluation scores with evidence;
- a network graph of replies and mentions.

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
- The dashboard loads Chart.js and Cytoscape from a CDN. The browser needs
  internet access.
- There is no automatic retention job. Delete old data on a schedule that you
  control.
