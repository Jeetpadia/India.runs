"""
Redrob Hackathon — scoring config.

Every mapping here was built by scanning the FULL 100k candidates.jsonl first
(see notebook/scan.py) rather than guessed, because the dataset turned out to
use a small closed vocabulary: 47 titles, 63 companies, 133 skills,
28 locations. That means we can hand-tier every value against the JD's
explicit criteria instead of doing fuzzy keyword matching.

Every tier below is traceable to a specific sentence in job_description.docx —
see the comment above each block. That traceability is the point: at Stage 5
we need to defend *why* a weight is what it is, not just that it exists.
"""

# ---------------------------------------------------------------------------
# TITLE TIER (0-5)
# JD: "ideal candidate ... applied ML/AI roles at product companies"
# and the explicit ladder of what's core vs adjacent vs irrelevant.
# ---------------------------------------------------------------------------
TITLE_TIER = {
    # 5 — senior/staff AI-specific roles: exactly the seniority band the JD wants
    "Senior AI Engineer": 5, "Senior Machine Learning Engineer": 5,
    "Staff Machine Learning Engineer": 5, "Senior Applied Scientist": 5,
    "Lead AI Engineer": 5, "Senior NLP Engineer": 5, "Senior Data Scientist": 5,

    # 4 — direct-hit mid-level AI/ranking/search roles
    "ML Engineer": 4, "Machine Learning Engineer": 4, "AI Research Engineer": 4,
    "Data Scientist": 4, "Senior Software Engineer (ML)": 4,
    "Recommendation Systems Engineer": 4, "Search Engineer": 4,
    "Applied ML Engineer": 4, "AI Engineer": 4, "NLP Engineer": 4,

    # 3 — adjacent AI roles. Computer Vision explicitly flagged by JD as
    # "you'd be re-learning fundamentals" unless they also show NLP/IR —
    # handled as a separate penalty in features.py, not folded in here.
    "Computer Vision Engineer": 3, "AI Specialist": 3, "Junior ML Engineer": 3,

    # 2 — backend/data roles. This is deliberately not low: JD explicitly
    # warns "a Tier 5 candidate may not use the words RAG or Pinecone" but
    # can still be the right hire if career history shows real systems work.
    # Title alone must not bury these people — career signal in features.py
    # is what promotes the genuine ones.
    "Senior Software Engineer": 2, "Senior Data Engineer": 2,
    "Backend Engineer": 2, "Data Engineer": 2, "Analytics Engineer": 2,
    "Data Analyst": 2, "Software Engineer": 2,

    # 1 — generalist engineering, no stated retrieval/ranking/ML link
    "Full Stack Developer": 1, "Cloud Engineer": 1, "Java Developer": 1,
    ".NET Developer": 1, "DevOps Engineer": 1, "Mobile Developer": 1,
    "Frontend Engineer": 1, "QA Engineer": 1,

    # 0 — explicitly out of scope for this role
    "Business Analyst": 0, "HR Manager": 0, "Mechanical Engineer": 0,
    "Accountant": 0, "Project Manager": 0, "Customer Support": 0,
    "Operations Manager": 0, "Content Writer": 0, "Sales Executive": 0,
    "Civil Engineer": 0, "Graphic Designer": 0, "Marketing Manager": 0,
}

# ---------------------------------------------------------------------------
# COMPANY TIER (0-5)
# JD: "not pure services", disqualifies consulting-only careers, rewards
# "shipped ... to real users at meaningful scale" (product companies).
# ---------------------------------------------------------------------------
COMPANY_TIER = {
    # 5 — global-scale product companies (rare in this pool, ~1 in 1000)
    "Google": 5, "Netflix": 5, "Amazon": 5, "Salesforce": 5, "Uber": 5,
    "Meta": 5, "Adobe": 5, "Microsoft": 5, "Apple": 5, "LinkedIn": 5,

    # 4 — AI-native Indian product/startup companies: closest analogue to
    # what Redrob itself is, strong signal of relevant domain exposure
    "Genpact AI": 4, "Glance": 4, "Rephrase.ai": 4, "Aganitha": 4,
    "Niramai": 4, "Saarthi.ai": 4, "Sarvam AI": 4, "Mad Street Den": 4,
    "Observe.AI": 4, "Krutrim": 4, "Wysa": 4, "Haptik": 4,
    "Verloop.io": 4, "Yellow.ai": 4, "Locobuzz": 4,

    # 3 — well-known Indian product companies, real scale, real users
    "Meesho": 3, "Nykaa": 3, "InMobi": 3, "BYJU'S": 3, "PolicyBazaar": 3,
    "Ola": 3, "Zoho": 3, "Vedantu": 3, "Paytm": 3, "Unacademy": 3,
    "PharmEasy": 3, "upGrad": 3, "Freshworks": 3, "PhonePe": 3,
    "Dream11": 3, "Swiggy": 3, "Razorpay": 3, "CRED": 3, "Zomato": 3,
    "Flipkart": 3,

    # 2 — generic/placeholder company names (Pied Piper, Hooli, Wayne
    # Enterprises, etc.). These carry no real-world reputation signal, so
    # we score them neutral and let that job's own `industry` field and
    # description text carry the weight instead.
    "Pied Piper": 2, "Initech": 2, "Wayne Enterprises": 2, "Acme Corp": 2,
    "Stark Industries": 2, "Hooli": 2, "Globex Inc": 2, "Dunder Mifflin": 2,

    # 1 — large IT-services / consulting firms. JD explicitly names TCS,
    # Infosys, Wipro, Accenture, Cognizant, Capgemini as a soft disqualifier
    # unless paired with prior product-company experience elsewhere in the
    # timeline. HCL/Tech Mahindra/Mphasis/Mindtree are the same category of
    # firm (large Indian IT-services shops) so grouped identically.
    "TCS": 1, "Infosys": 1, "Wipro": 1, "Accenture": 1, "Cognizant": 1,
    "Capgemini": 1, "HCL": 1, "Tech Mahindra": 1, "Mphasis": 1, "Mindtree": 1,
}

