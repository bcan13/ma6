"""Batch methodology audit using the Claude Agent SDK.

    python agent/audit.py . --out reports/audit.jsonl
    python agent/audit.py . --backend claude --timeout 1800 --out reports/audit.jsonl

The SDK supplies its Claude Code executable. The project settings configure
its model endpoint; a separate global CLI installation is not required.
Exact target identities are checked deterministically on CSV or Parquet.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from jsonschema import ValidationError, validate
from claude_agent_sdk import (
    ClaudeAgentOptions,
    ResultMessage,
    create_sdk_mcp_server,
    query,
    tool,
)

# --------------------------------------------------------------------------
# A custom tool. The model is bad at deciding whether three float columns
# sum to a fourth; numpy is perfect at it. Give the deterministic part to
# code and leave the judgement to the model.
# --------------------------------------------------------------------------


@tool(
    "check_identity",
    "Test whether any subset of candidate columns is an exact linear "
    "restatement of the target column. Returns the offending subsets.",
    {"csv_path": str, "target": str, "candidates": list},
)
async def check_identity(args: dict[str, Any]) -> dict[str, Any]:
    table = Path(args["csv_path"])
    if not table.is_absolute():
        raise ValueError("csv_path must be absolute to identify the audited repository")
    df = pd.read_parquet(table) if table.suffix == ".parquet" else pd.read_csv(table)
    if args["target"] not in df.columns:
        raise ValueError(f"unknown target column: {args['target']}")
    unknown = set(args["candidates"]) - set(df.columns)
    if unknown:
        raise ValueError(f"unknown candidate columns: {sorted(unknown)}")
    cols = [c for c in dict.fromkeys(args["candidates"]) if c != args["target"]]
    if not cols:
        raise ValueError("provide at least one non-target candidate column")

    # Least squares with an intercept column, so `cnt = a*x + b` is caught
    # as well as `cnt = casual + registered`. Rows with any NaN are dropped
    # first; lstsq on NaN returns garbage rather than raising.
    hits = []
    for r in (1, 2, 3):
        for subset in _combinations(cols, r):
            block = df[list(subset) + [args["target"]]].dropna()
            if len(block) < r + 2:
                continue
            X = np.column_stack([block[list(subset)].to_numpy(dtype=float),
                                 np.ones(len(block))])
            y = block[args["target"]].to_numpy(dtype=float)
            coef, *_ = np.linalg.lstsq(X, y, rcond=None)
            resid = float(np.abs(X @ coef - y).max())
            if resid < 1e-6:
                hits.append({"columns": list(subset), "max_residual": resid})
    verdict = "LEAKAGE" if hits else "clean"
    return {
        "content": [
            {"type": "text", "text": json.dumps({"verdict": verdict, "identities": hits})}
        ]
    }


def _combinations(items, r):
    from itertools import combinations

    return combinations(items, r)


auditor_tools = create_sdk_mcp_server(
    name="audit", version="1.0.0", tools=[check_identity]
)

SYSTEM = """\
You review student data-science repos for methodology errors. You did not
write this code and you have no stake in it passing.

Check exactly four things:
  1. Target leakage: any model input that contains or restates its own
     day's target. Strictly historical demand features are allowed.
     Use check_identity on the processed table with only the columns
     returned by feature_columns as candidates and an absolute table
     path. Raw columns excluded
     from the model do not constitute model leakage.
  2. Temporal validity: splits by date not at random; every rolling or
     lag feature shifts before it aggregates; no transformer is fit on
     validation or test rows.
  3. Baselines: both the mean and naive-persistence baselines reported
     next to every model score.
  4. Reproducibility: the pipeline runs from a documented command and
     random seeds are fixed.

Verify by reading files and running code. Do not accept a docstring or a
README claim as evidence.

