---
name: emacs-eval
description: emacs, emacsclient, elisp, daemon, evaluation, batch
compatibility: Requires Emacs with emacsclient; a running daemon is optional
---

# Evaluate Elisp in the user's Emacs

## Goal

Evaluate Emacs Lisp forms in the user's live Emacs session, so effects and
results land in real buffers, windows, and configuration, with a clean batch
fallback when no daemon is reachable.

## Input

- one or more Elisp forms;
- optional server socket name (default: the default server socket);
- whether the form mutates user state.

## Output

The printed result of the form, or an explicit failure report naming the
stage that failed (no running server, wedged daemon, or batch failure).

## Workflow

1. Probe the running server without starting one:

   ```sh
   timeout 10 emacsclient -a false --eval '(princ "alive")'
   ```

   Exit 0 means a server answered; exit 124 means the socket exists but the
   daemon is wedged; any other failure means no server.
2. Send the form to the live server:

   ```sh
   emacsclient -a false --eval '(with-current-buffer "*scratch*" (princ (buffer-size)))'
   ```

   Add `-s SOCKET` when the user runs a named server.
3. On exit 124 the daemon is wedged: report it, and only with explicit
   consent kill the daemon and restart it through the user's init entry
   point. Do not auto-kill.
4. When the form needs no user configuration (pure Elisp, Org parsing of a
   file, batch checks), use the fallback:

   ```sh
   emacs -Q --batch --eval '(prin1 (length (split-string "a b c")))'
   ```

5. For forms that need the user's full configuration (capture templates,
   todo files, personas), require the live server; never guess init
   directories in batch mode.

## Rules

- Pass each form as a single shell argument; embed dynamic values with
  `prin1-to-string` instead of string concatenation so quotes survive.
- Return parseable output: end forms in `(princ ...)` or `(prin1 ...)`.
- Ask consent before forms that kill buffers, save or modify files, run
  `shell-command`, or delete processes.
- When the live Emacs owns a file's buffers, route writes through it; never
  race a live buffer with direct file edits.
- Prefer an obvious dedicated command over raw Elisp (Org capture, agenda,
  `describe-*`), and prefer `with-current-buffer` over switching windows.
- `emacs -Q --batch` loads no user configuration: never assert facts about
  the user's setup from batch output.
- Author fast path (compatibility only, not the default): one daemon on the
  default server socket started by `~/.local/bin/emacs --daemon`; a wedged
  socket is killed and restarted through that same entry point.
