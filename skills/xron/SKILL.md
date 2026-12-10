---
name: xron
description: scheduler, one-time, jobs, cron, delays, agents
---

# Xron

## Goal

Book deterministic one-time work at an exact future timestamp through the
`xron` scheduler instead of polling, sleeping, or letting an agent decide
when a follow-up fires. Timing belongs entirely to xron: a minutely tick
claims every job whose `runAt` is due and dispatches it.

## Input

- The xron CLI, from its standalone checkout (`nsaspy/xron` on Forgejo,
  mirror `lost-rob0t/xron` on GitHub; `nix run github:lost-rob0t/xron`).
  Resolve the binary via `XRON_BIN` or the conventional checkout
  `~/Documents/Projects/xron/bin/xron`; some deployments expose a domain
  shim (e.g. `bin/xron` in a repo) that translates vocabulary and
  forwards — prefer the shim when one exists.
- Dependencies: any POSIX sh, `jq`, coreutils.

## Output

Queued jobs survive restarts as JSON files
(`<root>/state/xron/<state>/`); `xron list` / `xron show <id>` report
them. Job lifecycle: `queue -> running -> done | failed` plus
`cancelled`; failures retry with exponential backoff, then dead-letter
to `failed/` with `lastError`. Exit codes: 0 success, 64 usage,
67 duplicate id.

## Usage

```sh
xron add (--at ISO|--epoch N|--delay SECONDS) [--cwd DIR] [--tag LABEL]
         [--max-attempts N] [--idem KEY] [--id ID] -- COMMAND [ARG...]
xron tick            # the minutely cron/timer line; cheap and idempotent
xron list | show | cancel | reschedule | retry | prune
```

Book a follow-up without ever waiting on it:

```sh
xron add --delay 3600 --idem report:q3 --cwd ~/reports -- ./render q3
xron add --at "2027-01-01T09:00:00" --tag release -- ./cut-release
```

Dispatch straight into an agent harness with the shipped runners
(`runners/<harness> [--model M] PROMPT [EXTRA...]`, exit status
propagates into xron's retry/dead-letter): `pi`, `opencode`, `claude`,
`codex`, `zara`, `agent-prolog`.

```sh
xron add --cwd ~/repo --delay 0 -- \
    ~/xron/runners/pi --model anthropic/claude-sonnet-4 "triage failing CI on main"
```

## Rules

- Never poll or sleep toward a deadline — `add` the job and move on;
  the tick fires it whether or not the booking session still exists.
- Always pass an `--idem KEY` when the same logical follow-up might be
  booked twice: queued/running re-books reschedule, done re-books are
  no-ops, failed/cancelled re-book fresh.
- A job is an argv array, not a shell line: quoting, `$`, and globs are
  never re-interpreted. Arguments must not contain newlines (rejected).
- Recurring schedules stay in cron/systemd timers; xron is one-shot only.
- Check outcomes with `xron list` / `xron show`; worker output lands in
  `$XRON_LOG_DIR/xron-<id>.log`. Treat `failed/` entries as incidents,
  not retries to schedule again blindly.
