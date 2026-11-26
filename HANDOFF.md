# Teammate handoff

This is a snapshot of the shared bikeshare project, including its current source,
tests, reports, and workflow configuration. Start with this file, then README.md
for model setup and CLAUDE.md for the project rules. The saved report and scores
reflect the runs described in this snapshot.

## Run the project

Use Python 3.12 (the recorded environment used 3.12.1). From this directory:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make all
make test
```

The raw CSV is included. The data pipeline runs without Ollama; the agent
workflows need Ollama and Claude Code as described in README.md. A new dependency
installation has not been verified on the recipient's machine. The optional
experiment can be reproduced after `make all` with:

```sh
python -m src.train --target-change
```

## Continue the assignment

- Compare the assignment rubric with REPORT.md and the supporting documents.
- Run the pipeline and tests locally and record your own observed results.
- The teammate audit and successful Agent SDK batch run are still incomplete;
  docs/AUDIT.md describes the attempted run and the separate self-review.
- To audit another repository after configuring the local model, use absolute
  paths: `python agent/audit.py /absolute/path/to/other-repo --out /absolute/path/to/audit.jsonl`.
- Keep AI-use disclosures accurate in REPORT.md and preserve the evidence in
  docs/SEEDED_FAULTS.md and docs/AUDIT.md when recording additional runs.

## Start your own Git history

The archive contains project files without the original Git history, virtual
environment, model downloads, or local caches. Historical commit references in
the existing report refer to the source project's history. To create your own
repository after extracting this archive:

```sh
git init
git add .
git commit -m "Initialize shared bikeshare project"
```

Create an empty repository on your chosen hosting service, then follow that
service's instructions to add its remote and push. No hosting account or remote
repository has been created by this handoff.

## Packaging verification

`make all test` passed on this copy using the source project's existing Python
environment: 17 tests passed, and reports/metrics.json matched the source file
exactly. A fresh installation on another machine remains to be checked.
