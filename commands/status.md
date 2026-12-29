---
description: Show which RuleBolt rules are active and what they stopped
---

Run this command and show its output as it is. Do not change any rule yourself.

```bash
CLAUDE_PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT}" RULEBOLT_DATA="${CLAUDE_PLUGIN_DATA}" sh "${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" status
```
