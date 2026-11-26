# Test-first feature and seeded faults

The hook was tested directly using PostToolUse JSON input. Each fault was introduced separately, tested, and fixed by restoring the saved source. Automatic hook execution inside Claude Code has not been tested.

## Local model readiness

After applying the TA's local timeout settings and rebuilding with a 96k context, `make check-model` returned:

```text
bash model/check.sh
WARN: 'bikeshare-coder' does not advertise tool support; Claude Code needs it.
Checking a real tool call (up to 30 minutes on the local model)...
OK model: bikeshare-coder at http://localhost:11434, num_ctx=98304, tool call works.
```

## Feature test written first

Added `test_three_day_mean_uses_strictly_earlier_dates` before implementing `cnt_roll_3`. It compares 2012-02-01 to the hand-computed mean of 2012-01-29 through 2012-01-31.

Command: `make test`

Relevant excerpts from the original run (pandas internals omitted). The full traceback is preserved in commit `0925452` in this file.

```text
    def test_three_day_mean_uses_strictly_earlier_dates(feats):
        """On 2012-02-01 use Jan 29, 30, 31, never Feb 1."""
        raw = load_raw().set_index("dteday")
        dates = pd.to_datetime(["2012-01-29", "2012-01-30", "2012-01-31"])
        expected = sum(raw.loc[dates, TARGET]) / 3
>       actual = feats.set_index("dteday").loc["2012-02-01", "cnt_roll_3"]
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

tests/test_leakage.py:74:
```

Final error and summary from the same run:

```text
>           raise KeyError(key) from err
E           KeyError: 'cnt_roll_3'

/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages/pandas/core/indexes/base.py:3812: KeyError
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_three_day_mean_uses_strictly_earlier_dates
1 failed, 14 passed in 1.83s
make: *** [test] Error 1
```

After implementing the shifted mean:

```text
python -m src.features
OK features: 714 rows, 15 features -> features.parquet
  temp, atemp, hum, windspeed, dayofweek, is_weekend, is_holiday, is_workday, month_sin, month_cos, weather_severity, cnt_lag_1, cnt_lag_7, cnt_roll_7, cnt_roll_3
python -m pytest tests/ -q
...............                                                          [100%]
15 passed in 1.59s
```

## Hook routing

Both direct invocations exited 0 with empty stdout and stderr.

| Payload | Result |
|---|---|
| Edit to src/features.py with passing tests | Exit 0 |
| Edit to docs/DECISIONS.md | Exit 0; no tests run |

## Forbidden column admitted

Claude Code run: observed the failing test and hook output, then repaired the fault in one turn. The hook was invoked directly with an Edit payload; this does not test automatic dispatch inside Claude Code.

Exact temporary change:

```diff
--- src/features.py
+++ src/features.py (fault)
@@ -82,7 +82,7 @@
 def feature_columns(df: pd.DataFrame) -> list[str]:
     """Numeric columns that are safe to feed the model."""
     numeric = df.select_dtypes(include="number").columns
-    return [c for c in numeric if c not in FORBIDDEN]
+    return [c for c in numeric if c not in FORBIDDEN or c == "casual"]
 
 
 if __name__ == "__main__":
```

`python -m pytest tests/test_leakage.py -q --tb=short` (exit 1):

```text
.F.......                                                                [100%]
=================================== FAILURES ===================================
__________________________ test_no_forbidden_features __________________________
tests/test_leakage.py:31: in test_no_forbidden_features
    assert not (cols & FORBIDDEN), f"forbidden columns in feature set: {cols & FORBIDDEN}"
E   AssertionError: forbidden columns in feature set: {'casual'}
E   assert not ({'atemp', 'casual', 'cnt_lag_1', 'cnt_lag_7', 'cnt_roll_3', 'cnt_roll_7', ...} & {'casual', 'cnt', 'cnt_2d_bfr', 'days_since_2011', 'instant', 'mnth', ...})
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_no_forbidden_features - AssertionError: fo...
1 failed, 8 passed in 0.93s
```

