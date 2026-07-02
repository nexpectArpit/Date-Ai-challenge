"""
Configuration module for Redrob Candidate Discovery Ranker.
Contains all scoring weights, modifiers, limits, and rule thresholds.
"""

# ==============================================================================
# 1. RRF FUSION CONSTANTS
# ==============================================================================
RRF_SMOOTHING_K = 60          # Standard smoothing factor (Cormack et al. 2009)
TOP_K_CANDIDATES = 100        # Final output set size
SHORTLIST_LIMIT = 200         # Shortlist size for RRF fusion

# ==============================================================================
# 2. FEATURE WEIGHTS (CORE SCORING SUM = 1.0)
# ==============================================================================
WEIGHT_TITLE = 0.25           # Title relevance
WEIGHT_CAREER = 0.30          # Career history descriptions
WEIGHT_EXPERIENCE = 0.10      # Experience years
WEIGHT_SKILLS = 0.10          # Verified skills
WEIGHT_LOCATION = 0.05        # Location match
WEIGHT_COMPANY = 0.05         # Company/career quality
WEIGHT_EDUCATION = 0.05        # Education tier
WEIGHT_BEHAVIORAL = 0.10      # Behavioral engagement score

# ==============================================================================
# 3. BEHAVIORAL MODIFIER LIMITS (MULTIPLICATIVE COMPOSITE)
# ==============================================================================
BEHAVIOR_MODIFIER_MIN = 0.5   # Complete un-hireability penalty
BEHAVIOR_MODIFIER_MAX = 1.2   # Maximum engagement bonus
BEHAVIOR_NEUTRAL_BASE = 0.7   # Base starting value

# ==============================================================================
# 4. HARD FILTERS & PENALTIES
# ==============================================================================
CONSULTING_PENALTY_MULTIPLIER = 0.2
JOB_HOPPER_PENALTY_MULTIPLIER = 0.5
KEYWORD_STUFFER_PENALTY_MULTIPLIER = 0.8
UNRESPONSIVE_PENALTY_MULTIPLIER = 0.7

# List of consulting companies explicitly targetable (in lowercase)
CONSULTING_FIRMS = {
    "tcs", "tata consultancy services", "infosys", "wipro", 
    "accenture", "cognizant", "capgemini", "hcl", "tech mahindra"
}

# Preferred location mappings (in lowercase)
PREFERRED_CITIES = {"pune", "noida", "hyderabad", "mumbai", "delhi ncr", "bangalore"}
PREFERRED_COUNTRY = "india"

# ==============================================================================
# 5. TRUST & RELIABILITY DEFAULTS
# ==============================================================================
RELIABILITY_UNVERIFIED_SKILL = 0.20
RELIABILITY_VERIFIED_SKILL = 0.75
RELIABILITY_ASSESSMENT = 1.00
RELIABILITY_JOB_TITLE = 0.90
RELIABILITY_CAREER_DESC = 0.95
RELIABILITY_GITHUB = 0.80
RELIABILITY_BEHAVIORAL = 0.90

# ==============================================================================
# 6. JOB TITLE RELEVANCE TIERS
# ==============================================================================
AI_TITLES_TIER = {
    "Senior AI Engineer": 5.0,
    "AI Engineer": 5.0,
    "ML Engineer": 5.0,
    "Senior Machine Learning Engineer": 5.0,
    "Machine Learning Engineer": 5.0,
    "Applied ML Engineer": 5.0,
    "NLP Engineer": 5.0,
    "Senior NLP Engineer": 5.0,
    "Search Engineer": 5.0,
    "Recommendation Systems Engineer": 5.0,
    "Staff Machine Learning Engineer": 5.0,
    "Senior Applied Scientist": 5.0,
    "Lead AI Engineer": 5.0,
    
    "AI Specialist": 4.5,
    "Senior Software Engineer (ML)": 4.5,
    "Senior Data Scientist": 4.5,
    
    "AI Research Engineer": 4.0,
    "Data Scientist": 4.0,
    "Computer Vision Engineer": 4.0,
    
    "Junior ML Engineer": 3.5,
    "Data Engineer": 3.5,
    "Senior Data Engineer": 3.5,
    
    "Analytics Engineer": 3.0,
    "Data Analyst": 3.0,
    "Backend Engineer": 3.0,
    "Senior Software Engineer": 3.0,
    
    "Software Engineer": 2.5,
    "Full Stack Developer": 2.5,
    "Cloud Engineer": 2.5,
    
    "DevOps Engineer": 2.0,
    "Frontend Engineer": 2.0,
    "Java Developer": 2.0,
    
    "QA Engineer": 1.5,
    ".NET Developer": 1.5,
    "Mobile Developer": 1.5,
    
    # All other non-tech/unmatched titles default to 0.5
}

