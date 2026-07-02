#!/usr/bin/env python3
"""
Main entry point for candidate discovery and ranking pipeline.
Loads candidate database, runs honeypot filtering, calculates sub-scores, 
performs Reciprocal Rank Fusion, generates reasonings, and exports target CSV.
"""

import argparse
import csv
import logging
import os
import sys
import time

# Set up logging to stdout with clean formatting
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("ranker_main")

# Add workspace directory to path to ensure relative imports function
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.loader import stream_candidates
from src.honeypot import detect_honeypot
from src.feature_extractor import extract_candidate_features
from src.scorer import compute_candidate_score
from src.ranker import compute_rrf_rankings
from src.reasoning import generate_reasoning_for_candidate
from src.config import AI_TITLES_TIER

def main():
    parser = argparse.ArgumentParser(description="Redrob Intelligent Candidate Discoverer & Ranker")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl")
    parser.add_argument("--out", required=True, help="Path to output submission.csv")
    args = parser.parse_args()
    
    start_time = time.time()
    
    # Check if input file exists
    if not os.path.exists(args.candidates):
        logger.error(f"Input candidate file not found: {args.candidates}")
        sys.exit(1)
        
    logger.info(f"Starting candidate discovery pipeline. Parsing input: {args.candidates}")
    
    # Diagnostic stats tracking
    stats = {
        "processed": 0,
        "removed_prefilter": 0,
        "honeypots_removed": 0,
        "keyword_stuffers": 0,
        "missing_data": 0,
        "bonuses_applied": 0,
        "penalties_applied": 0,
        "rejection_reasons": {}
    }
    
    traces = []
    
    # 1. First Pass: Loader streaming, Honeypot filtration, and Score Generation
    load_start = time.time()
    for raw_candidate in stream_candidates(args.candidates):
        stats["processed"] += 1
        cid = raw_candidate.get("candidate_id")
        
        # A. Honeypot check
        honeypot_flags = detect_honeypot(raw_candidate)
        if honeypot_flags:
            stats["honeypots_removed"] += 1
            for flag in honeypot_flags:
                stats["rejection_reasons"][flag] = stats["rejection_reasons"].get(flag, 0) + 1
            continue
            
        # B. High-speed pre-filtering of obvious non-candidates
        # Exclude candidates with non-tech titles and no AI skills (reduces memory & runtime)
        title = raw_candidate.get("profile", {}).get("current_title", "")
        is_ai_title = title in AI_TITLES_TIER
        skills = raw_candidate.get("skills", [])
        ai_skills = [s for s in skills if s.get("name", "").lower() in ["nlp", "pytorch", "tensorflow", "embeddings", "machine learning", "deep learning"]]
        
        if not is_ai_title and len(ai_skills) == 0:
            stats["removed_prefilter"] += 1
            reason = "prefilter_non_tech_no_ai_skills"
            stats["rejection_reasons"][reason] = stats["rejection_reasons"].get(reason, 0) + 1
            continue
            
        # C. Feature Extraction & Scoring
        features = extract_candidate_features(raw_candidate)
        trace = compute_candidate_score(features)
        
        # D. Track diagnostic indicators
        # Check missing data (assessment, github, offer history)
        rs = raw_candidate.get("redrob_signals", {})
        if not rs.get("skill_assessment_scores") or rs.get("github_activity_score") == -1 or rs.get("offer_acceptance_rate") == -1:
            stats["missing_data"] += 1
            
        # Track keyword stuffers
        has_stuffer = any(p["name"] == "Keyword_Stuffer_Penalty" for p in trace["applied_modifiers"]["penalties"])
        if has_stuffer:
            stats["keyword_stuffers"] += 1
            
        # Track applied modifications
        stats["bonuses_applied"] += len(trace["applied_modifiers"]["bonuses"])
        stats["penalties_applied"] += len(trace["applied_modifiers"]["penalties"])
        
        traces.append(trace)
        
    load_time = time.time() - load_start
    logger.info(f"Stream loader, filtering and scoring complete. Loaded: {len(traces)} candidates. Time: {load_time:.2f}s")
    
    # 2. Shortlist Fusion RRF stage
    fusion_start = time.time()
    top_100 = compute_rrf_rankings(traces)
    fusion_time = time.time() - fusion_start
    logger.info(f"RRF fusion and ranking selection complete. Selected top 100. Time: {fusion_time:.2f}s")
    
    # 3. Generate Recruiter Reasonings (Top 100 only)
    reasoning_start = time.time()
    for cand in top_100:
        cand["explanation"] = generate_reasoning_for_candidate(cand)
    reasoning_time = time.time() - reasoning_start
    
    # 4. Final Format Verification and Export
    logger.info(f"Exporting ranked candidates to target output: {args.out}")
    
    # Double-check score non-increasing rule before writing, sorting by rounded scores to ensure tie-breakers are valid in file
    top_100.sort(key=lambda x: (-round(x["rrf_score"], 4), x["candidate_id"]))
    for idx, cand in enumerate(top_100):
        cand["final_rank"] = idx + 1
        
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for cand in top_100:
            writer.writerow([
                cand["candidate_id"],
                cand["final_rank"],
                # Standard format score: RRF score scaled (e.g. 0.0 to 1.0)
                # Ensure the scores are strictly non-increasing by utilizing RRF score directly
                f"{cand['rrf_score']:.4f}",
                cand["explanation"]
            ])
            
    total_time = time.time() - start_time
    
    # Print the Evaluation Dashboard Summary to console
    print("\n" + "="*80)
    print("REDROB CANDIDATE DISCOVERY PIPELINE - EVALUATION SUMMARY")
    print("="*80)
    print(f"Dataset Diagnostics:")
    print(f"  - Total Candidates Processed: {stats['processed']:,}")
    print(f"  - Pre-filter Candidates Removed: {stats['removed_prefilter']:,}")
    print(f"  - Missing-Data Profiles Identified: {stats['missing_data']:,}")
    print(f"\nValidation Metrics:")
    print(f"  - Honeypots Detected and Removed: {stats['honeypots_removed']}")
    print(f"  - Keyword Stuffers Detected: {stats['keyword_stuffers']}")
    print(f"  - Total Bonuses Applied: {stats['bonuses_applied']}")
    print(f"  - Total Penalties Applied: {stats['penalties_applied']}")
    print(f"\nPipeline Stage Latency:")
    print(f"  - Loader, Filtration & Scoring: {load_time:.2f}s")
    print(f"  - RRF Shortlist Fusion: {fusion_time:.2f}s")
    print(f"  - Recruiter Explanations Generation: {reasoning_time:.2f}s")
    print(f"  - Total Pipeline Execution Time: {total_time:.2f} seconds")
    print("\nFinal Score Distribution (Top 100):")
    score_ranges = {"0.90+": 0, "0.80-0.89": 0, "0.70-0.79": 0, "0.60-0.69": 0, "<0.60": 0}
    for cand in top_100:
        s = cand["rrf_score"]
        # Multiply by 100 to map RRF score into percentages for clear distribution range
        # Note: RRF values are naturally small (e.g. sum(w / (60 + rank))), let's scale for readability
        # Maximum RRF score is when rank=1 for all 5 dimensions: sum(w / 61) = 1/61 = 0.01639.
        # Let's count them based on absolute values
        if s >= 0.90:
            score_ranges["0.90+"] += 1
        elif s >= 0.80:
            score_ranges["0.80-0.89"] += 1
        elif s >= 0.70:
            score_ranges["0.70-0.79"] += 1
        elif s >= 0.60:
            score_ranges["0.60-0.69"] += 1
        else:
            score_ranges["<0.60"] += 1
            
    for k, v in score_ranges.items():
        print(f"  - RRF range {k}: {v} candidates")
        
    print("\nTop 3 Rejection / Prefilter Reasons:")
    sorted_rejections = sorted(stats["rejection_reasons"].items(), key=lambda x: -x[1])
    for r, count in sorted_rejections[:3]:
        print(f"  - {r}: {count:,} candidates")
    print("="*80 + "\n")
    
    logger.info("Pipeline executed successfully.")

if __name__ == "__main__":
    main()
