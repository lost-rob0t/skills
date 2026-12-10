---
name: discord-reporting
description: discord, reporting, progress, announcements, milestones, agents
---

# Discord Reporting

## Goal

Report agent work to the user's Discord channel as a loop: announce a
big task when it STARTS, at major MILESTONES (gate green, repo
published, release cut), and when it FINISHES with an evidence pointer.
Anything the user flags as important is always announced.

## Input

- A short factual message; optional `--title`; optional `--level
  info|success|warning|error`; optional `--to NAME` to target a named
  webhook (e.g. `general`, `project-bot`, `music`, `zara-updates`).
- Webhook URLs resolved by the `discord-notify` skill:
  - named hooks: `${XDG_CONFIG_HOME:-~/.config}/discord-notify/webhooks/<name>.url`
    or `.local/webhooks/discord-<name>.url` walking up from cwd;
  - default hook: `${XDG_CONFIG_HOME:-~/.config}/discord-notify/webhook.url`,
    `.local/webhooks/discord.url`, or `DISCORD_NOTIFY_WEBHOOK_URL`.
- The routing contract (which purpose goes to which channel) lives in
  the global Prolog config
  `${XDG_CONFIG_HOME:-~/.config}/discord-notify/routes.pl`
  (`channel/2`, `notify_route/2`, `notify_policy/1`, maintained by the
  `/new-notify` and `/notify` commands); consult it instead of guessing
  a channel name.

## Output

One sanitized, truncated Discord message per report. Exit codes: 0
delivered, 1 delivery/validation failure, 2 no webhook resolves or
usage error. The `status` subcommand reports the resolving source
without sending; `status` without `--to` also lists configured named
webhooks.

## Usage

The `discord-report` wrapper turns the loop into three commands; it
resolves the `discord-notify` script from `DISCORD_NOTIFY_BIN`, the
installed skill adjacency, or `PATH`:

```sh
discord-report start --title "XRON-1" "extracting scheduler to standalone repo"
discord-report milestone --to project-bot --title "XRON-1" "CI green, 23 tests"
discord-report finish --to general --title "XRON-1" "published nsaspy/xron; see README"
printf '%s' "$long_report" | discord-report finish --stdin --title "XRON-1"
discord-report status
```

Each subcommand maps to a level: `start`/`milestone` -> info,
`finish` -> success; override with `--level`.

## Rules

- **Always ask the user before notifying**, unless the user explicitly
  pre-authorized that exact message in the session.
- Announce at start, at real milestones (not every step), and at finish
  with a checkable pointer (commit, run URL, report path — sanitized).
- Route by purpose via the global routes config
  (`~/.config/discord-notify/routes.pl`); when unsure which channel
  fits, ask the user instead of picking one.
- One agent announces per task; coordinate so the loop never spams.
- Never include credentials, tokens, webhook URLs, prompt or transcript
  content, or private filesystem paths; `discord-notify` enforces
  sanitization, but do not rely on it to fix careless input.
- A finish report states what changed and how it was verified; claims
  without evidence do not belong in the channel.
- If no webhook resolves, say so and continue the work — reporting is
  never a reason to block the task.
