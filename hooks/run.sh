#!/bin/sh
# Starts RuleBolt with the first Python 3.9 or newer it finds.
# Without Python nothing can be checked. The session goes on, and every call says so.
[ $# -eq 0 ] && set -- hook
for python in python3 python py; do
  if command -v "$python" >/dev/null 2>&1 &&
    "$python" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    PYTHONPATH="$CLAUDE_PLUGIN_ROOT" PYTHONDONTWRITEBYTECODE=1 PYTHONSAFEPATH=1 exec "$python" -m rulebolt "$@"
  fi
done
printf '%s' '{"systemMessage":"RuleBolt is not protecting this session: it needs Python 3.9 or newer on the PATH."}'
