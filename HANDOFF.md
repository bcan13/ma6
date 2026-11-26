# Project handoff

This is the current bikeshare project snapshot. README.md explains setup;
CLAUDE.md contains the methodology rules. Reports and recorded findings are
included so they can be compared with a local run.

## Run the pipeline

Use Python 3.12 (the recorded environment used 3.12.1):

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make all
make test
```

The raw CSV is included, and the data pipeline does not require a model server.
A fresh dependency installation on the recipient's machine remains unverified.
The optional transformation runs with `python -m src.train --target-change`
after `make all`.

## Run the Claude SDK auditor

The pinned Python SDK includes its Claude Code executable. The batch runner
needs a working model endpoint, but no separate global Claude Code install.
For the configured local model, start Ollama, run `make model` and
`make check-model`, then:

```sh
python agent/audit.py . --out reports/audit.jsonl
```

The runner uses Claude SDK exclusively. All 30 local tests passed, including
13 simulated SDK-response and batch-contract cases. The live SDK attempt
timed out, and localhost:11434 was unreachable from the validation environment.
See docs/SDK_VALIDATION.md. The saved historical audit findings are not a new
successful SDK result. docs/AUDIT.md records the teammate review and resolution
of the historical baseline finding.

## Continue the work

Compare the current files with the assignment rubric, reproduce the results
locally, and record additional runs and decisions. REPORT.md contains the
required task-level attribution. Historical source commit references in the
report refer to the source project's history; ZIP downloads do not contain
that Git history. The original project data must remain unchanged.
