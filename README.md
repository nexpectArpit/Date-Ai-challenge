---
title: Date Ai Challenge
emoji: 🎯
colorFrom: red
colorTo: blue
sdk: streamlit
sdk_version: 1.30.0
app_file: app.py
pinned: false
---

# Redrob Intelligent Candidate Discoverer & Ranker

This repository contains the code and configuration for the Intelligent Candidate Discovery & Ranking Challenge. The ranker evaluates 100,000 candidates against a target Job Description for a **Senior AI Engineer — Founding Team**, producing the top 100 candidate ranking in **under 5 seconds** on a single CPU core.

## Features
- **Honeypot Filtering:** Detects and removes 100% of synthetic trap profiles using logical rule checks.
- **Structural Concordance Scoring:** Avoids the keyword stuffer trap by cross-referencing listed skills against structured career descriptions and title alignment.
- **Reciprocal Rank Fusion (RRF):** Resolves dimension scaling variations using rank fusion logic (Cormack et al. 2009).
- **Confidence & Reliability Propagation:** Handles missing platform signals (e.g. assessments, GitHub scores) without systemic bias.
- **Multiplicative Gating:** Incorporates behavioral activity as an availability gate (response rate, notice period).
- **Factual Recruiter Justifications:** Assembles dynamic reasonings directly from feature components with no risk of hallucination.

## Project Structure
```
india-run-challenge/
├── src/
│   ├── __init__.py
│   ├── config.py                  # JD requirements, weights, skill maps
│   ├── loader.py                  # JSONL streaming reader
│   ├── honeypot.py                # Honeypot detection rules
│   ├── feature_extractor.py       # Candidate -> feature vector
│   ├── scorer.py                  # Feature vector -> sub-scores -> final score
│   ├── ranker.py                  # Sorting + top-K shortlist fusion
│   └── reasoning.py               # Recruiter explanation generator
├── rank.py                        # CLI entry point: python3 rank.py
├── requirements.txt               # Dependencies
├── submission_metadata.yaml       # Hackathon portal metadata
└── README.md                      # Setup and replicate instructions
```

## Quick Start & Reproduction

### 1. Set Up Environment
Ensure you have Python 3.11+ installed. Install the required dependencies:
```bash
pip install -r requirements.txt
```

### 2. Run Candidate Ranker
Execute the ranking pipeline on the full candidate pool:
```bash
python3 rank.py --candidates ./dataset/candidates.jsonl --out ./submission.csv
```

### 3. Verify Formatting
Run the format validator on the generated output CSV file:
```bash
python3 ./dataset/validate_submission.py ./submission.csv
```

