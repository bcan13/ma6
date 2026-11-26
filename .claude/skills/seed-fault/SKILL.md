---
name: seed-fault
description: Exercise one methodology guard by temporarily breaking source code, capturing pytest and hook output, and restoring it. Use for this repository's seeded fault exercise.
allowed-tools: Read, Edit, Write, Bash
---

# Seed a fault: $ARGUMENTS

1. Read CLAUDE.md and inspect the requested fault. Save the original source before changing it. Work on one fault at a time and preserve existing changes.
2. Introduce the smallest source change with the available editing tool. In Claude Code, use Edit or Write so PostToolUse fires. For weather validation, replace the unknown-label raise with pass.
3. Capture the hook failure before repairing the fault. In Claude Code, use its automatic tool response. For a direct script check, invoke `.claude/hooks/check_leakage.sh` with stdin JSON containing `tool_name: Edit` and `tool_input.file_path`, and set CLAUDE_PROJECT_DIR to the repo root. Label that as a direct script check. Run `python -m pytest tests/test_leakage.py -q --tb=short` and capture its output and exit status. An import or collection failure does not demonstrate a methodology guard.
4. Restore the original source with the available editing tool, then run `make test`. Count the actual repair turns, including unsuccessful attempts. If automatic hook delivery was expected but did not occur, record that and investigate; a manual invocation is a separate script check.
5. Record the exact change, failing test output, hook stderr, passing result, and repair-turn count in docs/SEEDED_FAULTS.md. Name the actual harness and distinguish direct checks from automatic hook delivery. Record only output that appeared in the run.

Leave the starter CSV unchanged. A Bash-copy probe may create a temporary extra file under data/raw; remove only that probe afterwards. PostToolUse's Edit|Write matcher cannot dispatch for Bash. Use `make data` to exercise the raw-file/hash guard.
