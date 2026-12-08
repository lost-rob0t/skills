# gptel todo tool inventory

Some Emacs configurations expose an AI todo stack as gptel tools — model
callable functions inside Emacs chats and `gptel-request` calls. When that
stack is present, agents operating INSIDE an Emacs chat should call the
tools instead of raw Elisp; agents operating OUTSIDE Emacs keep using this
skill with `emacs-eval`.

## Detection

From Elisp, detect the stack with `(featurep 'ai-todo)` or
`(fboundp 'ai/todo-quick-add)`. The tools register under these names.

## Tool inventory

Productivity (registered with `:include t`):

- `write_todo` — create a todo with tags, priority, scheduled, deadline.
  Titles stay free of temporal words; scheduling data goes in the
  `scheduled`/`deadline` arguments as `YYYY-MM-DD[ HH:MM]`.
- `list_todos` — list with an optional org-ql query string.
- `todo_query` — run one org-ql sexp string, e.g.
  `(and (todo) (tags "work"))`. Returns `ERROR: ...` text on bad input so
  the caller can retry.
- `todo_today` — active todos timestamped today.
- `clock_in_todo` / `clock_out_todo` — time tracking by exact title.
- `update_todo_state` — change the TODO keyword by exact title; ambiguous
  titles return an error instead of guessing.
- `get_todo_context` — current date/time, todo file, and clock status.

Subtree editing (confirm-gated, diff-based):

- `todo_read` — exact heading subtree, optional absolute line numbers.
- `todo_edit` — exact-match replace inside one subtree with preview flag.
- `todo_multi_edit` — ordered exact edits in one transaction.
- `todo_replace_subtree` — rewrite a whole subtree.
- `todo_search_replace` — replace every exact occurrence in one subtree.
- `apply_todo_patch` — unified patch applied to an isolated copy, then
  swapped in atomically.

## Composition

- Inside an Emacs gptel chat: call the tools; use this skill only for
  semantics (ISO dates, no temporal tags, verification queries).
- Outside Emacs: drive the same operations through `emacs-eval` using the
  `ai/todo-*` interactive commands (`ai/todo-quick-add`, `ai/todo-show-file`,
  `ai/todo-show-agenda`) when they exist, else plain Org operations.
- The canonical query/format core is `ai/todo-list-todos-string` with
  org-ql sexps; any custom integration should build on it instead of
  re-parsing org files.