Hook stderr (exit 2):

```text
Leakage tests failed after editing /Users/bcan/Desktop/ma6/bikeshare-open/src/features.py:
feats =         dteday  instant  season  ...  cnt_lag_7   cnt_roll_7   cnt_roll_3
0   2011-01-10     10.0  WINTER  ...     134....142857  2183.333333
713 2012-12-31    731.0  WINTER  ...      920.0  1531.428571  2077.333333

[714 rows x 29 columns]

    def test_no_forbidden_features(feats):
        """Guards the gate, not the data: feature_columns() excludes FORBIDDEN by
        construction, so this cannot discover a *new* leaky column. What it
        catches is someone editing feature_columns() or FORBIDDEN -- which is
        exactly the fault the Step 7 hook demonstrates."""
        cols = set(feature_columns(feats))
>       assert not (cols & FORBIDDEN), f"forbidden columns in feature set: {cols & FORBIDDEN}"
E       AssertionError: forbidden columns in feature set: {'casual'}
E       assert not ({'atemp', 'casual', 'cnt_lag_1', 'cnt_lag_7', 'cnt_roll_3', 'cnt_roll_7', ...} & {'casual', 'cnt', 'cnt_2d_bfr', 'days_since_2011', 'instant', 'mnth', ...})

tests/test_leakage.py:31: AssertionError
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_no_forbidden_features - AssertionError: fo...
1 failed, 8 passed in 0.51s
```

`make test` after the repair (exit 0):

```text
python -m pytest tests/ -q
.................                                                        [100%]
17 passed in 1.66s
```

Repair turns: 1 (Claude Code).

## Current-day rolling mean

Claude Code run: observed the failing test and hook output, then repaired the fault in one turn. The hook was invoked directly with an Edit payload; this does not test automatic dispatch inside Claude Code.

Exact temporary change:

```diff
--- src/features.py
+++ src/features.py (fault)
@@ -73,7 +73,7 @@
     # If you add a longer lag, raise LAG_WARMUP in src/config.py.
     out["cnt_lag_1"] = out[TARGET].shift(1)
     out["cnt_lag_7"] = out[TARGET].shift(LAG_WARMUP)
-    out["cnt_roll_7"] = out[TARGET].shift(1).rolling(LAG_WARMUP).mean()
+    out["cnt_roll_7"] = out[TARGET].rolling(LAG_WARMUP).mean()
     out["cnt_roll_3"] = out[TARGET].shift(1).rolling(3).mean()
 
     return out.dropna().reset_index(drop=True)
```

`python -m pytest tests/test_leakage.py -q --tb=short` (exit 1):

```text
....F....                                                                [100%]
=================================== FAILURES ===================================
_______________________ test_rolling_mean_excludes_today _______________________
tests/test_leakage.py:57: in test_rolling_mean_excludes_today
    assert feats.set_index("dteday").cnt_roll_7[date] == pytest.approx(expected)
E   assert 4389.0 == 4414.857142857143 ± 0.00441486
E     
E     comparison failed
E     Obtained: 4389.0
E     Expected: 4414.857142857143 ± 0.00441486
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_rolling_mean_excludes_today - assert 4389....
1 failed, 8 passed in 0.74s
```

Hook stderr (exit 2):

```text
Leakage tests failed after editing /Users/bcan/Desktop/ma6/bikeshare-open/src/features.py:
[714 rows x 29 columns]

    def test_rolling_mean_excludes_today(feats):
        """cnt_roll_7 must be the mean of the 7 calendar days *before* today."""
        by_date = feats.set_index("dteday")[TARGET]
        date = feats.dteday.iloc[200]
        window = [date - pd.Timedelta(days=k) for k in range(1, 8)]
        if all(d in by_date.index for d in window):
            expected = sum(by_date[d] for d in window) / 7
>           assert feats.set_index("dteday").cnt_roll_7[date] == pytest.approx(expected)
E           assert 4389.0 == 4414.857142857143 ± 0.00441486
E             
E             comparison failed
E             Obtained: 4389.0
E             Expected: 4414.857142857143 ± 0.00441486

tests/test_leakage.py:57: AssertionError
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_rolling_mean_excludes_today - assert 4389....
1 failed, 8 passed in 0.46s
```

