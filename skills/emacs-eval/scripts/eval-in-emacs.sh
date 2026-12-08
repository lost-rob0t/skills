#!/usr/bin/env bash
# eval-in-emacs --- evaluate Elisp in the user's running Emacs, with batch fallback.
#
# Usage: eval-in-emacs [--socket NAME] [--batch] FORM
#   --socket NAME   talk to the named emacs server instead of the default
#   --batch         skip the live server and use `emacs -Q --batch` directly
#
# Exit codes: 0 the form evaluated; 1 live-server probe failed and batch
# fallback was disabled; 124 the daemon is wedged (probe timed out).

set -u

SOCKET=""
BATCH=0
FORM=""

while [ $# -gt 0 ]; do
    case $1 in
        --socket)
            [ $# -ge 2 ] || { echo "eval-in-emacs: --socket needs a value" >&2; exit 2; }
            SOCKET=$2; shift 2 ;;
        --batch)
            BATCH=1; shift ;;
        *)
            [ -z "$FORM" ] || { echo "eval-in-emacs: pass exactly one FORM" >&2; exit 2; }
            FORM=$1; shift ;;
    esac
done

[ -n "$FORM" ] || { echo "eval-in-emacs: no FORM given" >&2; exit 2; }

EC=${EMACSCLIENT:-emacsclient}
[ -n "$SOCKET" ] && EC="$EC --socket $SOCKET"

if [ "$BATCH" -eq 0 ]; then
    if timeout 10 $EC -a false --eval "$FORM"; then
        exit 0
    fi
    rc=$?
    if [ "$rc" -eq 124 ]; then
        echo "eval-in-emacs: emacs server socket is wedged (probe timed out)" >&2
        exit 124
    fi
    echo "eval-in-emacs: no live emacs server; falling back to batch" >&2
fi

exec ${EMACS:-emacs} -Q --batch --eval "$FORM"
