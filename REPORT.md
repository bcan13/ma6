# Results

The raw data has 728 rows from 2011-01-03 to 2012-12-31, with one missing day, 2011-03-10. Reindexing before creating lags makes that gap explicit. The seven-day warm-up and the rows affected by the gap remove 14 original rows, leaving 714. The split is unchanged: 348 training rows from 2011, 182 validation rows from H1 2012, and 184 test rows from H2 2012.

The new feature, `cnt_roll_3`, is the average demand over the previous three calendar days. It uses counts available before the prediction date and causes no extra row loss. The table compares the original features with the new feature added. Both baselines are included, and MAE is measured in rides per day.

| Features | Model | Validation R² | Validation MAE | Test R² | Test MAE |
|---|---|---:|---:|---:|---:|
| Before | baseline_mean | -0.9318 | 2002.2 | -2.1441 | 2847.7 |
| Before | baseline_persistence | 0.4507 | 900.6 | 0.5099 | 840.1 |
| Before | ridge | 0.6475 | 832.9 | 0.5833 | 947.1 |
| Before | hgb | 0.2368 | 1290.8 | -0.4766 | 1961.9 |
| After | baseline_mean | -0.9318 | 2002.2 | -2.1441 | 2847.7 |
| After | baseline_persistence | 0.4507 | 900.6 | 0.5099 | 840.1 |
| After | ridge | 0.6439 | 836.5 | 0.5800 | 946.2 |
| After | hgb | 0.2564 | 1263.8 | -0.4341 | 1927.1 |

Run `make all` to reproduce reports/metrics.json. The top-level model entries contain the final results; `before_feature` contains the original feature comparison on the same dates. A clean source checkout reproduced this file exactly using the existing environment. A fresh dependency installation still needs checking. Numerical package versions are pinned in requirements.txt; these runs use Python 3.12.1 and scikit-learn 1.5.0, so the boosting results differ slightly from the lesson's reference scores.

The feature test was committed before implementation and failed because `cnt_roll_3` did not exist. It checks the value on 2012-02-01 against the mean of January 29–31. The original 17 methodology tests passed in the recorded run; the expanded suite now has 30 passing tests, including SDK-runner checks. The three seeded source faults also produced failing tests and hook exit code 2; the exact changes and output are in docs/SEEDED_FAULTS.md. Each fault was repaired in one Claude Code turn after observing the failure. The hook was invoked directly; automatic delivery inside Claude Code was not observed.

# Headline finding

The leakage check shows why a perfect score is misleading here: `casual + registered` reproduces `cnt`, with a maximum least-squares residual of 5.46e-12. Under the temporal split, the final mean baseline has test R² −2.1441, persistence 0.5099, ridge 0.5800, and boosting −0.4341. Boosting still beats the mean baseline despite its negative score, while ridge beats persistence by only 0.0701 R². Demand grew from a daily average of 3,427.3 in 2011 to 5,599.9 in 2012. The training maximum is 6,043 rides, and 56.52% of test days exceed it; test demand reaches 8,714. The tree model struggles with this higher demand, while ridge can extrapolate through its lag features. That does not explain every validation error: the training set is small and the boosting settings were not tuned. The new feature was retained because it improved boosting validation R² by 0.0196, although it reduced ridge's by 0.0036.

# Exercise 4: target transformation

The transformation predicts the change from yesterday: `cnt - cnt_lag_1`. After fitting boosting to this target, yesterday's observed count is added back to get the predicted number of rides. The model can then predict a count above the 2011 training range without having to learn the higher demand level directly. No boosting settings were changed, and no other transformation was tried.

On validation, transformed boosting reaches R² 0.6254 and MAE 795.3, compared with 0.2564 and 1,263.8 before transformation. It now competes with ridge, which scores 0.6439 and 836.5: the transformed tree has slightly worse R² but lower MAE. After freezing this choice in commit b734d3c, its final test results were R² 0.5714 and MAE 876.0. That MAE still loses to persistence's 840.1.

This transformation is defensible for a daily forecast because yesterday's count is already known. A week-ahead forecast would need another way to obtain the intervening counts. The starter also uses observed same-day weather; deployment would require forecast weather and an evaluation using those forecasts. Run `python -m src.train --target-change` after `make features` to reproduce this experiment in reports/target_change.json. The default metrics file remains untransformed.

The test set was not accessed only once: the initial setup printed starter test scores, and an inherited test evaluates ridge on test rows. Feature and transformation choices used validation comparisons, and the final test scores were inspected after those choices were fixed. This falls short of the assignment's strict instruction to leave test untouched.

# Exercise 5: ridge vs persistence

Persistence is the better choice if average absolute daily error is the deployment objective. Ridge improves test R² from 0.5099 to 0.5800 but increases MAE from 840.1 to 946.2: an extra 106.1 rides per day, or 12.6%. Validation favored ridge on MAE, 836.5 versus 900.6, but that advantage did not hold on test. Its standardized coefficients include 375.4 for the seven-day mean, 285.2 for yesterday's count, and 226.1 for the three-day mean, compared with −283.5 for weather severity and 190.2 for temperature. Ridge uses more than yesterday's count, but recent demand remains a large part of its prediction. These correlated coefficients do not establish causal importance. If large misses were especially costly, ridge's better squared error could matter. With MAE as the objective, these results do not justify choosing it over persistence.

# Attribution

Claude Code is the configured agent harness, with Claude Agent SDK used by the batch auditor. The exact underlying model identifier and parameter count for the assisted edits were not recorded. The local setup trial used qwen3.5:9b via Ollama, first at 64k and then at 96k context; its first assignment request timed out. A completed model-backed Claude SDK audit remains unverified.

The historical batch findings in reports/audit.jsonl identified missing baselines in reports/target_change.json. I accepted the finding and updated the transformation experiment to write the mean and persistence baselines on the original count scale alongside hgb_change. The transformed scores are unchanged. The file retains the historical report's schema fields and findings, with optional backend labels removed during the SDK migration; it is not a new SDK result. The teammate review is recorded in docs/AUDIT.md, and the new SDK validation is in docs/SDK_VALIDATION.md.

Files and functions generated or modified with AI assistance:

- `src/features.py`, `tests/test_leakage.py`, and `tests/test_contract.py`: the new feature and verification tests.
- `src/config.py` and `src/ingest.py`: column classification and raw-data checks.
- `src/train.py`: before/after scoring and the target-transformation experiment.
- `agent/audit.py` and `tests/test_audit.py`: Claude SDK integration and its response-validation, timeout, failure-isolation, and concurrency checks; Parquet support and absolute-path validation for the identity tool.
- Model setup changes in Makefile, model/Modelfile, model/check.sh, README.md, and .claude/settings.json.
- Workflow and documentation edits: the `seed-fault` skill, CLAUDE.md, decision log, fault records, and this report; commands also produced the saved result files.

Methodological choices recorded in docs/DECISIONS.md:

- Predict `cnt`; exclude the leaking count columns and other forbidden inputs.
- Split by date into 2011 / H1 2012 / H2 2012.
- Compare both models with mean and persistence baselines.

The original decision-log entries record these constraints; the dated entries document the feature's availability argument and retention choice, the target transformation, and the persistence recommendation. The original models, split, baselines, hook, and auditor came from the starter; the changes to the auditor are listed above.