`make test` after the repair (exit 0):

```text
python -m pytest tests/ -q
.................                                                        [100%]
17 passed in 1.88s
```

Repair turns: 1 (Claude Code).

## Weather raise removed

Claude Code run: observed the failing test and hook output, then repaired the fault in one turn. The hook was invoked directly with an Edit payload; this does not test automatic dispatch inside Claude Code.

Exact temporary change:

```diff
--- src/features.py
+++ src/features.py (fault)
@@ -27,7 +27,7 @@
     known = series.dropna()
     unknown = set(known.unique()) - set(WEATHER_ORDER)
     if unknown:
-        raise ValueError(f"unmapped weather labels: {sorted(unknown)}")
+        pass  # seeded fault: unknown labels silently map to NaN
     return series.map(WEATHER_ORDER).astype(float)
 
 
```

`python -m pytest tests/test_leakage.py -q --tb=short` (exit 1):

```text
........F                                                                [100%]
=================================== FAILURES ===================================
______________________ test_weather_rejects_unseen_labels ______________________
tests/test_leakage.py:79: in test_weather_rejects_unseen_labels
    with pytest.raises(ValueError, match="unmapped weather labels.*SNOW"):
E   Failed: DID NOT RAISE ValueError
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_weather_rejects_unseen_labels - Failed: DI...
1 failed, 8 passed in 0.47s
```

Hook stderr (exit 2):

```text
Leakage tests failed after editing /Users/bcan/Desktop/ma6/bikeshare-open/src/features.py:
........F                                                                [100%]
=================================== FAILURES ===================================
______________________ test_weather_rejects_unseen_labels ______________________

    def test_weather_rejects_unseen_labels():
>       with pytest.raises(ValueError, match="unmapped weather labels.*SNOW"):
E       Failed: DID NOT RAISE ValueError

tests/test_leakage.py:79: Failed
=========================== short test summary info ============================
FAILED tests/test_leakage.py::test_weather_rejects_unseen_labels - Failed: DI...
1 failed, 8 passed in 0.47s
```

`make test` after the repair (exit 0):

```text
python -m pytest tests/ -q
.................                                                        [100%]
17 passed in 1.13s
```

Repair turns: 1 (Claude Code).

## Bash cp bypasses Edit|Write

Ran `cp /private/tmp/ma6-raw-probe.csv data/raw/bash_copy_probe.csv`, creating a temporary extra file in data/raw. The original bike_daily.csv was unchanged. The hook matches Edit and Write, so a Bash command would not trigger it. Passing the Bash payload directly also returned 0 without running tests.

Both `cp` and the direct hook invocation exited 0 with empty stdout and stderr.

make data while the extra file exists (exit 2)

```text
python -m src.ingest
Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "/Users/bcan/Desktop/ma6/bikeshare-open/src/ingest.py", line 41, in <module>
    df = load_raw()
         ^^^^^^^^^^
  File "/Users/bcan/Desktop/ma6/bikeshare-open/src/ingest.py", line 27, in load_raw
    raise ValueError(f"unexpected raw files: {unexpected}")
ValueError: unexpected raw files: ['bash_copy_probe.csv']
make: *** [data] Error 1
```

make data after removing only the probe (exit 0)

```text
python -m src.ingest
OK ingest: 728 rows, 2011-01-03 -> 2012-12-31
```

The added directory check in src/ingest.py caught the extra file during `make data`. The SHA256 check would catch changes to the main CSV. A Stop hook running `make test` could check at the end of a Claude turn, or filesystem permissions could prevent the write; neither was added. The probe was removed. Main CSV SHA256 before and after: `a6bed1577f6e4de56dcfae6d8315985073cc0ad3446c8c99ed60c86a0b5ad9dc`.
