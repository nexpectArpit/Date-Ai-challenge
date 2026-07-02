"""
Ranker module. Implements deterministic sorting and Reciprocal Rank Fusion (RRF) 
on a candidates shortlist to produce the final top-100 ranked set.
"""

from src.config import RRF_SMOOTHING_K, TOP_K_CANDIDATES, SHORTLIST_LIMIT
import logging

logger = logging.getLogger(__name__)

def compute_rrf_rankings(candidate_traces):
    """
    Applies Reciprocal Rank Fusion (RRF) across five key scoring dimensions:
    - Current Title Score
    - Career Description Score
    - Skills Score
    - Experience Score
    - Final Score (Core qualification score modified by behavioral signals)
    
    The fusion is performed on a candidate shortlist to ensure scale-invariant ranking.
    """
    # 1. Shortlist candidates based on preliminary final_score
    # Primary sort: final_score DESC, secondary: candidate_id ASC
    sorted_by_score = sorted(
        candidate_traces, 
        key=lambda x: (-x["final_score"], x["candidate_id"])
    )
    
    # Slice the top candidates for high-resolution RRF fusion
    shortlist = sorted_by_score[:SHORTLIST_LIMIT]
    
    # 2. Generate independent rank positions on the shortlist
    # We sort the shortlist by each dimension and build map of candidate_id -> rank (1-indexed)
    dimensions = {
        "title": lambda x: x["sub_scores"]["title"]["normalized_score"],
        "career": lambda x: x["sub_scores"]["career"]["normalized_score"],
        "skills": lambda x: x["sub_scores"]["skills"]["normalized_score"],
        "experience": lambda x: x["sub_scores"]["experience"]["normalized_score"],
        "final_score": lambda x: x["final_score"]
    }
    
    # Weights for each RRF dimension (summing to 1.0)
    rrf_weights = {
        "title": 0.25,
        "career": 0.30,
        "skills": 0.15,
        "experience": 0.15,
        "final_score": 0.15
    }
    
    rank_maps = {}
    for dim_name, score_fn in dimensions.items():
        # Sort shortlist by score DESC, then candidate_id ASC
        sorted_dim = sorted(
            shortlist, 
            key=lambda x: (-score_fn(x), x["candidate_id"])
        )
        # Store ranks
        rank_maps[dim_name] = {cand["candidate_id"]: idx + 1 for idx, cand in enumerate(sorted_dim)}
        
    # 3. Compute fused RRF scores
    k = RRF_SMOOTHING_K
    for cand in shortlist:
        cid = cand["candidate_id"]
        rrf_sum = 0.0
        
        for dim_name, rank_map in rank_maps.items():
            rank = rank_map.get(cid, len(shortlist) + 1)
            weight = rrf_weights[dim_name]
            rrf_sum += weight / (k + rank)
            
        cand["rrf_score"] = round(rrf_sum * 61.0, 6)
        
    # 4. Final sort: sort by RRF score DESC, then candidate_id ASC
    fused_sorted = sorted(
        shortlist, 
        key=lambda x: (-x["rrf_score"], x["candidate_id"])
    )
    
    # Select final top 100
    top_100 = fused_sorted[:TOP_K_CANDIDATES]
    
    # Populate final ranks (1-indexed)
    for idx, cand in enumerate(top_100):
        cand["final_rank"] = idx + 1
        
    return top_100
