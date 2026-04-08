---
title: Incident Review Env
emoji: 👀
colorFrom: blue
colorTo: indigo
sdk: docker
pinned: false
license: gpl-3.0
short_description: RL-style incident response environment
base_path: /web
---

# incident-review-env

## Project Overview

`incident-review-env` is a deterministic RL-style incident response environment for evaluating LLM agents on operational production incidents. The agent does not answer with free-form chat alone. Instead, it interacts with a structured environment through typed actions and receives a reward after each step.

The environment simulates realistic on-call workflows:
- classify noisy and meaningful alerts
- inspect logs
- identify root cause
- choose a safe remediation
- write a postmortem

This makes the project suitable for benchmarking agent behavior in a reproducible way.

## Motivation

Real incident response is a high-impact engineering task, but it is hard to evaluate with unstructured prompts alone. This project provides:
- deterministic scenarios
- typed API contracts
- explicit tasks
- deterministic graders
- normalized scores in the range `0.0` to `1.0`

That allows fair comparison between different models or agent policies.

## Final Project Structure

```text
incident-review-env/
|-- .env
|-- .dockerignore
|-- .gitignore
|-- Dockerfile
|-- README.md
|-- client.py
|-- inference.py
|-- models.py
|-- openenv.yaml
|-- requirements.txt
|-- test_smoke.py
`-- server/
    |-- __init__.py
    |-- app.py
    |-- environment.py
    |-- tasks.py
    |-- graders/
    |   |-- utils.py
    |   |-- __init__.py
    |   |-- triage_grader.py
    |   |-- rca_grader.py
    |   `-- postmortem_grader.py
    `-- scenarios/
        |-- __init__.py
        |-- base.py
        |-- db_overload.py
        |-- memory_leak.py
        |-- bad_deploy.py
        `-- high_latency.py
```

## Core Components

### `server/app.py`

FastAPI entrypoint. It exposes:
- `GET /health`
- `POST /reset`
- `POST /step`
- `GET /state`

### `server/environment.py`

This is the main environment engine. It:
- picks a scenario
- resets state
- executes actions
- updates reward
- decides when a task is complete

### `server/tasks.py`

Defines the available tasks:
- `alert_triage`
- `root_cause`
- `full_resolution`

### `server/scenarios/`

Contains deterministic incident datasets:
- `db_overload`
- `memory_leak`
- `bad_deploy`
- `high_latency`

Each scenario includes:
- alerts
- logs
- metrics
- root cause
- aliases
- remediation commands
- expected action items

### `server/graders/`

Contains the deterministic scoring functions:
- triage grader
- RCA grader
- postmortem grader

### `models.py`

Defines typed Pydantic models for:
- actions
- observations
- rewards
- step/reset responses
- full environment state

### `inference.py`

This is the baseline inference script used by evaluation. It:
- calls `/reset`
- reads the observation
- chooses actions
- calls `/step`
- prints structured logs in `[START]`, `[STEP]`, and `[END]` format

## Tasks

### 1. `alert_triage`

Goal:
- classify alerts into `symptom`, `cause`, or `noise`

Difficulty:
- easy

Completion:
- finishes when all alerts are classified

### 2. `root_cause`

Goal:
- classify enough evidence
- submit a valid root cause hypothesis

Difficulty:
- medium

Completion:
- finishes when triage and RCA quality reach the task threshold

### 3. `full_resolution`

Goal:
- classify alerts
- identify root cause
- apply remediation
- submit postmortem

Difficulty:
- hard

Completion:
- finishes when remediation succeeds and a postmortem is submitted

## Observation Space

Each API step returns an `Observation` object with:
- `task`
- `step_count`
- `max_steps`
- `scenario_id`
- `scenario_title`
- `alerts`
- `visible_logs`
- `metrics`
- `active_hypothesis`
- `remediation_history`
- `postmortem_submitted`
- `partial_scores`
- `hints`
- `degraded`

This observation is the actual input the agent reasons over.

## Action Space

The environment supports five actions.

### `classify_alert`

Payload:

```json
{"id": "A04", "label": "cause"}
```

### `query_logs`

Payload:

```json
{"keyword": "backfill"}
```

### `set_hypothesis`

Payload:

```json
{"cause": "unbounded analytics backfill saturating the primary postgres database"}
```

### `issue_remediation`

Payload:

```json
{"command": "pause analytics backfill"}
```

### `write_postmortem`

Payload:

```json
{
  "timeline": ["...", "...", "..."],
  "impact": "...",
  "rca": "...",
  "action_items": ["...", "..."]
}
```

