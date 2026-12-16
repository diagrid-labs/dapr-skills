# Session metric baselines

Measured sessions for each scenario, recorded on `main`. A pull request that changes a skill may use one of these rows as its "before" when the skill folder is unchanged since the commit the row was measured at; `scripts/metrics/check_session_comparison.py` checks that. This file is append-only: add rows, never edit or delete them. Paste the ten metrics columns from `session_metrics.py --latest`, then fill in client version, model, commit and date.

## create-workflow-dotnet

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## create-workflow-java

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## create-workflow-python

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## operate-stuck-workflow

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## review-determinism-dotnet

| client | model | plugin | tokens in | tokens out | model requests | tool calls (all / diagrid / failed / repeated) | user turns | skills (bytes) | wall time | client version | model | commit | date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
