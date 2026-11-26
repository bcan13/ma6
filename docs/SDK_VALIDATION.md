# Claude Agent SDK validation

The batch auditor uses Claude Agent SDK exclusively. The pinned SDK version
0.2.172 is installed in the validation environment and includes a Claude Code
executable. A separate global CLI installation is not needed for this runner.
Project/local settings select the endpoint and model; AUDIT_MODEL can override
the model without editing shared settings.

## Local checks

- `python -m pytest tests/ -q`: 30 passed. The original 17 methodology tests
  still pass. The 13 added cases use simulated SDK responses to verify
  structured output, JSON-text fallback, schema rejection, missing or malformed
  results, actual repository naming, timeout reporting, failure isolation,
  nonzero failure exit status, and bounded concurrency.
- `python agent/audit.py --help`: succeeds and lists Claude as the only backend.
- The identity check below runs without a model and returns LEAKAGE for
  casual + registered, with maximum residual 5.4569682106375694e-12:

```sh
python agent/audit.py --identity-table data/raw/bike_daily.csv --target cnt --candidates casual registered
```

The response tests do not establish that a model-backed audit completed.

## Live SDK attempt

The live attempt used the real installed SDK and its executable:

```sh
CLAUDE_CONFIG_DIR=/private/tmp/ma6-claude-sdk-validation python agent/audit.py . --timeout 45 --out /private/tmp/ma6-claude-sdk-validation.jsonl
```

It started the Claude process and reported one failed repository after the
45-second limit. The command exited 1, and its output file contains:

```json
{"repo": "bikeshare-open", "error": "timeout"}
```

A direct request to `http://localhost:11434/api/tags` also failed to connect
(curl exit 7, HTTP 000). The Claude process noted that this fresh validation
configuration had not accepted workspace trust. A successful live audit is
therefore still unverified. The historical findings in reports/audit.jsonl remain separate from this
unsuccessful SDK attempt.

## Run with the local model available

From an activated virtual environment in the project directory, start Ollama
in another terminal, then run:

```sh
make model
make check-model
python agent/audit.py . --out reports/audit.jsonl
```

The standard per-repository timeout is 1,800 seconds for a slow local model.
For interactive Claude Code use, accept its workspace trust prompt yourself
when it appears. A hosted endpoint can instead be configured in the ignored
.claude/settings.local.json, as described in README.md. The auditor does not
supply credentials or create a hosted account.
