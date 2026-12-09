# skills

Reusable agent skills as small operational contracts.

This repository is the source for skills that can be installed into different agent runtimes without requiring the author's workstation, dotfiles, usernames, hosts, or private infrastructure.

## Semantics

A skill should describe the smallest repeatable procedure that changes an agent's behavior.

- Keep `SKILL.md` short. Prefer roughly 80 lines or less when the task allows it.
- Keep front-matter `description` extremely short: 2–8 comma-separated keywords, no prose.
- Describe capabilities and dependencies, not one person's machine layout.
- Put deterministic work in scripts beside the skill.
- Put long explanations, examples, and integration notes in `references/` or `docs/`.
- Do not duplicate policy between skills. Compose or link instead.
- Preserve the user's existing configuration model rather than forcing the author's.

See [`docs/semantics.md`](docs/semantics.md), [`docs/portability.md`](docs/portability.md), and [`docs/formats.md`](docs/formats.md).

## Layout

```text
skills/<skill>/SKILL.md    canonical platform-neutral skill contract
docs/                      repository-wide semantics and conventions
AGENTS.md                   canonical contributor/agent rules
flake.nix                   canonical catalog plus client deployment adapters
```

Client-specific paths are deployment views. Do not maintain separate editable copies for OpenCode, Claude, Codex, Cursor, Copilot, Agent Zero, or another compatible runtime.

## Skills

- `a0-live-debug` - a0, agent-zero, docker, live-debug, scheduler, tasks, csrf, chats.
- `activitywatch-analyze` - activitywatch, analysis, time-use, workflow-patterns, privacy.
- `activitywatch-group` - activitywatch, window-groups, qtile, clustering, routing.
- `activitywatch-productivity` - activitywatch, productivity, friction, routines, recommendations.
- `activitywatch-visualize` - activitywatch, visualization, timelines, heatmaps, privacy.
- `android-adb-deploy` - android, adb, wireless-debugging, apk, build, deploy, wearos.
- `debug-system` - debug, cpu, io, memory, pressure, diagnostics, performance.
- `discord-notify` - discord, webhook, announce, notifications, progress, agents.
- `discover-workflows` - discover repeated Bash, Emacs, and ActivityWatch workflows for dotfiles suggestions.
- `dotfiles-workflow` - dotfiles, declarative-config, nix, home-manager, mcp.
- `emacs-eval` - emacs, emacsclient, elisp, daemon, evaluation, batch.
- `emacs-org-todo` - org, todo, org-ql, agenda, capture, clocking.
- `forgejo-repo-bootstrap` - forgejo, repositories, adard, issues, bootstrap, provenance.
- `forgejo-skill-edit` - skills, forgejo, editing, validation, gitflow, pull-request, CI.
- `free-resources` - memory, cpu, resources, kill, consent, cleanup.
- `git` - git, forgejo, github, hosting, remote, fallback, pr, issues.
- `git-worktrees` - git, worktrees, parallel-work, branch-isolation, pr-review, cleanup.
- `impeccable` - design, frontend, ui, ux, audit, polish, accessibility, impeccable. External integration of `pbakaus/impeccable` (Apache-2.0).
- `grill` - evidence-based aggressive cross-examination of plans and implementations.
- `llm-worker` - remote-shell, opencode, ssh, project-isolation.
- `merge-on-green` - exact-head GitHub and Forgejo merge gating.
- `nix-remote-build` - nix, remote-build, ssh-ng, flakes, copy-back.
- `node-red-starintel` - node-red, starintel, prolog-rlm, hackmode, palettes, flows, examples, deploy.
- `opencode-orchestrate` - continuation, status, handoff, and autonomous execution.
- `opencode-worker` - opencode, worker, models, retries, isolation, automation.
- `prolog-project-kb` - prolog, memory, todo, debugging, tools, knowledge.
- `prolog-reasoning` - prolog, symbolic-reasoning, constraints, verification, mcp.
- `prolog-verification` - prolog, verification, evidence, invariants, worktrees, brave, hooks.
- `project-resume` - resume, handoff, prolog, todos, project-kb, session-state.
- `qtile-confirm` - qtile, screenshots, vision, visual-regression, bar-layout.
- `qtile-debug` - qtile, diagnostics, logs, IPC, crash-analysis.
- `qtile-edit` - qtile, literate-config, tangle, configuration, tests.
- `qtile-reload` - qtile, reload, IPC, validation, runtime-verification.
- `rage` - rage, issues, research, design, tdd, verification, ci, merge.
- `skill-edit` - skills, editing, validation, gitflow, pull-request, CI.
- `skill-scope` - explicit project-local versus global skill discovery and ownership.
- `skill-portability` - portability, dependencies, configuration, redaction, adapters.
- `star-lang` - star-lang, common-lisp, compiler, runtime, actors, manifests, nix.
- `starintel-actor-create` - starintel, actors, star-lang, sento, plugins, manifests, testing.
- `starintel-auto-dig` - starintel, auto-dig, osint, recursion, documents, relations, validation.
- `starintel-credential-lifecycle` - starintel, api-keys, scopes, rotation, agent-zero, easypg.
- `starintel-document-create` - starintel, documents, relations, schema, validation, local-db.
- `starintel-ingest` - starintel, ingest, jsonl, local-db, remote-api, validation.
- `starintel-local-search` - starintel, local-search, jsonl, ndjson, relations, corpus.
- `starintel-osint` - starintel, osint, research, evidence, provenance, corroboration, sources.
- `starintel-repo-bootstrap` - github, repositories, adard, issues, bootstrap, provenance.
- `starintel-spec-version` - starintel, schema, versioning, release, lock, conformance.
- `starintel-wearos-release` - starintel, wearos, android, release, apk, github, nix, tagging.
- `status-update` - notify-send, dunst, libnotify, desktop-notifications, status, task-completion.
- `sudo` - sudo, privilege-escalation, desktop-portals, xdg-desktop-portal, polkit, authentication.
- `task-steward-bootstrap` - steward, bootstrap, a0, opencode, agents, adapters.
- `task-steward-worker` - steward, rage, leases, fencing, heartbeat, receipts.
- `youtube-context` - youtube, transcripts, yt-dlp, whisper, video-context.
- `worker-orchestration` - bounded model routing, delegation, fleets, and review workers.
- `zara-mcp` - zara, mcp, stdio, http, tools, resources, prompts, debugging.
- `zara-phone-pair` - zara, phone, pairing, adb, wireless-debugging, curve, enrollment, android.
- `zeromq-design` - zeromq, architecture, moped, topology, contracts, simplicity.
- `zeromq-guide` - zeromq, zguide, patterns, architecture, routing, reliability.
- `zeromq-operations` - zeromq, debugging, backpressure, threading, monitoring, shutdown.
- `zeromq-protocol` - zeromq, protocols, framing, state-machines, flow-control, serialization.
- `zeromq-pubsub` - zeromq, pubsub, xpub, state-replication, slow-subscriber, lvc.
- `zeromq-reliability` - zeromq, reliability, retries, heartbeats, idempotency, recovery.
- `zeromq-routing` - zeromq, router, dealer, envelopes, brokers, peer-routing.
- `zeromq-security` - zeromq, security, curve, zap, authentication, encryption.

