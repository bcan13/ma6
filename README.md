# Bikeshare demand capstone

Reference repository for the DSC 180A methodology lesson on agentic
programming. Forecasts daily Capital Bikeshare ridership (`cnt`) for
Washington, DC, 2011-2012, with a leakage trap in the data.

The project includes Claude Code workflows and a Python batch auditor.
The starter's local Claude Code/Ollama setup does not require an Anthropic
account or API key. Model details and task-level attribution are in REPORT.md.

## Setup

    # 1. Ollama (the local model server)   https://ollama.com/download
    OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve   # leave running in its own terminal

    # 2. Claude Code (the agent harness; free to install, no login needed here)
    curl -fsSL https://claude.ai/install.sh | bash

    # 3. This repo
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    make model          # pulls the base model, builds `bikeshare-coder` with a 96k context
    make check-model    # confirms Claude Code can reach it and that tool calls work
    make all            # data -> features -> train, writes reports/metrics.json
    make test           # 30 methodology and SDK-runner tests

    # 4. Start the agent, from the repo root
    claude

`.claude/settings.json` points Claude Code at `http://localhost:11434` and
names the model. Both request and first-byte timeouts are set to 30 minutes,
following the TA's local setup guidance. Run
`/status` inside Claude Code to confirm it says `bikeshare-coder`.

### Which base model

`make model` builds from `qwen3.5:9b` by default. Pick by memory:

| Your machine | Base model | `make model` command |
|---|---|---|
| 16 GB RAM (any laptop) | `qwen3.5:9b` (~7 GB) | `make model` |
| 32 GB RAM, or 24 GB+ Apple Silicon | `qwen3.5:27b` (~18 GB) | `make model BASE=qwen3.5:27b` |
| 48 GB+ | `qwen3.5:35b` (~22 GB) | `make model BASE=qwen3.5:35b` |
| Under 16 GB, or no patience | a hosted model, below | — |

The 96k context window adds several GB on top of the download size at run
time. If the model runs but is painfully slow, drop a size, not the context.
Any tool-capable model from the Ollama library works; the lesson does not
depend on this one. Record which model you used in `REPORT.md`.

### If your laptop cannot run a model

Ollama can serve the same models from its cloud, and Claude Code can point at
any endpoint that speaks the Anthropic Messages API. Override the repo
settings in `.claude/settings.local.json` (git-ignored) rather than editing
`settings.json`:

    {
      "model": "qwen3.5:27b-cloud",
      "env": {
        "ANTHROPIC_BASE_URL": "https://ollama.com",
        "ANTHROPIC_AUTH_TOKEN": "<your Ollama API key>",
        "ANTHROPIC_API_KEY": ""
      }
    }

Model names and free-tier limits for hosted models change; check
`ollama.com/search?c=cloud` for what is current. A paid Anthropic plan also
works, with `"env": {}` to clear the override, and is the only setup in
which `model: opus` or `sonnet` names mean anything.

## Data

Daily aggregation of the UCI Bike Sharing Dataset (Fanaee-T and Gama, 2013),
via the processed mirror used in Molnar's *Interpretable Machine Learning*:

    https://raw.githubusercontent.com/christophM/interpretable-ml-book/master/data/bike.csv

The mirror differs from the UCI file. See `src/config.py` for the list.
`data/raw/bike_daily.csv` is a checked-in copy so the pipeline runs offline;
it is immutable (writes are denied in `.claude/settings.json`).

`python -m src.leakage_demo` reproduces the R^2 = 1.000 result from the lesson.

## Layout

See `CLAUDE.md` for the standing rules and `src/config.py` for every constant.
`.claude/` holds the hook, permissions, reviewer subagent and `new-feature`
skill the lesson builds in Steps 7-8. `model/` holds the Modelfile and the
readiness check. `agent/audit.py` is the Claude Agent SDK batch auditor from Part 4;
it uses the audited repo's endpoint settings (`AUDIT_MODEL` overrides the model). Record
methodological decisions in `docs/DECISIONS.md`.

## Claude Agent SDK batch audit

Install the pinned Python dependencies first. The SDK includes a bundled Claude
Code executable, so the batch runner does not require a separate global Claude
Code installation. It still needs a working model endpoint. This repo configures
Ollama at `http://localhost:11434` with the `bikeshare-coder` model.

After starting Ollama, run `make model` and `make check-model`, then:

    python agent/audit.py . --out reports/audit.jsonl

`--backend claude` is optional because Claude is the only backend. The runner
validates both structured SDK responses and the JSON-text fallback, limits
concurrency (default 4), and enforces a per-repository timeout (default 1,800
seconds). Failed repositories produce error rows and a nonzero exit status;
other repositories still receive their own result. Run from the activated
virtual environment so the reviewer can run the pinned project dependencies.

The migration passed the local contract tests; a successful model-backed SDK
audit has not yet been verified. See `docs/SDK_VALIDATION.md` for the actual
checks and the local endpoint failure. The saved audit findings predate this
migration and must not be presented as a successful SDK rerun.

The deterministic identity checker runs without a model server:

    python agent/audit.py --identity-table data/raw/bike_daily.csv --target cnt --candidates casual registered