# Names the JD calls out by name — used for the "consulting-only career"
# disqualifier check (must be the *entire* career history, not just current).
CONSULTING_FIRMS_NAMED = {"TCS", "Infosys", "Wipro", "Accenture", "Cognizant", "Capgemini"}
CONSULTING_FIRMS_ALL = CONSULTING_FIRMS_NAMED | {"HCL", "Tech Mahindra", "Mphasis", "Mindtree"}

# ---------------------------------------------------------------------------
# LOCATION TIER (0-3)
# JD: "Pune/Noida... Hyderabad, Pune, Mumbai, Delhi NCR welcome... Outside
# India: case-by-case, we don't sponsor work visas."
# ---------------------------------------------------------------------------
LOCATION_TIER = {
    "Pune, Maharashtra": 3, "Noida, Uttar Pradesh": 3,
    "Hyderabad, Telangana": 2, "Mumbai, Maharashtra": 2,
    "Delhi, Delhi": 2, "Gurgaon, Haryana": 2,
}
# Everything else in India (Bangalore, Ahmedabad, Kolkata, Jaipur, Chandigarh,
# Trivandrum, Coimbatore, Vizag, Kochi, Bhubaneswar, Indore) defaults to 1.
# Non-India locations (Austin, Berlin, Dubai, London, New York, San Francisco,
# Seattle, Singapore, Sydney, Toronto) default to 0 — no visa sponsorship,
# so only rescued by willing_to_relocate=True in features.py.
INDIA_LOCATION_DEFAULT = 1
NON_INDIA_DEFAULT = 0
NON_INDIA_LOCATIONS = {
    "Austin", "Berlin", "Dubai", "London", "New York",
    "San Francisco", "Seattle", "Singapore", "Sydney", "Toronto",
}

# ---------------------------------------------------------------------------
# SKILL CLUSTERS
# JD "things you absolutely need" vs "would like" vs explicitly unwanted.
# ---------------------------------------------------------------------------
EMBEDDINGS_SKILLS = {"Sentence Transformers", "Embeddings", "Vector Representations", "Text Encoders"}

VECTOR_SEARCH_SKILLS = {
    "Pinecone", "Weaviate", "Qdrant", "Milvus", "OpenSearch", "Elasticsearch",
    "FAISS", "pgvector", "Vector Search", "Search Infrastructure",
    "Search Backend", "Semantic Search", "Search & Discovery",
    "Indexing Algorithms", "Information Retrieval", "Information Retrieval Systems", "BM25",
}

PYTHON_SKILL = {"Python"}

# "Would like but won't reject you for"
FINETUNE_SKILLS = {"LoRA", "QLoRA", "PEFT", "Fine-tuning LLMs", "Model Adaptation"}
LTR_SKILLS = {"Learning to Rank", "Ranking Systems"}
INFRA_SKILLS = {"Kubeflow", "MLOps", "MLflow", "Kafka", "Spark", "Kubernetes", "Docker", "Airflow", "Databricks"}

# Broadly supportive AI/ML context, not explicitly required or scored heavily
GENERAL_AI_SKILLS = {
    "LLMs", "RAG", "LangChain", "LlamaIndex", "Haystack", "NLP",
    "Natural Language Processing", "Prompt Engineering",
    "Hugging Face Transformers", "Machine Learning", "Deep Learning",
    "Recommendation Systems", "Content Matching", "Reinforcement Learning",
    "Statistical Modeling", "Feature Engineering", "Data Science",
}

# JD: "computer vision, speech, or robotics without significant NLP/IR
# exposure... you'd be re-learning fundamentals here."
OFF_TARGET_AI_SKILLS = {
    "Computer Vision", "Object Detection", "Image Classification", "OpenCV",
    "YOLO", "CNN", "GANs", "Diffusion Models", "ASR", "TTS", "Speech Recognition",
}

# "Framework tourist" trap: LangChain/Prompt Engineering with nothing else
# from the required clusters is the JD's explicit "LangChain to call OpenAI"
# disqualifier pattern.
FRAMEWORK_ENTHUSIAST_SKILLS = {"LangChain", "Prompt Engineering", "LlamaIndex", "Haystack"}

# Eval-framework literacy (NDCG/MRR/MAP/A-B testing) has no dedicated skill
# tag in this dataset — it only shows up as free text in career_history
# descriptions / summary, so it's handled via keyword search in features.py.
EVAL_FRAMEWORK_TERMS = ["ndcg", "mrr", "map", "a/b test", "ab test", "offline-to-online",
                         "offline to online", "precision@", "recall@"]

# Career-history free-text terms that indicate *actual* ranking/retrieval/
# search/recommendation build experience — this is what rescues a
# plain-language "Tier 5" candidate whose title looks generic.
PRODUCTION_SIGNAL_TERMS = [
    "ranking", "retrieval", "recommendation", "search relevance",
    "search infrastructure", "vector search", "embedding", "re-ranking",
    "reranking", "relevance", "hybrid search", "candidate generation",
]

# JD: "under 12 months ... LangChain to call OpenAI" disqualifier needs a
# rough total-experience cutoff to distinguish "all experience is recent
# LLM-wrapper work" from "long career, recently added LLM skills."
RECENT_ONLY_EXPERIENCE_THRESHOLD_YEARS = 1.5
