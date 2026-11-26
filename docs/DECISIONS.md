# Decisions

One line per methodological decision: what you chose, why, and what it changed.

- Exclude `casual`, `registered`: they sum to `cnt` exactly. Leaky model R^2 1.000 -> honest ridge 0.583.
- Exclude `cnt_2d_bfr`: a shipped 2-day lag we cannot test the alignment of. Build our own lags instead.
- Exclude `instant`, `yr`, `days_since_2011`: time indexes let a tree predict a flat constant past 2011 and a linear model extrapolate a trend we have no grounds for.
- Split 2011 / H1 2012 / H2 2012 by date. Test set touched once, after all feature work.
- Report mean and persistence baselines with every score. Persistence (test R^2 0.510, MAE 840) is within 0.07 R^2 of ridge and beats it on MAE; that caveat goes in the report.

- 2026-11-25 — Pinned the numerical package versions used locally so the saved results can be reproduced; scikit-learn 1.5.0 gives slightly different boosting scores from the lesson.
- 2026-11-25 — Added `cnt_roll_3`, the mean of d-3 through d-1, after calendar reindexing. All inputs are known before d, and the existing seven-day warm-up is sufficient.
- 2026-11-25 — Retained `cnt_roll_3`: boosting validation R² rose from 0.2368 to 0.2564 (+0.0196), while ridge fell from 0.6475 to 0.6439 (−0.0036). This choice used validation scores.
- 2026-11-25 — Kept numeric feature selection and added an explicit raw-column classification test. Classified `season`, `mnth`, and `weekday` as redundant so a new or renamed column fails a check.
- 2026-11-25 — Added an unknown-weather-label test because the existing data alone would not catch removal of the encoder's error.
- 2026-11-25 — Added raw-file SHA256 and directory checks to catch writes through Bash, which the Edit/Write hook does not cover.
- 2026-11-25 — Updated CLAUDE.md with the three-day feature rule, `/seed-fault`, the reproduction command, and raw-data checks; it has 47 lines.
- 2026-11-25 — Tried one target transformation: today's count minus yesterday's count. Adding yesterday back gives boosting validation R² 0.6254 and MAE 795.3. This is defensible for daily forecasts with yesterday's count available.
- 2026-11-25 — Froze the feature and transformation choices before final test comparisons; kept reports/metrics.json untransformed. Unlike the starter's stated policy above, test scores had already appeared during setup and in inherited tests. No feature or transformation choice used test comparisons.
- 2026-11-25 — Recommend persistence when MAE is the objective: its test MAE is 840.1 versus ridge's 946.2, although ridge has higher R² (0.5800 versus 0.5099).
- 2026-11-25 — Changed `make model` to pass a temporary Modelfile by path because this Ollama version rejects `-f -`; the base model and 65,536-token context are unchanged.
- 2026-11-25 — Applied the TA's local timeout guidance: API_TIMEOUT_MS and CLAUDE_STREAM_FIRST_BYTE_TIMEOUT_MS are both 1,800,000 ms; configured a 96k context and q8_0 cache at server startup. Kept qwen3.5:9b and the local endpoint.
- 2026-11-25 — Fixed make check-model to require a successful HTTP response containing an actual ping tool call before printing OK; the starter could print success after a failed request.
- 2026-11-25 — Confirmed the rebuilt local model passes the strict ping-tool check at 98,304 tokens; retained the local setup after the metadata capability warning.
- 2026-11-25 — The local-model assignment request timed out; retained the existing pipeline, model choices, and saved scores. Tool use is summarized in REPORT.md.
- 2026-11-25 — Repeated each source fault with Claude Code observing the failing output before a one-turn repair; kept direct hook checks separate from unverified automatic Claude delivery.
- 2026-11-25 — Used an independent Claude Code self-review, saved in reports/audit.jsonl with its provenance. This is a substitute for the uncompleted Agent SDK run, not evidence that the SDK requirement was completed.
- 2026-11-25 — Corrected the SDK identity tool to read Parquet and require absolute paths; isolated per-repository failures and reported their count so one failed backend cannot silently invalidate a batch.
- 2026-11-25 — Audited aathijmuthu/bikeshare-open at 0f0f23b using an independent Claude Code reviewer and the five leakage-auditor checks: no material findings. Exact boosting reproduction remains unverified without the teammate's pinned versions.
- 2026-11-25 — Added a command-line batch backend after the local setup trial with the same report schema, deterministic identity check, bounded concurrency, and explicit failures; retained the original SDK backend as an option.
- 2026-11-25 — Accepted the live batch finding that the target-change artifact lacked baselines; added both count-scale baselines to that artifact without changing the transformation or model scores. Preserved the original audit finding and documented its resolution.

- 2026-11-25 — Migrated the batch auditor to Claude Agent SDK only; validate both structured and text responses, retain bounded concurrency and timeout errors, and keep historical findings distinct from a new SDK run. Local checks are recorded in docs/SDK_VALIDATION.md.
