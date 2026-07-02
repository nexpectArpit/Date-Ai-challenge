"""
Feature extraction module. Converts a raw candidate profile dictionary into a 
structured schema of numeric features, trust indicators, confidence scores, and reliability values.
"""

from datetime import datetime
import logging
from src.config import (
    AI_TITLES_TIER,
    CAREER_ARCHETYPE_SCORES,
    JD_REQUIRED_SKILLS_LOWER,
    CONSULTING_FIRMS,
    PREFERRED_CITIES,
    PREFERRED_COUNTRY,
    RELIABILITY_UNVERIFIED_SKILL,
    RELIABILITY_VERIFIED_SKILL,
    RELIABILITY_ASSESSMENT,
    RELIABILITY_JOB_TITLE,
    RELIABILITY_CAREER_DESC,
    RELIABILITY_GITHUB,
    RELIABILITY_BEHAVIORAL
)

logger = logging.getLogger(__name__)

def parse_date(date_str):
    """Parses date string cleanly, returns None on format error or null."""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except Exception:
        return None

def extract_candidate_features(candidate):
    """
    Parses candidate profile and extracts structured features, confidence scores, 
    and reliability metrics.
    """
    profile = candidate.get("profile", {})
    career_history = candidate.get("career_history", [])
    skills = candidate.get("skills", [])
    education = candidate.get("education", [])
    signals = candidate.get("redrob_signals", {})
    
    # ---------------------------------------------------------
    # 1. Title Relevance Score & Title Progression
    # ---------------------------------------------------------
    current_title = profile.get("current_title", "").strip()
    title_score = AI_TITLES_TIER.get(current_title, 0.5) / 5.0
    title_reliability = RELIABILITY_JOB_TITLE
    title_confidence = 1.0 if current_title else 0.0
    
    # Title progression trajectory
    total_roles = len(career_history)
    ai_roles_count = 0
    progression_score = 1.0
    
    if total_roles > 0:
        for job in career_history:
            title = job.get("title", "")
            if title in AI_TITLES_TIER:
                ai_roles_count += 1
        
        ai_role_ratio = ai_roles_count / total_roles
        # If current title is a high AI title, check if it's the most senior role
        # We reward consistent or growing ratio, penalize if they switched out of AI
        if current_title in AI_TITLES_TIER:
            progression_score = min(ai_role_ratio * 1.2, 1.0)
        else:
            progression_score = ai_role_ratio * 0.5  # Heavy penalty for pivoting away from AI
            
    # ---------------------------------------------------------
    # 2. Career History Archetype Scoring (Recency Weighted + Sub-Template Granularity)
    # ---------------------------------------------------------
    career_score = 0.0
    career_confidence = 1.0 if career_history else 0.0
    career_reliability = RELIABILITY_CAREER_DESC
    has_ranking_retrieval_exp = False
    
    # Recency weights: most recent role is weighted 2x, second 1.5x, rest 1x
    recency_weights = [2.0, 1.5] + [1.0] * max(0, len(career_history) - 2)
    weighted_score_sum = 0.0
    weight_total = 0.0
    
    for idx, job in enumerate(career_history):
        desc = job.get("description", "").strip()
        job_title = job.get("title", "")
        
        # Determine base archetype score using prefix matching
        base_archetype_score = 0.02  # Default to generic non-tech template score
        matched_template = False
        
        for prefix, score in CAREER_ARCHETYPE_SCORES.items():
            if desc.startswith(prefix):
                base_archetype_score = score
                matched_template = True
                break
                
        # Sub-template granularity adjustment based on keyword details
        desc_lower = desc.lower()
        sub_adjust = 0.0
        
        # Check scale metrics
        if "10m+" in desc_lower or "50m+" in desc_lower or "scale" in desc_lower or "production" in desc_lower:
            sub_adjust += 0.05
        # Check explicit engineering details
        if "fine-tuned" in desc_lower or "lora" in desc_lower or "qlora" in desc_lower:
            sub_adjust += 0.03
        if "hybrid retrieval" in desc_lower or "dense retrieval" in desc_lower or "bge" in desc_lower:
            sub_adjust += 0.05
            
        role_score = min(base_archetype_score + sub_adjust, 1.0)
        
        # Track if candidate has direct search/ranking/recommendation production experience
        if any(kw in desc_lower for kw in ["ranking", "recommendation", "retrieval", "search experience", "semantic search"]):
            # Confirm that the title isn't a non-tech one (to avoid matching keyword stuffers)
            if job_title in AI_TITLES_TIER and AI_TITLES_TIER[job_title] >= 3.0:
                has_ranking_retrieval_exp = True
                
        weight = recency_weights[idx]
        weighted_score_sum += role_score * weight
        weight_total += weight
        
    if weight_total > 0:
        career_score = weighted_score_sum / weight_total
    else:
        career_score = 0.02
        
    # ---------------------------------------------------------
    # 3. Experience Fit Score
    # ---------------------------------------------------------
    yoe = profile.get("years_of_experience", 0.0)
    exp_confidence = 1.0 if yoe > 0.0 else 0.0
    exp_reliability = 0.95
    
    # Scoring targets the 5-9 year optimal range, supports 4 years or senior profiles
    if 5.0 <= yoe <= 9.0:
        exp_score = 1.0
    elif 4.0 <= yoe < 5.0:
        exp_score = 0.85
    elif 9.0 < yoe <= 12.0:
        exp_score = 0.80
    elif 3.0 <= yoe < 4.0:
        exp_score = 0.60
    elif 12.0 < yoe <= 15.0:
        exp_score = 0.50
    else:
        exp_score = 0.20
        
    # ---------------------------------------------------------
    # 4. Skill Trust & Verified Skill Scoring
    # ---------------------------------------------------------
    skill_category_scores = {}
    skill_categories_present = set()
    total_skill_confidence = 0.0
    
    # Lowercase skill names in profile for mapping
    profile_skills_lower = {s.get("name", "").lower(): s for s in skills if s.get("name")}
    assessment_scores = signals.get("skill_assessment_scores", {})
    assessment_scores_lower = {k.lower(): v for k, v in assessment_scores.items()}
    
    for category, synonyms in JD_REQUIRED_SKILLS_LOWER.items():
        max_trust = 0.0
        best_skill_confidence = 0.0
        
        for syn in synonyms:
            if syn in profile_skills_lower:
                s = profile_skills_lower[syn]
                proficiency = s.get("proficiency", "beginner")
                endorsements = s.get("endorsements", 0)
                duration = s.get("duration_months", 0)
                
                # Convert proficiency to numeric scale
                prof_val = {"beginner": 0.25, "intermediate": 0.5, "advanced": 0.75, "expert": 1.0}.get(proficiency, 0.25)
                
                # Check for platform assessment score validation
                has_assessment = syn in assessment_scores_lower
                assessment_score = assessment_scores_lower[syn] if has_assessment else 0.0
                
                # Reliability and trust formulas
                reliability = RELIABILITY_UNVERIFIED_SKILL
                if has_assessment:
                    reliability = RELIABILITY_ASSESSMENT
                elif endorsements > 10 and duration > 24:
                    reliability = RELIABILITY_VERIFIED_SKILL
                    
                # Trust score
                trust = (
                    0.3 * prof_val
                    + 0.2 * min(endorsements / 30.0, 1.0)
                    + 0.3 * min(duration / 48.0, 1.0)
                    + (0.2 * (assessment_score / 100.0) if has_assessment else 0.0)
                )
                trust_verified = trust * reliability
                
                if trust_verified > max_trust:
                    max_trust = trust_verified
                    # Confidence is 1.0 if verified or has endorsements, otherwise low
                    best_skill_confidence = 1.0 if (has_assessment or endorsements > 5) else 0.5
                    
        skill_category_scores[category] = max_trust
        if max_trust > 0:
            skill_categories_present.add(category)
        total_skill_confidence += best_skill_confidence
        
    skill_confidence = total_skill_confidence / len(JD_REQUIRED_SKILLS_LOWER)
    
    # Calculate overall weighted skill match score
    # Primary weight on retrieval and NLP skills
    skill_trust_score = (
        0.25 * skill_category_scores.get("embeddings", 0.0)
        + 0.20 * skill_category_scores.get("nlp", 0.0)
        + 0.15 * skill_category_scores.get("ml_frameworks", 0.0)
        + 0.15 * skill_category_scores.get("llm", 0.0)
        + 0.10 * skill_category_scores.get("python", 0.0)
        + 0.05 * skill_category_scores.get("ml_ops", 0.0)
        + 0.10 * skill_category_scores.get("data", 0.0)
    )
    
    has_nlp_ir_skills = (
        skill_category_scores.get("embeddings", 0.0) > 0.3 or 
        skill_category_scores.get("nlp", 0.0) > 0.3
    )
    
    # ---------------------------------------------------------
    # 5. Location & Country Alignment
    # ---------------------------------------------------------
    location = profile.get("location", "").lower().strip()
    country = profile.get("country", "").lower().strip()
    willing_to_relocate = signals.get("willing_to_relocate", False)
    
    location_confidence = 1.0 if location else 0.0
    location_reliability = 0.90
    
    if country == PREFERRED_COUNTRY:
        # Check if in a preferred Indian city
        is_preferred_city = any(city in location for city in PREFERRED_CITIES)
        if is_preferred_city:
            location_score = 1.0
        elif willing_to_relocate:
            location_score = 0.85
        else:
            location_score = 0.70
    else:
        # Outside India
        if willing_to_relocate:
            location_score = 0.40  # Low score due to visa constraints
        else:
            location_score = 0.20
            
    # ---------------------------------------------------------
    # 6. Company & Career Quality (Job-Hopping & Consulting Checks)
    # ---------------------------------------------------------
    company_confidence = 1.0 if career_history else 0.0
    company_reliability = 0.95
    company_score = 1.0
    
    if career_history:
        # Check if the entire career has been in consulting
        is_consulting_only = all(
            any(firm in job.get("company", "").lower() for firm in CONSULTING_FIRMS)
            for job in career_history
        )
        # Check if there is at least one product company role
        has_product_exp = any(
            not any(firm in job.get("company", "").lower() for firm in CONSULTING_FIRMS)
            for job in career_history
        )
        
        tenures = [job.get("duration_months", 0) for job in career_history if job.get("duration_months")]
        avg_tenure = sum(tenures) / len(tenures) if tenures else 24.0
        min_tenure = min(tenures) if tenures else 24.0
        is_job_hopper = min_tenure <= 18 and len(career_history) >= 3
        
        if is_consulting_only:
            company_score *= 0.2
        if is_job_hopper:
            company_score *= 0.5
        if avg_tenure < 24.0:
            company_score *= 0.7
            
        # Add bonus for tier-1 product companies
        product_giants = {"google", "apple", "flipkart", "swiggy", "razorpay", "upgrad", "freshworks", "zoho"}
        has_giant = any(
            any(giant in job.get("company", "").lower() for giant in product_giants)
            for job in career_history
        )
        if has_giant:
            company_score = min(company_score * 1.3, 1.0)
    else:
        is_consulting_only = False
        is_job_hopper = False
        
    # ---------------------------------------------------------
    # 7. Education Tier & Relevancy
    # ---------------------------------------------------------
    edu_confidence = 1.0 if education else 0.0
    edu_reliability = 0.90
    
    if education:
        best_tier_num = 4
        relevant_field = False
        
        for edu in education:
            tier_str = edu.get("tier", "tier_4")
            # Map tier string to a number (smaller is better)
            tier_val = {"tier_1": 1, "tier_2": 2, "tier_3": 3, "tier_4": 4, "unknown": 4}.get(tier_str, 4)
            if tier_val < best_tier_num:
                best_tier_num = tier_val
                
            field = edu.get("field_of_study", "").lower()
            if any(f in field for f in ["computer science", "machine learning", "ai", "artificial intelligence", "data science", "statistics", "mathematics", "information technology"]):
                relevant_field = True
                
        tier_base_score = {1: 1.0, 2: 0.8, 3: 0.5, 4: 0.3}.get(best_tier_num, 0.3)
        edu_score = tier_base_score * (1.0 if relevant_field else 0.6)
    else:
        edu_score = 0.3
        
    # ---------------------------------------------------------
    # 8. Behavioral Signals (Engagement Modifier Components)
    # ---------------------------------------------------------
    last_active_str = signals.get("last_active_date")
    last_active_date = parse_date(last_active_str)
    
    if last_active_date:
        # Standardize current date cutoff to match dataset timeline (mid 2026)
        current_date = datetime(2026, 6, 1)
        days_since_active = (current_date - last_active_date).days
        recency_score = max(0.0, 1.0 - (days_since_active / 365.0))
        active_confidence = 1.0
    else:
        days_since_active = 365
        recency_score = 0.3
        active_confidence = 0.0
        
    response_rate = signals.get("recruiter_response_rate", 0.0)
    response_confidence = 1.0 if "recruiter_response_rate" in signals else 0.0
    
    open_to_work = signals.get("open_to_work_flag", False)
    open_confidence = 1.0 if "open_to_work_flag" in signals else 0.0
    
    interview_rate = signals.get("interview_completion_rate", 0.0)
    interview_confidence = 1.0 if "interview_completion_rate" in signals else 0.0
    
    github_score = signals.get("github_activity_score", -1.0)
    github_confidence = 1.0 if github_score >= 0.0 else 0.0
    
    notice_days = signals.get("notice_period_days", 180)
    notice_confidence = 1.0 if "notice_period_days" in signals else 0.0
    
    # ---------------------------------------------------------
    # Return structured feature block
    # ---------------------------------------------------------
    return {
        "candidate_id": candidate.get("candidate_id"),
        "raw_features": {
            "years_of_experience": yoe,
            "current_title": current_title,
            "location": profile.get("location", ""),
            "country": profile.get("country", ""),
            "companies": [job.get("company", "") for job in career_history if job.get("company")],
            "recent_job_description": career_history[0].get("description", "") if career_history else "",
            "skills_count": len(skills),
            "ai_skills_count": sum(1 for s in skills if s.get("name", "").lower() in [syn for syns in JD_REQUIRED_SKILLS_LOWER.values() for syn in syns]),
            "github_activity": github_score,
            "response_rate": response_rate,
            "last_active_days": days_since_active,
            "open_to_work": open_to_work,
            "notice_period_days": notice_days,
            "interview_completion_rate": interview_rate,
            "profile_completeness_score": signals.get("profile_completeness_score", 100.0)
        },
        "score_components": {
            "title": {
                "raw_value": current_title,
                "confidence": title_confidence,
                "reliability": title_reliability,
                "normalized_score": title_score
            },
            "career": {
                "raw_value": len(career_history),
                "confidence": career_confidence,
                "reliability": career_reliability,
                "normalized_score": career_score,
                "extra": {
                    "has_ranking_retrieval_exp": has_ranking_retrieval_exp,
                    "progression_score": progression_score
                }
            },
            "experience": {
                "raw_value": yoe,
                "confidence": exp_confidence,
                "reliability": exp_reliability,
                "normalized_score": exp_score
            },
            "skills": {
                "raw_value": len(skills),
                "confidence": skill_confidence,
                "reliability": RELIABILITY_VERIFIED_SKILL,
                "normalized_score": skill_trust_score,
                "extra": {
                    "has_nlp_ir_skills": has_nlp_ir_skills
                }
            },
            "location": {
                "raw_value": profile.get("location", ""),
                "confidence": location_confidence,
                "reliability": location_reliability,
                "normalized_score": location_score
            },
            "company": {
                "raw_value": len(career_history),
                "confidence": company_confidence,
                "reliability": company_reliability,
                "normalized_score": company_score,
                "extra": {
                    "is_consulting_only": is_consulting_only,
                    "is_job_hopper": is_job_hopper
                }
            },
            "education": {
                "raw_value": len(education),
                "confidence": edu_confidence,
                "reliability": edu_reliability,
                "normalized_score": edu_score
            }
        },
        "behavioral_signals": {
            "recency": {"value": recency_score, "confidence": active_confidence},
            "response": {"value": response_rate, "confidence": response_confidence},
            "open": {"value": 1.0 if open_to_work else 0.0, "confidence": open_confidence},
            "interview": {"value": interview_rate, "confidence": interview_confidence},
            "github": {"value": max(0.0, github_score) / 100.0 if github_score >= 0.0 else 0.3, "confidence": github_confidence},
            "notice": {
                "value": 1.0 if notice_days <= 30 else 0.7 if notice_days <= 60 else 0.4 if notice_days <= 90 else 0.1,
                "confidence": notice_confidence
            }
        }
    }
