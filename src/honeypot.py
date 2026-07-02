"""
Honeypot detection module for filtering out synthetic traps and impossible candidate profiles.
"""

from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def detect_honeypot(candidate):
    """
    Evaluates candidate profile for synthetic anomalies/honeypots.
    Returns:
        flags (list of str): List of identified anomaly names, empty if clean.
    """
    flags = []
    skills = candidate.get("skills", [])
    profile = candidate.get("profile", {})
    career_history = candidate.get("career_history", [])
    
    # Check 1: Expert proficiency with 0 months duration
    for s in skills:
        if s.get("proficiency") == "expert" and s.get("duration_months", -1) == 0:
            flags.append(f"expert_with_0mo: {s.get('name')}")
            
    # Check 2: Multiple advanced/expert skills with 0 endorsements
    expert_no_endorse = sum(
        1 for s in skills 
        if s.get("proficiency") in ["expert", "advanced"] and s.get("endorsements", -1) == 0
    )
    if expert_no_endorse >= 3:
        flags.append(f"expert_no_endorse_count_{expert_no_endorse}")
        
    # Check 3: Implausible YoE vs career history dates
    yoe = profile.get("years_of_experience", 0)
    if career_history:
        # Find earliest start date
        earliest_start_str = None
        for job in career_history:
            start_date_str = job.get("start_date")
            if start_date_str:
                if earliest_start_str is None or start_date_str < earliest_start_str:
                    earliest_start_str = start_date_str
        
        if earliest_start_str:
            try:
                earliest_date = datetime.strptime(earliest_start_str, "%Y-%m-%d")
                # Using challenge standard current date cutoff (mid 2026)
                current_date = datetime(2026, 6, 1)
                actual_years = (current_date - earliest_date).days / 365.25
                # If experience is claimed to be significantly higher than calendar span of career
                if abs(yoe - actual_years) > 5.0:
                    flags.append(f"yoe_span_mismatch_claimed_{yoe:.1f}_actual_{actual_years:.1f}")
            except Exception:
                pass
                
    return flags
