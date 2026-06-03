# RLHF System

An end-to-end system for understanding how Reinforcement Learning from Human Feedback works — from collecting human preferences to producing training-ready data. Built as a learning project to make every decision in the RLHF data pipeline visible and auditable.

## Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                           RLHF System                                  │
│                                                                        │
│  ┌──────────────────────┐         ┌──────────────────────────────┐    │
│  │      annotator/       │         │          pipeline/            │    │
│  │                       │         │                              │    │
│  │  React frontend       │         │  ingest.py  (HF or local)   │    │
│  │  FastAPI backend      │  JSONL  │  filter.py  (quality gates) │    │
│  │  SQLite database      │────────▶│  reformat.py (TRL format)   │    │
│  │                       │         │  stats.py   (summary)       │    │
│  │  Human annotators     │         │                              │    │
│  │  compare response     │         │  Output: training-ready      │    │
│  │  pairs (A vs B)       │         │  JSONL for reward models     │    │
│  └──────────────────────┘         └──────────────────────────────┘    │
│              │                                    ▲                     │
│              └────────────────────────────────────┘                     │
│                     scripts/export_and_run.sh                           │
└────────────────────────────────────────────────────────────────────────┘
```

## Components

### `annotator/` — Human Preference Collection

A full-stack annotation interface for pairwise LLM response comparison. Given a prompt and two model responses, an annotator chooses which is better. Features:

- **Least-annotated-first queue** — maximizes dataset coverage
- **Position randomization** — detects and controls for position bias via `response_a_shown_as`
- **JSONL export** — Anthropic HH-RLHF compatible schema

### `pipeline/` — Data Preprocessing

Downloads Anthropic's HH-RLHF dataset (or accepts local JSONL from the annotator), applies configurable quality filters, and outputs training-ready JSONL for TRL's RewardTrainer/SFTTrainer. Filters:

- Duplicate responses (zero preference signal)
- Minimum response length
- Junk patterns (dots, "N/A", filler)
- Toxic content (auditable blocklist, no ML dependencies)

### `scripts/export_and_run.sh` — The Glue

One command that exports annotations from the running backend and feeds them through the pipeline:

```bash
./scripts/export_and_run.sh
```

This makes the connection between the two components tangible and runnable.

## Quick Start

### 1. Start the annotator

```bash
cd annotator/backend
pip install -r requirements.txt
python -m uvicorn main:app --reload

# In another terminal:
cd annotator/frontend
npm install
npm run dev
```

Open http://localhost:5173, enter an annotator name, and label some pairs.

<img width="1211" height="798" alt="Screenshot 2026-05-22 at 12 44 01 PM" src="https://github.com/user-attachments/assets/7a81f0f8-b0a0-4852-9dde-5e573e4d8e81" />
<img width="747" height="491" alt="Screenshot 2026-05-22 at 12 43 22 PM" src="https://github.com/user-attachments/assets/635227f4-910a-40d1-98b8-336dabf9012d" />

### 2. Run the full pipeline on your annotations

```bash
pip install -r pipeline/requirements.txt
./scripts/export_and_run.sh
```

### 3. Or run the pipeline on Anthropic's HH-RLHF dataset

```bash
cd pipeline
python -m src.pipeline --split train --max_samples 5000
```

<img width="535" height="971" alt="Screenshot 2026-05-29 at 3 00 13 PM" src="https://github.com/user-attachments/assets/8bf659b9-b999-48d8-a0b7-f9eab057f851" />

## Quality Dashboard

The Quality Dashboard monitors labeler performance using metrics computed from the annotation database. It helps identify annotators whose labeling patterns deviate significantly from the group.

### Metrics

- **Agreement Rate** — Fraction of tasks where a labeler agreed with the majority vote (only computed for tasks with multiple annotations)
- **Cohen's Kappa** — Measures agreement beyond chance: `(Po - Pe) / (1 - Pe)`, where Po is observed agreement and Pe is expected agreement by random chance
- **Positive Rate** — Fraction of tasks where the labeler chose response A / "preferred"
- **Z-Score** — How many standard deviations a labeler's kappa is from the group mean

### Anomaly Detection

A labeler is flagged as anomalous if any of these conditions hold:
- |z-score| > 2.0 (kappa far from the mean)
- Positive rate > 85% (always picks A)
- Positive rate < 15% (always picks B)

### Usage

1. Navigate to `/quality` in the frontend (or click the "Quality" button in the annotation nav)
2. Click **Recompute Metrics** to calculate/refresh quality scores from the latest annotations
3. Click any labeler row to see their detail page with metric history and recent annotations
4. Visit `/quality/anomalies` to see only flagged labelers

To seed test data with intentional anomalies:

```bash
cd annotator/backend
python seed_quality.py
```

The dashboard reads from the same SQLite database as the annotation UI — no data duplication.
<img width="1118" height="960" alt="Screenshot 2026-06-03 at 3 41 34 PM" src="https://github.com/user-attachments/assets/1b9485db-7465-47ac-aa17-7c0655948413" />


## Testing

```bash
# Pipeline filter tests
cd pipeline && python -m pytest tests/ -v

# Annotator queue logic tests
cd annotator/backend && python -m pytest tests/ -v
```

## Project Structure

```
rlhf-system/
├── annotator/
│   ├── frontend/       React + Vite annotation UI
│   └── backend/        FastAPI + SQLite
├── pipeline/
│   ├── src/            ingest → filter → reformat → stats
│   ├── tests/          Unit tests for filter heuristics
│   └── output/         Generated JSONL files
├── scripts/
│   └── export_and_run.sh
└── README.md
```
