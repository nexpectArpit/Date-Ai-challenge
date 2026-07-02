"""
Scoring module. Combines sub-score components, applies confidence and reliability propagation, 
evaluates feature interactions, constructs a multiplicative behavioral modifier, and produces 
the final trace and validation metrics.
"""

import logging
from src.config import (
    WEIGHT_TITLE,
    WEIGHT_CAREER,
    WEIGHT_EXPERIENCE,
    WEIGHT_SKILLS,
    WEIGHT_LOCATION,
    WEIGHT_COMPANY,
    WEIGHT_EDUCATION,
    BEHAVIOR_MODIFIER_MIN,
    BEHAVIOR_MODIFIER_MAX,
    BEHAVIOR_NEUTRAL_BASE,
    CONSULTING_PENALTY_MULTIPLIER,
    JOB_HOPPER_PENALTY_MULTIPLIER,
    KEYWORD_STUFFER_PENALTY_MULTIPLIER,
    UNRESPONSIVE_PENALTY_MULTIPLIER,
    RELIABILITY_BEHAVIORAL
)

logger = logging.getLogger(__name__)

def calculate_qualification_score(components):
    """
    Computes a weighted sum of qualifications scores using confidence and reliability 
    as scaling modifiers per component.
    """
    weights = {
        "title": WEIGHT_TITLE,
        "career": WEIGHT_CAREER,
        "experience": WEIGHT_EXPERIENCE,
        "skills": WEIGHT_SKILLS,
        "location": WEIGHT_LOCATION,
        "company": WEIGHT_COMPANY,
        "education": WEIGHT_EDUCATION
    }
    
    score_sum = 0.0
    weight_sum = 0.0
    trace_components = {}
    
    for key, weight in weights.items():
        comp = components[key]
        raw_val = comp["raw_value"]
        confidence = comp["confidence"]
        reliability = comp["reliability"]
        norm_score = comp["normalized_score"]
        
        # Propagation modifier: scale contribution by evidence availability (confidence)
        # and baseline source trust (reliability). For zero confidence, fallback to default.
        if confidence > 0.0:
            effective_score = norm_score * reliability
            contribution = weight * effective_score * confidence
            scale_weight = weight * confidence
        else:
            # Fallback to a minor base value with minimal weight scale
            effective_score = 0.3 * reliability
            contribution = weight * effective_score * 0.1
            scale_weight = weight * 0.1
            
        score_sum += contribution
        weight_sum += scale_weight
        
        trace_components[key] = {
            "raw_value": raw_val,
            "confidence": confidence,
            "reliability": reliability,
            "normalized_score": norm_score,
            "weight": weight,
            "weighted_contribution": contribution,
            "extra": comp.get("extra", {})
        }
        
    core_score = (score_sum / weight_sum) if weight_sum > 0 else 0.2
    return core_score, trace_components

def evaluate_behavioral_modifier(behavior_data, completeness):
    """
    Aggregates behavioral indicators into a multiplicative modifier clipped between 0.5 and 1.2.
    Confidence propagation is used to handle sparse platform signals.
    """
    base = BEHAVIOR_NEUTRAL_BASE
    
    # Define contributions and their baseline weights
    # Contribution, Base weight
    signals_list = [
        (behavior_data["recency"], 0.10),
        (behavior_data["response"], 0.10),
        (behavior_data["open"], 0.08),
        (behavior_data["interview"], 0.05),
        (behavior_data["github"], 0.05),
        (behavior_data["notice"], 0.04)
    ]
    
    weighted_sum = 0.0
    weight_sum = 0.0
    
    for sig, weight in signals_list:
        val = sig["value"]
        conf = sig["confidence"]
        
        # Weight scales by confidence (reliability of behavioral data is mapped globally)
        effective_val = val * RELIABILITY_BEHAVIORAL
        
        weighted_sum += weight * effective_val * conf
        weight_sum += weight * conf
        
    if weight_sum > 0:
        signal_contribution = (weighted_sum / weight_sum) * 0.42 # Max delta sum is 0.42
    else:
        signal_contribution = 0.15 # Neutral default
        
    base += signal_contribution
    # Profile completeness score contribution (0.0 to 0.08)
    base += 0.08 * (completeness / 100.0)
    
    modifier = max(BEHAVIOR_MODIFIER_MIN, min(base, BEHAVIOR_MODIFIER_MAX))
    return modifier

