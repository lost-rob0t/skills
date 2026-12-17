---
name: zara-deploy
description: zara, deploy, home-manager, flake-pin, restart, revert
compatibility: Nix with flakes, Home Manager, systemd user units, git
---

# Zara Deploy

## Goal

Move the local Zara assistant stack (server, pair, desktop, wake) onto a
chosen revision of the Zara repository through the declarative Home Manager
path, with a recorded revert point, and leave every unit verified active.

## Input

Environment (all optional; shown defaults are the author's fast path):

- `ZARA_REPO` Zara git checkout (`~/Documents/Projects/Zarathushtra`)
- `DOTFILES` flake owning the `zara` input and unit definitions (`~/.dotfiles`)
- `HM_TARGET` `homeConfigurations` attribute (`unseen@flake`)
- `STATE_DIR` revert-point directory (`~/.local/state/zara-deploy`)
- `ZARA_PORT` server listener to verify (6060)

Requires: `git`, `python3`, `nix`, `home-manager`, `systemctl`, `ss`.

## Output

- `status` prints checkout HEAD, flake pin, lock rev, running server store
  path, unit states, and the recorded last-good point.
- `deploy [rev]` records the revert point, fast-forwards the checkout,
  rewrites the `rev=` pin inside the flake's `zara` input URL, refreshes the
  lock, runs `home-manager switch`, restarts the stack, and verifies.
- `revert` restores the recorded `flake.lock` copy and pin, switches again,
  and verifies. The state before a revert is kept in `pre-revert.flake.lock`.
- `record` only records a new revert point.

## Workflow

```sh
scripts/zara-deploy status
scripts/zara-deploy deploy            # latest origin/master
scripts/zara-deploy deploy <rev>      # exact revision
scripts/zara-deploy revert
```

The restart sequence encodes known failure modes:

- stop stale manually launched `zara.server` / `zara.desktop.app` processes
  before the units restart, or they keep the runtime lock / control socket
  and crash the new instances;
- wait for the server control socket before restarting the pair client
  (startup race);
- explicitly start desktop if a no-delta switch left it stopped;
- restart wake last, after the daemon is ready;
- refuse to deploy while a systemd drop-in override dir pins a stale binary.

## Rules

- Never deploy without first recording the revert point.
- Never edit the generated lock entry by hand other than through the input
  URL pin plus `nix flake update <input>`; verify the lock rev equals the
  checkout rev before switching.
- Only zara-related lock nodes may change; protect unrelated dirty work in
  both repositories.
- Treat a flaky or timed-out git fetch as recoverable only when local refs
  already satisfy the target revision.
- Verify every unit is active and the server port is listening before
  reporting success; on failure surface unit journal tails, not guesses.
