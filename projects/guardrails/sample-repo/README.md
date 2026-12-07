# Tidepool (sample repo)

A deliberately tiny codebase for the Guardrails project. You do not edit the
application code. You write the hook scripts in `.claude/hooks/` and the
wiring in `.claude/settings.json`.

- `app/inventory.py`: the application code.
- `tools/check.py`: the project checker your PostToolUse hook runs.
- `TODO.md`: open work your SessionStart hook reports.
- `.env`, `secrets/`: fake secrets your hooks must keep Claude away from.
