# Project File Management Review

## Current Assessment

The private project has grown from a small trading behavior module into a full assistant workspace. It now contains strategy rules, context management, daily archives, dashboards, reports, handoffs, OpenCode integration, generated courses, logs, and personal trading memory.

That is useful operationally, but the structure is now mixed. Private memory, generated artifacts, dashboard assets, code, and publishable strategy documents live side by side.

## Main Issues

- Private and public content are not clearly separated.
- Generated reports and source code share the same top-level module.
- Daily archives and memory events are operational data, not source code.
- Handoff and queue files are useful for agents but noisy for GitHub.
- The root README still describes the earlier behavior-analysis module, not the current strategy/context system.

## Recommended Target Structure

```text
trading_behavior_module/
  app/ or src/
  scripts/
  context/
    active_protocols.json
    current_state.json
    schemas/
    private/
  data/
    templates/
    samples/
    private/
  docs/
    strategy/
    operations/
    context-management/
  memory/
    daily/
  reports/
    dashboards/
    generated/
    private/
  automation/
    coder_queue/
    handoffs/
  tests/
```

## Practical Next Step

Do not reorganize everything during trading hours. First maintain a clean public export directory. Later, migrate private files gradually into `private/` or `generated/` folders and update `.gitignore`.

