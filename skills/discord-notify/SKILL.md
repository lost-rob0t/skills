---
name: discord-notify
description: discord, webhook, announce, notifications, progress, agents
---

# Discord Notify

## Goal

Announce big-task start, finish, and major progress milestones to a
Discord channel through a stored webhook URL, with enforced
sanitization of credentials, secrets, webhook URLs, and private paths.

## Input

- A Discord incoming webhook URL stored outside any git repository:
  - user-global: `${XDG_CONFIG_HOME:-~/.config}/discord-notify/webhook.url`
  - per-repo override: `.local/webhooks/discord.url` (callers keep it gitignored)
- Or the `DISCORD_NOTIFY_WEBHOOK_URL` environment variable.
- A short message, optional `--title`, optional `--level info|success|warning|error`.

## Output

A delivered Discord message, sanitized and truncated to 1900 chars.
Exit codes: 0 delivered, 1 delivery or validation failure, 2 no URL
resolves or usage error. `status` reports the resolving source with a
masked webhook id; nothing sensitive is printed.

## Usage

Run from the skill directory:

```sh
scripts/discord-notify init --url -                 # paste URL on stdin; validated before storing
scripts/discord-notify init --url "$URL" --scope repo
scripts/discord-notify status                       # which source resolves, masked id
scripts/discord-notify send "Started ZARA-123: release build" --level info
scripts/discord-notify send --level success --title "ZARA-123" "merged abc123, gate green"
printf '%s' "$report" | scripts/discord-notify send --stdin --title "report"
```

## Workflow

Announce when you START a big task, when you FINISH it, and at major
progress milestones. One short factual sanitized line per announce,
including the issue, PR, or commit reference. Never include
credentials, tokens, prompt or transcript content, private paths, or
the webhook URL itself.

## Rules

- The script never prints the webhook URL. `init` validates the
  webhook with a GET before writing anything and fails closed on a bad
  status, invalid JSON, or a missing id.
- Sanitization is enforced, not advisory: webhook URLs, authorization
  and bearer headers, credential assignments, and long secret runs are
  redacted; 40-hex git SHAs survive; `/home/<user>/` becomes `~/`.
- Resolution order: `--url-file` flag, then `DISCORD_NOTIFY_WEBHOOK_URL`,
  then the nearest `.local/webhooks/discord.url` walking up from cwd,
  then the user-global config file. Missing or empty files are skipped.
- Stored files are mode 0600 inside 0700 directories; `--force` is
  required to overwrite an existing stored URL.
- Only one agent announces per task to avoid duplicate spam.

## Portability

Python 3 standard library only: no third-party dependencies, no
personal paths. Works in any harness with python3 and outbound HTTPS.
