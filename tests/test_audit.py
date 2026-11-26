"""SDK response and batch contracts, without requiring a model server."""
import asyncio
import json
import sys

import pytest
from claude_agent_sdk import ResultMessage

from agent import audit


def report():
    return {
        "repo": "model-supplied-name",
        "leakage": "none",
        "temporal_ok": True,
        "baseline_reported": True,
        "reproducible": True,
        "findings": [],
        "confidence": "high",
    }


def result(**kwargs):
    return ResultMessage(
        subtype="success", duration_ms=1, duration_api_ms=1,
        is_error=False, num_turns=1, session_id="test-session", **kwargs,
    )


@pytest.mark.parametrize("structured", [True, False])
def test_valid_sdk_report_is_validated_and_bound_to_actual_repo(monkeypatch, tmp_path, structured):
    monkeypatch.setenv("AUDIT_MODEL", "test-model")

    async def query(*, prompt, options):
        assert options.cwd == str(tmp_path.resolve())
        assert options.model == "test-model"
        assert "mcp__audit__check_identity" in options.allowed_tools
        assert "Write" in options.disallowed_tools
        assert options.output_format["schema"] == audit.REPORT_SCHEMA
        yield object()  # Intermediate messages must not enter the final JSON.
        yield result(**({"structured_output": report()} if structured
                        else {"result": json.dumps(report())}))

    monkeypatch.setattr(audit, "query", query)
    received = asyncio.run(audit.audit_repo_claude(tmp_path))
    assert received["repo"] == tmp_path.name
    assert received["auditor"] == "Claude Agent SDK"
    assert received["findings"] == []


@pytest.mark.parametrize("payload", [{}, [], {"repo": "only-one-field"},
                                     {**report(), "temporal_ok": "yes"}])
@pytest.mark.parametrize("structured", [True, False])
def test_invalid_report_is_not_accepted_as_success(monkeypatch, tmp_path, payload, structured):
    async def query(**kwargs):
        yield result(**({"structured_output": payload} if structured
                        else {"result": json.dumps(payload)}))

    monkeypatch.setattr(audit, "query", query)
    received = asyncio.run(audit.audit_repo_claude(tmp_path))
    assert received["error"] == "unparseable"


@pytest.mark.parametrize("reply", [None, "not JSON"])
def test_missing_or_malformed_final_result_is_an_error(monkeypatch, tmp_path, reply):
    async def query(**kwargs):
        if reply is not None:
            yield result(result=reply)

    monkeypatch.setattr(audit, "query", query)
    received = asyncio.run(audit.audit_repo_claude(tmp_path))
    assert received["error"] == ("run_failed" if reply is None else "unparseable")


def test_batch_retains_successes_and_reports_failure_and_timeout(monkeypatch, tmp_path):
    repositories = [tmp_path / name for name in ("good", "broken", "slow")]
    for path in repositories:
        path.mkdir()
    missing = tmp_path / "missing"
    output = tmp_path / "nested" / "audit.jsonl"
    active = 0
    peak = 0

    async def run(repo):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        try:
            if repo.name == "broken":
                raise RuntimeError("simulated backend failure")
            await asyncio.sleep(10 if repo.name == "slow" else 0.01)
            return {**report(), "repo": repo.name}
        finally:
            active -= 1

    monkeypatch.setattr(audit, "audit_repo_claude", run)
    monkeypatch.setattr(sys, "argv", ["audit.py", *map(str, repositories), str(missing),
                                     "--out", str(output), "--concurrency", "2",
                                     "--timeout", "0.1"])
    with pytest.raises(SystemExit) as failure:
        asyncio.run(audit.main())
    assert failure.value.code == 1
    rows = [json.loads(line) for line in output.read_text().splitlines()]
    assert rows[0]["leakage"] == "none"
    assert rows[1]["error"] == "run_failed"
    assert rows[2]["error"] == "timeout"
    assert rows[3]["error"] == "repo_not_found"
    assert peak == 2
