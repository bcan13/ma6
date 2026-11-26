# Audit

## Teammate repository

Repository: [aathijmuthu/bikeshare-open](https://github.com/aathijmuthu/bikeshare-open).

Revision reviewed: [`0f0f23b`](https://github.com/aathijmuthu/bikeshare-open/commit/0f0f23b7dd8a7164287ed4c5ef14f3dd905ed05b). The downloaded GitHub archive identifies this commit. The similarly named local bikeshare-teammate folder was not used because it points to a different repository.

An independent Claude Code reviewer followed `.claude/agents/leakage-auditor.md`. This was a Claude Code review using those instructions, not a Claude Code slash-command run.

Reviewer output, verbatim:

> All five checks pass: no target leakage, correct temporal ordering and train-only fitting, calendar-safe lags, bounded row loss, and both mean and persistence baselines reported.

### Verdict

I agree that the review found no error that changes the reported conclusions. The new seven-day standard deviation is shifted before aggregation, the split respects time, and both baselines accompany the models. All 19 tests passed, and the eight report rows match the committed metrics. The baselines and both ridge variants also reproduce to the printed digits in the available environment. I could not verify the exact boosting scores because the teammate pins scikit-learn 1.9.1 while this environment has 1.5.0; a difference from that rerun is not evidence of a bug. The conclusions remain conditional on observed same-day weather and daily updates of past demand, as the teammate's report acknowledges.

## Own repository: Claude Code review

A separate Claude Code reviewer read the repository and ran the checks below. Its structured result is reproduced below; reports/audit.jsonl contains the historical batch findings described at the end of this document. This substitutes a Claude Code self-review for the requested Claude Agent SDK run; it does not establish completion of that SDK requirement.

Reviewer summary:

Independent Claude Code self-review—not a Claude Agent SDK run or a teammate audit: all five methodology checks passed under the starter’s stated weather-availability assumption; no finding changes the reported numbers or invalidates the stated conclusions.

Verified:

- Raw CSV hash matches the required hash; no forbidden feature reaches either model.
- Every retained date has correctly aligned 1-day and 7-day lags and shifted 3-day and 7-day means.
- Changing targets on or after 2012-02-01 leaves that date’s feature vector unchanged.
- No exact target identity exists among model-feature subsets of sizes 1–3, including an intercept.
- Splits contain 348 / 182 / 184 rows in the specified date periods; the ridge scaler fits training rows only.
- Row accounting is 728 → 714, with 14 legitimate losses.
- Both baselines appear in both feature comparisons, and recomputed metrics match the committed JSON exactly.
- `make test`: **17 passed in 1.26s**.

A fresh dependency installation was not verified. Observed same-day weather is an inherited assumption already qualified in REPORT.md; these checks do not establish performance using real weather forecasts.

```json
{
  "repo": "bikeshare-open",
  "leakage": "none",
  "temporal_ok": true,
  "baseline_reported": true,
  "reproducible": true,
  "findings": [],
  "confidence": "high"
}
```

## Self-review verdict

The reviewer found no error that changes the reported scores. Its checks support the leakage exclusions, historical feature alignment, temporal split, and baseline comparison. The conclusions still depend on the starter's weather-availability assumption, and a clean source run using installed dependencies does not verify a fresh dependency installation.

## Agent SDK attempt

The SDK is now installed. The command `python agent/audit.py . --out /private/tmp/ma6-sdk-audit-attempt.jsonl` was attempted, but the session cannot connect to local Ollama. It was stopped without a completed batch result. The initial missing-SDK error has therefore been superseded. The separate Claude Code review is reproduced above.

## Auditor follow-up review

Reviewer summary:

Independent Claude Code follow-up: no newly introduced correctness issue was found in the auditor changes. Direct CSV and Parquet tool calls detected the same exact target identity. Absolute repository paths, per-repository exception handling, failure counts, and the strengthened review instructions are consistent with the intended behavior.

One inherited limitation remains: relative table paths resolve against the batch process’s working directory. The reviewer should pass absolute table paths when auditing multiple repositories. Selecting only actual model inputs remains an instruction to the reviewer, not a constraint enforced by the identity tool.

Resolution: the identity tool now rejects relative table paths, and the review prompt requires absolute paths. It can still test any supplied candidate set, including the raw count columns for the leakage demonstration; the reviewer must identify the model's actual input columns.

## Claude Agent SDK migration

The batch runner now uses Claude Agent SDK exclusively:
`python agent/audit.py . --out reports/audit.jsonl`. It validates the final
structured response and the text fallback, bounds concurrency, and reports
per-repository timeouts and errors. The SDK supplies its Claude Code executable.
See docs/SDK_VALIDATION.md for the tests and live attempt. A successful
model-backed SDK audit has not yet been verified.

The report in reports/audit.jsonl predates this migration. Its schema fields
and findings are retained, while optional backend labels were removed. It is
historical evidence of the baseline finding, not evidence of a new SDK run.

## Historical batch finding and resolution

The earlier batch run returned the following finding, verbatim. Its schema fields and finding text are preserved in reports/audit.jsonl.

> The target-change experiment reports validation and test model scores without either baseline in reports/target_change.json.

> Every model result must include mean and persistence comparisons. Include both baselines on the original count scale alongside hgb_change; its test MAE of 876.0 is worse than persistence's 840.1.

I agree: the report compared persistence, but the experiment artifact itself should contain both baselines. Updated `target_change_scores()` to fit the mean on training counts and use yesterday's count for persistence, then score both on the same validation and test dates. Regenerated reports/target_change.json with both baselines. The transformed model scores did not change. The saved audit finding remains as historical evidence; it predates this fix and the SDK migration. The main metrics file already contained both baselines.