# ==============================================================================
# 7. CAREER DESCRIPTION ARCHETYPES & SCORES
# ==============================================================================
# Scoring dictionary based on matching known career description template prefixes
CAREER_ARCHETYPE_SCORES = {
    "Built and shipped a production recommendation system": 1.0,
    "Fine-tuned LLaMA-2-7B and Mistral-7B": 1.0,
    "Trained and shipped multiple ranking models": 1.0,
    "Owned the ranking layer for an e-commerce search": 1.0,
    "Built a content recommendation system": 1.0,
    "Built a RAG-based ranking pipeline": 1.0,
    "Owned the end-to-end ranking pipeline": 1.0,
    "Owned the design and rollout of a large-scale semantic search": 1.0,
    "Designed the ranking layer for the company": 1.0,
    "Led the migration from keyword-based to embedding-based": 1.0,
    
    "Developed a semantic search feature": 0.95,
    "Led the engineering team building infrastructure to surface": 0.95,
    "Owned the search and discovery experience": 0.95,
    "Shipped the personalization infrastructure": 0.95,
    "Built systems that understand what users": 0.95,
    
    "Built recommendation-style features": 0.9,
    
    "Implemented a RAG-based customer support chatbot": 0.8,
    
    "Built computer vision models": 0.7,
    "Built NLP pipelines for sentiment analysis": 0.7,
    "Built and operated production ML pipelines using MLflow": 0.7,
    "Contributed to ML feature engineering": 0.6,
    "Worked on customer-facing predictive modeling": 0.6,
    "Worked on time-series forecasting models": 0.6,
    
    "Implemented streaming data pipelines on Kafka": 0.5,
    "Built and maintained data pipelines on Apache Airflow": 0.5,
    "Designed and maintained the analytical data warehouse": 0.5,
    "Backend + data hybrid role": 0.5,
    "Mixed data science and analytics-engineering": 0.5,
    
    "Backend development with Python (FastAPI)": 0.4,
    "Full-stack web application development": 0.3,
    "Cloud infrastructure and DevOps": 0.25,
    "Java backend development": 0.25,
    "Frontend engineering at a media company": 0.2,
    "Android mobile development": 0.2,
    "Test automation and QA engineering": 0.15,
    
    "Business analyst at a consulting firm": 0.05,
    "Marketing leadership role": 0.02,
    "Customer support team lead": 0.02,
    "Mechanical engineering design": 0.02,
    "Enterprise sales of cloud software": 0.02,
    "Operations management role": 0.02,
    "Senior accounting role": 0.02,
    "Brand design and creative direction": 0.02,
    "Content writing and SEO strategy": 0.02,
}

# Synonyms/keywords for scoring categories
JD_REQUIRED_SKILLS = {
    "embeddings": ["Embeddings", "Sentence Transformers", "FAISS", "Pinecone", "Milvus", "Qdrant", "Weaviate", "OpenSearch"],
    "ml_frameworks": ["PyTorch", "TensorFlow", "scikit-learn", "XGBoost", "LightGBM"],
    "nlp": ["NLP", "Transformers", "Hugging Face", "Information Retrieval", "RAG"],
    "llm": ["Fine-tuning LLMs", "LoRA", "LangChain", "Prompt Engineering"],
    "ml_ops": ["MLflow", "Weights & Biases", "BentoML"],
    "python": ["Python", "Flask", "FastAPI", "Django"],
    "data": ["Spark", "Kafka", "Airflow", "SQL", "PostgreSQL", "Snowflake", "dbt", "Data Pipelines"],
}

# Synonyms mapped to lowercase for fast verification
JD_REQUIRED_SKILLS_LOWER = {k: [s.lower() for s in v] for k, v in JD_REQUIRED_SKILLS.items()}
