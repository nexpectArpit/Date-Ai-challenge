# Submission Audit Report

Audit date: 2026-07-02  
Workspace: `/Users/arpittripathi/Desktop/india-run-challenge`  
Submission checked: `submission.csv`

## Verdict

`submission.csv` is generated correctly from the current project code and passes the official format validator.

The output is reproducible: rerunning `rank.py` against `dataset/candidates.jsonl` produced a byte-for-byte identical CSV at `/private/tmp/india_run_submission_recheck.csv`.

Important limitation: local checks can validate format, reproducibility, dataset consistency, honeypot filtering, and reasoning sanity. They cannot prove hidden leaderboard quality because the challenge ground truth is not included in the repository.

## Validation Results

- Official validator result: passed.
- Row count: 100 data rows plus 1 header row.
- Required header: present exactly as `candidate_id,rank,score,reasoning`.
- Unique candidate IDs: 100.
- Candidate IDs found in dataset: 100/100.
- Unique ranks: 1 through 100.
- Score ordering: non-increasing, no monotonicity violations.
- Empty reasoning rows: 0.
- Reproducibility: existing `submission.csv` matched fresh generated output exactly.
- Honeypots in top 100, using project detector: 0.

## Observed Output Shape

- Rank 1: `CAND_0002025`, score `0.0158`.
- Rank 100: `CAND_0094759`, score `0.0069`.
- Score range: `0.0069` to `0.0158`.
- Duplicate adjacent score values: 55. This is allowed by the spec as long as ranks are unique and ties are deterministic.
- Reasoning length range: 261 to 537 characters.

Top-100 profile distribution:

- Most common titles:
  - 16 Recommendation Systems Engineer
  - 12 Applied ML Engineer
  - 11 Machine Learning Engineer
  - 10 Search Engineer
  - 10 ML Engineer
- Years of experience:
  - min: 3.0
  - median: 6.3
  - max: 9.0
  - outside strict 5-9 range: 20 candidates
- Preferred-city count: 27 candidates.

The candidates generally align with the JD focus on AI/ML, ranking, retrieval, recommendation systems, and production engineering. The 20 candidates outside 5-9 years are not automatically wrong because the JD says the range is flexible when other signals are strong.

## Reproduction Log

Command:

```bash
python3 rank.py --candidates dataset/candidates.jsonl --out /private/tmp/india_run_submission_recheck.csv
```

Output:

```text
2026-07-02 22:05:50,745 - ranker_main - INFO - Starting candidate discovery pipeline. Parsing input: dataset/candidates.jsonl
2026-07-02 22:05:55,277 - ranker_main - INFO - Stream loader, filtering and scoring complete. Loaded: 34350 candidates. Time: 4.53s
2026-07-02 22:05:55,306 - ranker_main - INFO - RRF fusion and ranking selection complete. Selected top 100. Time: 0.03s
2026-07-02 22:05:55,306 - ranker_main - INFO - Exporting ranked candidates to target output: /private/tmp/india_run_submission_recheck.csv

REDROB CANDIDATE DISCOVERY PIPELINE - EVALUATION SUMMARY
Dataset Diagnostics:
  - Total Candidates Processed: 100,000
  - Pre-filter Candidates Removed: 64,880
  - Missing-Data Profiles Identified: 30,170

Validation Metrics:
  - Honeypots Detected and Removed: 770
  - Keyword Stuffers Detected: 3138
  - Total Bonuses Applied: 807
  - Total Penalties Applied: 3138

Pipeline Stage Latency:
  - Loader, Filtration & Scoring: 4.53s
  - RRF Shortlist Fusion: 0.03s
  - Recruiter Explanations Generation: 0.00s
  - Total Pipeline Execution Time: 4.56 seconds

Final Score Distribution (Top 100):
  - RRF range 0.90+: 1 candidates
  - RRF range 0.80-0.89: 7 candidates
  - RRF range 0.70-0.79: 27 candidates
  - RRF range 0.60-0.69: 65 candidates
  - RRF range <0.60: 0 candidates

Top 3 Rejection / Prefilter Reasons:
  - prefilter_non_tech_no_ai_skills: 64,880 candidates
  - expert_no_endorse_count_3: 528 candidates
  - expert_no_endorse_count_4: 144 candidates
2026-07-02 22:05:55,309 - ranker_main - INFO - Pipeline executed successfully.
```

## Validator Log

Command:

```bash
python3 dataset/validate_submission.py submission.csv
```

Output:

```text
Submission is valid.
```

Fresh output validation:

```bash
python3 dataset/validate_submission.py /private/tmp/india_run_submission_recheck.csv
```

Output:

```text
Submission is valid.
```

Reproducibility comparison:

```bash
cmp -s submission.csv /private/tmp/india_run_submission_recheck.csv
```

Result:

```text
cmp_exit=0
```

## Consistency Checks

Dataset membership and ordering check:

```text
submission_rows 100
unique_ids 100
all_ids_in_dataset True
first_rank_score 1 0.0158 CAND_0002025
last_rank_score 100 0.0069 CAND_0094759
monotonic_violations 0
score_minmax 0.0069 0.0158
duplicate_scores 55
reasoning_empty 0
reasoning_minmax_len 261 537
```

Honeypot check:

```text
honeypots_in_top100 0
```

Reasoning grounding check:

```text
basic_title_yoe_reasoning_mismatches 0
```

## Caveats And Risks

1. The file is named `submission.csv`. The spec says the submitted filename should be the team's registered participant ID with `.csv` extension, for example `team_xxx.csv`. The local validator does not enforce this beyond requiring `.csv`, but the portal may expect the registered filename.

2. Scores are raw RRF values, not normalized 0-1 confidence-style scores. This is valid because the spec only requires a float that is non-increasing, but the small range may look unusual in manual review.

3. Reasoning is mostly template-generated. It is fact-grounded for basic title and experience checks, but Stage 4 manual review may penalize overly similar explanations if sampled rows feel repetitive.

4. Hidden scoring quality cannot be confirmed locally. Final correctness depends on Redrob's hidden relevance labels for NDCG@10, NDCG@50, MAP, and P@10.

## Conclusion

The output is correct for local submission validation and reproducibility. No format, row-count, rank, duplicate-ID, score-ordering, dataset-membership, or detected-honeypot issues were found.

The main remaining risks are not generation failures; they are submission-process and evaluation risks: rename the CSV to the registered participant ID if required, and consider whether the low raw RRF score scale and templated reasoning style are acceptable for manual review.
