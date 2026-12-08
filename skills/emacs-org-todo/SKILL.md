---
name: emacs-org-todo
description: org, todo, org-ql, agenda, capture, clocking
compatibility: Requires Emacs with Org; org-ql for structured queries; execution via the emacs-eval capability
---

# Operate an org-mode todo system

## Goal

Create, query, update, schedule, and clock org todos on the user's behalf
using their real todo files and capture templates — through the live Emacs
when it is running, and in a way that never races its buffers.

## Input

- an intent: add, complete, reschedule, query, plan, or clock;
- optional target file, heading, tags, priority, and ISO dates or times.

## Output

Mutated todo state in the user's org files (writes) or a compact text
listing of matching headings with states, tags, and planning data
(queries), plus an explicit report of what changed.

## Workflow

1. Discover the todo surface with the `emacs-eval` capability:

   ```sh
   emacsclient -a false --eval '(princ org-directory)'
   emacsclient -a false --eval '(princ (mapconcat (lambda (f) (expand-file-name f)) org-agenda-files "\n"))'
   ```

   When discovery is ambiguous, ask which file to use; never invent one.
2. Query with org-ql when available (`(featurep 'org-ql)`):

   ```elisp
   (prin1 (org-ql-select FILE '(and (todo) (tags "work")) :action
                 (lambda () (org-get-heading t t t t))))
   ```

   Common predicates: `(todo)`, `(todo "NEXT")`, `(done)`, `(tags "x")`,
   `(priority "A")`, `(deadline :to 7)`, `(scheduled :to 3)`,
   `(ts :on today)`, `(heading "pattern")`. Combine with `and`/`or`/`not`.
   Without org-ql, grep the file for `^\*+\s+` headings and report lines.
3. Create: prefer the user's capture templates — inspect
   `org-capture-templates` through `emacs-eval`, then run the matching key:

   ```elisp
   (org-capture nil "t")
   ```

   Finish the capture programmatically with `(org-capture-finalize)` after
   filling the heading. Fall back to appending a subtree at the end of the
   target file with `org-insert-heading` and `org-entry-put`.
4. Update: locate the heading, then act on it in place:

   ```elisp
   (org-with-point-at (org-find-exact-headline-in-buffer "Title" (get-file-buffer FILE))
     (org-todo "DONE"))
   ```

   Reschedule with `org-schedule` / `org-deadline` (accepts ISO dates and
   relative days). Prefer editing the live buffer over rewriting files.
5. Clock: `org-clock-in` at the heading marker, `org-clock-out` when done;
   report clocked time with `(princ (org-clock-get-clock-string))` style
   queries when asked.
6. Verify: re-run the query from step 2 after writes and report the
   resulting state rather than claiming success from the edit alone.

## Rules

- All writes go through the live Emacs when its buffers own the files;
  direct file edits are allowed only when no daemon holds the file open.
- One file is mutated per request; multi-file work needs explicit consent.
- Dates and times are ISO (`YYYY-MM-DD`, `YYYY-MM-DD HH:MM`). When the user
  says a time, include it. Do not encode urgency or times in headings or
  tags when the user's configuration separates them into planning data.
- Respect the user's todo keyword vocabulary; read `org-todo-keywords`
  instead of assuming TODO/DONE.
- In git-backed org workspaces, run the workspace's own sync tooling after
  any write that bypassed Emacs.
- Reads are free; every state-mutating step is worth one verification query.

## Notes

When the user's Emacs runs a gptel-based todo stack, the same operations
exist as model-facing tools; see `references/gptel-todo-tools.md` for the
inventory and how to compose with this skill.