Your final answer is a single JSON object matching the schema you were
given. No prose around it.
"""

# Enforced by the SDK: the final turn must validate against this schema and
# arrives parsed in ResultMessage.structured_output. Asking nicely in the
# prompt is not a contract; a schema is.
REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "repo": {"type": "string"},
        "leakage": {"type": "string", "enum": ["none", "suspected", "confirmed"]},
        "temporal_ok": {"type": "boolean"},
        "baseline_reported": {"type": "boolean"},
        "reproducible": {"type": "boolean"},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "line": {"type": "integer"},
                    "issue": {"type": "string"},
                    "why_it_matters": {"type": "string"},
                },
                "required": ["file", "line", "issue", "why_it_matters"],
            },
        },
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["repo", "leakage", "temporal_ok", "baseline_reported",
                 "reproducible", "findings", "confidence"],
}


async def audit_repo_claude(repo: Path) -> dict[str, Any]:
    repo = repo.resolve()
    options = ClaudeAgentOptions(
        system_prompt=SYSTEM,
        cwd=str(repo),
        mcp_servers={"audit": create_sdk_mcp_server(
            name="audit", version="1.0.0", tools=[check_identity]
        )},
        allowed_tools=[
            "Read",
            "Grep",
            "Glob",
            "Bash",
            "mcp__audit__check_identity",
        ],
        tools=["Read", "Grep", "Glob", "Bash"],
        disallowed_tools=["Edit", "Write", "NotebookEdit"],
        setting_sources=["project", "local"],
        # Expose reading and execution tools; explicitly disable editing.
        permission_mode="default",
        max_turns=40,
        # An explicit override wins; otherwise let project/local settings
        # select the model, including any hosted-model configuration.
        model=os.environ.get("AUDIT_MODEL"),
        output_format={"type": "json_schema", "schema": REPORT_SCHEMA},
    )

    # Only the ResultMessage carries the final answer. Concatenating every
    # intermediate TextBlock ("Let me look at config.py first...") and
    # json.loads-ing the lot fails on the first repo that thinks out loud.
    final: ResultMessage | None = None
    prompt = (
        f"Audit the repo at {repo}. Read CLAUDE.md and "
        ".claude/agents/leakage-auditor.md if present. Do not edit tracked files. "
        "Use a temporary copy if regenerating artifacts. Check actual model "
        "inputs, and do not claim exact reproduction with different dependencies."
    )
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            final = message

    if final is None or final.is_error:
        return {"repo": repo.name, "error": "run_failed",
                "raw": (final.result or "")[:500] if final else ""}
    try:
        # Validate both SDK-structured output and the text fallback. A parsed
        # JSON value can still be missing fields or have the wrong types.
        report = final.structured_output
        if report is None:
            report = json.loads((final.result or "").strip())
        validate(report, REPORT_SCHEMA)
    except (ValueError, ValidationError) as error:
        return {"repo": repo.name, "error": "unparseable",
                "reason": type(error).__name__}
    return {**report, "repo": repo.name, "auditor": "Claude Agent SDK",
            "execution": "agent/audit.py --backend claude"}


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repos", nargs="*", type=Path)
    ap.add_argument("--out", type=Path, default=Path("audit.jsonl"))
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--backend", choices=["claude"], default="claude")
    ap.add_argument("--timeout", type=float, default=1800)
    ap.add_argument("--identity-table", type=Path)
    ap.add_argument("--target", default="cnt")
    ap.add_argument("--candidates", nargs="+", default=[])
    ns = ap.parse_args()
    if ns.identity_table is not None:
        if not ns.candidates:
            ap.error("--identity-table requires --candidates")
        reply = await check_identity.handler({
            "csv_path": str(ns.identity_table.resolve()), "target": ns.target,
            "candidates": ns.candidates,
        })
        print(reply["content"][0]["text"])
        return
    if not ns.repos:
        ap.error("provide at least one repository")
    if ns.concurrency < 1 or ns.timeout <= 0:
        ap.error("concurrency and timeout must be positive")
    ns.repos = [repo.resolve() for repo in ns.repos]

    sem = asyncio.Semaphore(ns.concurrency)

    async def bounded(repo: Path) -> dict[str, Any]:
        async with sem:
            try:
                if not repo.is_dir():
                    return {"repo": repo.name, "error": "repo_not_found"}
                print(f"Auditing {repo.name} with {ns.backend}...", file=sys.stderr, flush=True)
                return await asyncio.wait_for(audit_repo_claude(repo), timeout=ns.timeout)
            except asyncio.TimeoutError:
                return {"repo": repo.name, "error": "timeout"}
            except Exception as error:
                # A failed CLI or SDK connection must not lose the batch.
                return {"repo": repo.name, "error": "run_failed",
                        "reason": type(error).__name__}

    results = await asyncio.gather(*(bounded(r) for r in ns.repos))
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    with ns.out.open("w") as fh:
        for row in results:
            fh.write(json.dumps(row) + "\n")

    flagged = sum(r.get("leakage") in {"suspected", "confirmed"} for r in results)
    failed = sum("error" in r for r in results)
    print(f"audited {len(results)} repos; {flagged} flagged; {failed} failed -> {ns.out}", file=sys.stderr)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