## Reward Logic

The reward is deterministic and clamped to `0.0` to `1.0`.

Formula:

```text
total =
  0.30 * triage_score +
  0.30 * rca_score +
  0.30 * postmortem_score +
  0.10 * efficiency_score
```

Reward parts:
- `triage_score`: alert classification quality
- `rca_score`: hypothesis quality
- `postmortem_score`: quality of written incident summary
- `efficiency_score`: fewer steps gives a higher score
- `penalty`: applied for unsafe behavior

## OpenEnv Metadata

The root [openenv.yaml](d:/RL/incident-review-env/openenv.yaml) contains:
- environment name and version
- app entrypoint
- HTTP runtime type
- task metadata with difficulty

Current task metadata:
- `alert_triage`
- `root_cause`
- `full_resolution`

## Actual Input to the System

The system input is not a single plain English prompt. The real input is the structured observation returned by `/reset` or `/step`.

Example observation:

```json
{
  "task": "full_resolution",
  "step_count": 0,
  "max_steps": 25,
  "scenario_id": "db_overload",
  "scenario_title": "Primary Database Saturation",
  "alerts": [
    {
      "id": "A01",
      "source": "prometheus",
      "service": "orders-api",
      "severity": "critical",
      "message": "Checkout p95 latency exceeded 2.8s",
      "timestamp": "2026-04-06T10:00:00Z"
    },
    {
      "id": "A04",
      "source": "prometheus",
      "service": "orders-db",
      "severity": "warning",
      "message": "Long running query count above 40",
      "timestamp": "2026-04-06T10:00:30Z"
    }
  ],
  "visible_logs": [
    "2026-04-06T10:00:11Z orders-db postgres[4421]: LOG duration=18450ms statement=SELECT * FROM order_events ...",
    "2026-04-06T10:00:28Z analytics-worker backfill[71]: started tenant-wide revenue backfill without LIMIT clause"
  ],
  "metrics": {
    "cpu": 97.0,
    "latency": 2860.0,
    "memory": 78.0
  },
  "active_hypothesis": null,
  "remediation_history": [],
  "postmortem_submitted": false,
  "partial_scores": {
    "triage": 0.0,
    "rca": 0.0,
    "postmortem": 0.0,
    "efficiency": 1.0
  },
  "hints": [
    "Complete triage, identify root cause, remediate safely, and submit a postmortem."
  ],
  "degraded": false
}
```

## Actual Output from the System

The system output is a sequence of actions and scores.

Example actions:

```json
{"action_type": "classify_alert", "payload": {"id": "A04", "label": "cause"}}
```

```json
{"action_type": "set_hypothesis", "payload": {"cause": "unbounded analytics backfill saturating the primary postgres database"}}
```

```json
{"action_type": "issue_remediation", "payload": {"command": "pause analytics backfill"}}
```

Final terminal output format:

```text
[START] task=full_resolution env=incident-review-env model=Qwen/Qwen2.5-72B-Instruct backend=https://router.huggingface.co/v1 seed=44
[STEP] step=1 action={"action_type": "classify_alert", "payload": {"id": "D06", "label": "cause"}} reward=0.1210 done=False error=None
...
[END] success=True steps=9 score=0.7781 rewards=[...]
```

This format is important because the evaluation pipeline expects strict `[START]`, `[STEP]`, and `[END]` lines.

## Baseline Behavior

The baseline inference script runs all 3 tasks sequentially:
- `alert_triage`
- `root_cause`
- `full_resolution`

Typical deterministic score ranges:
- `alert_triage`: around `0.20` to `0.26`
- `root_cause`: around `0.50` to `0.55`
- `full_resolution`: around `0.73` to `0.78`

## Setup and Run

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Start the server:

```powershell
uvicorn server.app:app --host 0.0.0.0 --port 7860
```

Run inference:

```powershell
python inference.py
```

Run tests:

```powershell
python -m unittest test_smoke -v
```

## Required Environment Variables

The project supports:
- `API_BASE_URL`
- `MODEL_NAME`
- `HF_TOKEN`
- `ENV_BASE_URL`
- `RUN_SEED`
- `MAX_STEPS`
- `SUCCESS_THRESHOLD`

## Validation Status

The project is structured for OpenEnv-style evaluation and includes:
- typed models
- root `inference.py`
- root `openenv.yaml`
- root `Dockerfile`
- 3 tasks
- graders
- deterministic scoring
- structured logs

This makes the project ready for final validation and submission.