## Portable dependencies

A skill may require Git, Nix, Home Manager, an MCP server, a program, or another capability. State that requirement directly.

Do not make `lost-rob0t/dotfiles`, `$HOME/.dotfiles`, a specific username, hostname, or private service a universal dependency. If an author-specific setup is useful, keep it as a narrowly scoped compatibility path and document the generic requirement first.

When configuration is needed, discover the user's actual configuration source. If the agent is authorized and has the tools, it may edit that source and document the change. Otherwise, provide the minimum configuration the user must add.

## Import privacy and attribution

External agent backups are source material only. Strip target-specific operational data, credentials, private infrastructure, client identifiers, addresses, scan output, session state, and collected evidence before committing an imported skill. Preserve reusable procedures, tooling, validation logic, scripts, references, and assets.

Externally authored skills remain externally authored after import or adaptation. Preserve the upstream project/source URL, author or organization attribution, license, and a version/tag/revision when available. Put provenance in `SKILL.md` metadata and make attribution visible in the skill or a linked reference; do not imply the repository maintainer created upstream work.

Raw backups and redaction maps do not belong in this repository, issues, PRs, or CI logs.

## Flake and adapters

The flake exports the canonical catalog as `lib.skills` and `lib.skillNames`. Existing consumers may continue using the compatibility aliases `lib.opencodeSkills` and `lib.opencodeSkillNames`. The worker helper is installable as `packages.<system>.opencode-worker` or the default package.

Skill support scripts are executable helpers invoked from their skill directory: `skills/llm-worker/scripts/llm-worker-exec` (remote project shell), `skills/nix-remote-build/scripts/nix-remote-build` (remote-only Nix builds with local realization), `skills/opencode-worker/scripts/opencode-worker` (Unix-filter worker contract), `skills/opencode-worker/scripts/resolve-model` (logical model resolution against the live catalog), `skills/merge-on-green/scripts/merge-on-green` (exact-head GitHub/Forgejo merge gating), `skills/git/scripts/sync-remotes` (canonical/mirror branch drift reporting), `skills/skill-scope/scripts/skill-scope` (project-local versus global skill inventory), and `skills/starintel-spec-version/scripts/starintel_spec_version.py` (read-only StarIntel schema-lock resolution).

Per-client outputs cover OpenCode, Claude Code, generic Agent Skills, Codex, Cursor, GitHub Copilot, and Agent Zero. Fixed user-global clients have Home Manager modules under `homeManagerModules`; Agent Zero uses `lib.mkAgentZeroHomeManagerModule` because its `usr/skills` path is relative to the installation root.

```sh
nix flake metadata
nix eval --json .#lib.skillNames
nix eval --json .#lib.targets
nix eval --json .#lib.adapters
```

New skills must be added to the canonical catalog in `flake.nix` and to CI validation in `.github/workflows/nix.yml`.