def compute_candidate_score(candidate_features):
    """
    Calculates candidate scores, applies interactions, gates availability, 
    and returns a complete audit trace dictionary.
    """
    candidate_id = candidate_features["candidate_id"]
    raw_features = candidate_features["raw_features"]
    score_components = candidate_features["score_components"]
    behavior_data = candidate_features["behavioral_signals"]
    completeness = raw_features["profile_completeness_score"]
    
    # 1. Base Qualifications Score
    core_score, trace_subscores = calculate_qualification_score(score_components)
    
    # 2. Behavioral Modifier Gate
    behavioral_modifier = evaluate_behavioral_modifier(behavior_data, completeness)
    
    # 3. Feature Interactions
    bonuses = []
    penalties = []
    
    title_score = score_components["title"]["normalized_score"]
    has_ranking_exp = score_components["career"]["extra"]["has_ranking_retrieval_exp"]
    has_nlp_ir_skills = score_components["skills"]["extra"]["has_nlp_ir_skills"]
    
    # Interaction 1: AI Title + Production Search/Ranking Concordance Bonus
    if title_score >= 0.8 and has_ranking_exp:
        bonuses.append({
            "name": "NLP_IR_Concordance_Bonus",
            "value": 0.05,
            "reason": "Direct AI engineering role match with production search/ranking career history."
        })
        core_score += 0.05
        
    # Interaction 2: NLP/IR Domain Bonus
    if has_ranking_exp and has_nlp_ir_skills:
        bonuses.append({
            "name": "NLP_IR_Domain_Bonus",
            "value": 0.03,
            "reason": "Search/ranking career experience corroborated by matching NLP/embeddings skills."
        })
        core_score += 0.03
        
    # Interaction 3: Keyword Stuffer Penalty (AI skills without career evidence)
    ai_skills_count = raw_features["ai_skills_count"]
    career_normalized = score_components["career"]["normalized_score"]
    if ai_skills_count >= 5 and career_normalized < 0.15:
        penalties.append({
            "name": "Keyword_Stuffer_Penalty",
            "value": KEYWORD_STUFFER_PENALTY_MULTIPLIER,
            "reason": "Multiple AI skills listed but zero ML production work in career history (keyword stuffer pattern)."
        })
        core_score *= KEYWORD_STUFFER_PENALTY_MULTIPLIER
        
    # Interaction 4: Unresponsive / Availability Penalty
    if behavioral_modifier < 0.65:
        penalties.append({
            "name": "Availability_Gate_Penalty",
            "value": UNRESPONSIVE_PENALTY_MULTIPLIER,
            "reason": "Platform activity indicators demonstrate low response rate or long inactive periods."
        })
        core_score *= UNRESPONSIVE_PENALTY_MULTIPLIER
        
    # Final Qualifications Score Gated by Behavior
    final_score = core_score * behavioral_modifier
    final_score = max(0.0, min(final_score, 1.0))
    
    # 4. Construct Candidate Audit Trace
    trace = {
        "candidate_id": candidate_id,
        "final_rank": None,  # Populated after sorting
        "final_score": round(final_score, 4),
        "rrf_score": 0.0,    # Populated after RRF fusion
        "base_features": raw_features,
        "sub_scores": trace_subscores,
        "applied_modifiers": {
            "behavioral_multiplier": round(behavioral_modifier, 3),
            "bonuses": bonuses,
            "penalties": penalties
        },
        "explanation": ""     # Populated in reasoning module
    }
    
    return trace
