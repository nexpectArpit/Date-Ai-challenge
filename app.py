import streamlit as st
import json
import io
import csv
from datetime import datetime
from src.loader import stream_candidates
from src.honeypot import detect_honeypot
from src.feature_extractor import extract_candidate_features
from src.scorer import compute_candidate_score
from src.ranker import compute_rrf_rankings
from src.reasoning import generate_reasoning_for_candidate

# Set page configuration with premium styling
st.set_page_config(
    page_title="Redrob Intelligent Candidate Discoverer & Ranker",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Dark theme visual styling injection
st.markdown("""
<style>
    .reportview-container {
        background: #0e1117;
        color: #fafafa;
    }
    h1 {
        color: #FF4B4B;
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
    }
    h2, h3 {
        font-family: 'Outfit', sans-serif;
    }
    .stButton>button {
        color: white;
        background-color: #FF4B4B;
        border-radius: 8px;
        border: none;
        padding: 10px 24px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #FF3333;
        box-shadow: 0 4px 12px rgba(255, 75, 75, 0.4);
    }
    .card {
        padding: 20px;
        border-radius: 10px;
        background-color: #1e293b;
        margin-bottom: 16px;
        border: 1px solid #334155;
    }
</style>
""", unsafe_allow_html=True)

st.title("🎯 Redrob Intelligent Candidate Discoverer & Ranker")
st.subheader("Founding Team ML/AI Recruitment & Match Optimization Sandbox")

st.markdown("""
This sandbox allows you to run our rule-based Reciprocal Rank Fusion (RRF) candidate discovery model on candidate profile records.
Upload a sample candidate profile dataset in `.jsonl` format below to evaluate candidates.
""")

col1, col2 = st.columns([2, 1])

with col1:
    st.markdown("### 📤 Upload Candidate Pool")
    uploaded_file = st.file_uploader("Upload candidates.jsonl file", type=["jsonl"])

with col2:
    st.markdown("### ⚙️ Sandbox Constraints")
    st.info("""
    - **Dataset Limit:** Ideal for ≤ 1,000 candidates.
    - **Model Stack:** Rule-Based Scorer, Trust Metrics & Reciprocal Rank Fusion (RRF).
    - **Honeypot Filter:** 100% automated trap filtering activated.
    """)

if uploaded_file is not None:
    # Read the lines from the uploaded file
    file_contents = uploaded_file.getvalue().decode("utf-8")
    lines = [line.strip() for line in file_contents.split("\n") if line.strip()]
    
    st.success(f"Successfully loaded file. Detected {len(lines)} records to process.")
    
    if st.button("🚀 Process & Rank Candidates"):
        with st.spinner("Processing candidate features and running RRF fusion..."):
            
            traces = []
            honeypots_count = 0
            prefiltered_count = 0
            stuffer_count = 0
            
            # Match the logic in rank.py
            from src.config import AI_TITLES_TIER
            
            for line_idx, line in enumerate(lines):
                try:
                    raw_candidate = json.loads(line)
                except Exception as e:
                    continue
                    
                # 1. Honeypot check
                honeypot_flags = detect_honeypot(raw_candidate)
                if honeypot_flags:
                    honeypots_count += 1
                    continue
                    
                # 2. Pre-filter checks
                title = raw_candidate.get("profile", {}).get("current_title", "")
                is_ai_title = title in AI_TITLES_TIER
                skills = raw_candidate.get("skills", [])
                ai_skills = [s for s in skills if s.get("name", "").lower() in ["nlp", "pytorch", "tensorflow", "embeddings", "machine learning", "deep learning"]]
                
                if not is_ai_title and len(ai_skills) == 0:
                    prefiltered_count += 1
                    continue
                    
                # 3. Extract & score
                features = extract_candidate_features(raw_candidate)
                trace = compute_candidate_score(features)
                
                # Check stuffer pattern
                has_stuffer = any(p["name"] == "Keyword_Stuffer_Penalty" for p in trace["applied_modifiers"]["penalties"])
                if has_stuffer:
                    stuffer_count += 1
                    
                traces.append(trace)
                
            # Run ranker fusion
            if len(traces) > 0:
                top_ranked = compute_rrf_rankings(traces)
                
                # Generate reasonings
                for cand in top_ranked:
                    cand["explanation"] = generate_reasoning_for_candidate(cand)
                    
                # Ensure sort sequence
                top_ranked.sort(key=lambda x: (-round(x["rrf_score"], 4), x["candidate_id"]))
                for idx, cand in enumerate(top_ranked):
                    cand["final_rank"] = idx + 1
                    
                st.markdown("---")
                st.markdown("### 🏆 Top Ranked Candidates (Top 100)")
                
                # Format candidate details table
                results_table = []
                for cand in top_ranked:
                    results_table.append({
                        "Rank": cand["final_rank"],
                        "Candidate ID": cand["candidate_id"],
                        "Score": f"{cand['rrf_score']:.4f}",
                        "Current Title": cand["base_features"]["current_title"],
                        "Years of Exp": f"{cand['base_features']['years_of_experience']:.1f}",
                        "Recruiter Justification": cand["explanation"]
                    })
                    
                st.table(results_table[:10]) # Display top 10 on UI
                
                # Export Full Results to CSV
                csv_buffer = io.StringIO()
                csv_writer = csv.writer(csv_buffer)
                csv_writer.writerow(["candidate_id", "rank", "score", "reasoning"])
                for cand in top_ranked:
                    csv_writer.writerow([
                        cand["candidate_id"],
                        cand["final_rank"],
                        f"{cand['rrf_score']:.4f}",
                        cand["explanation"]
                    ])
                    
                st.markdown("### 📥 Download Results")
                st.download_button(
                    label="Download Full submission.csv",
                    data=csv_buffer.getvalue(),
                    file_name="submission.csv",
                    mime="text/csv"
                )
                
                # Display metrics side-by-side
                st.markdown("### 📊 Execution Metrics")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Candidates Ranked", len(top_ranked))
                m2.metric("Honeypots Removed", honeypots_count)
                m3.metric("Pre-filters Removed", prefiltered_count)
                m4.metric("Keyword Stuffers Caught", stuffer_count)
                
            else:
                st.error("No valid matching candidates found after filtering.")
