"""
market_skills_rag.py
─────────────────────
Retrieves trending job-market skills for a given role.

Two modes (controlled by USE_REAL_JOB_API env var):
  - Real mode  : queries the Adzuna Jobs API and extracts skill terms.
  - Simulated  : returns a curated, regularly-updated mock dataset.
    (See comment at the bottom for how to swap in your own data source.)
"""

import os
import re
from typing import Optional
import requests


# ─── Simulated market data ────────────────────────────────────────────────────
# Updated: 2025-Q2. Replace or extend with real data when you have an API key.
_MOCK_MARKET_SKILLS: dict[str, list[str]] = {
    "software engineer": ["Rust", "WebAssembly", "gRPC", "Kubernetes", "Terraform", "LLM APIs", "OpenTelemetry", "dbt"],
    "frontend engineer": ["React Server Components", "Next.js 14", "TypeScript 5", "Tailwind CSS", "Vitest", "Storybook", "Web Vitals", "tRPC"],
    "backend engineer": ["Go", "Rust", "FastAPI", "PostgreSQL tuning", "Redis Streams", "Kafka", "gRPC", "Temporal.io"],
    "data engineer": ["dbt", "Apache Iceberg", "Databricks", "Polars", "DuckDB", "Airbyte", "OpenLineage", "Spark 3.5"],
    "data scientist": ["LLM fine-tuning", "MLflow", "Feature Stores", "LangChain", "RAG pipelines", "Polars", "Evidently AI", "Pydantic v2"],
    "ml engineer": ["MLOps", "vLLM", "ONNX", "Triton Inference Server", "LangGraph", "LoRA fine-tuning", "KubeFlow", "Weights & Biases"],
    "devops engineer": ["Platform Engineering", "Backstage", "Crossplane", "ArgoCD", "eBPF", "OpenTelemetry", "Cilium", "KEDA"],
    "product manager": ["AI product strategy", "Jobs-to-be-done", "SQL", "Amplitude", "Feature flags", "OKRs", "Figma", "A/B testing"],
    "ux designer": ["Figma variables", "Accessibility (WCAG 2.2)", "Design systems", "Prototyping", "User research", "Motion design", "AI UX patterns"],
    "cloud architect": ["AWS CDK", "FinOps", "Landing zones", "Zero-trust", "Service mesh", "Multi-cloud", "Terraform CDK", "Carbon-aware computing"],
    "security engineer": ["SAST/DAST", "Supply chain security", "SBOM", "Secrets management", "Zero-trust", "Cloud security posture", "CSPM", "AI security"],
    "mobile engineer": ["Jetpack Compose", "Swift UI 5", "React Native (new arch)", "Flutter 3", "App privacy", "On-device ML", "LiveActivities"],
    "full stack developer": ["Next.js", "TypeScript", "tRPC", "Prisma", "Vercel", "Supabase", "Tailwind", "shadcn/ui"],
    "default": ["AI/ML integration", "Cloud (AWS/GCP/Azure)", "Kubernetes", "TypeScript", "CI/CD", "System design", "REST/GraphQL APIs", "Python"],
}

# Skill keywords used to extract skills from raw job-posting text
_SKILL_KEYWORDS = re.compile(
    r'\b('
    r'Python|TypeScript|JavaScript|Go|Rust|Java|C\+\+|Kotlin|Swift|Ruby|Scala|'
    r'React|Next\.js|Vue|Angular|Svelte|'
    r'FastAPI|Django|Flask|Spring|Rails|'
    r'PostgreSQL|MySQL|MongoDB|Redis|Elasticsearch|Cassandra|'
    r'Kubernetes|Docker|Terraform|Helm|ArgoCD|'
    r'AWS|GCP|Azure|Cloudflare|Vercel|'
    r'Kafka|RabbitMQ|gRPC|GraphQL|REST|'
    r'PyTorch|TensorFlow|MLflow|LangChain|RAG|LLM|'
    r'dbt|Spark|Airflow|Databricks|DuckDB|'
    r'CI/CD|GitHub Actions|Jenkins|'
    r'System Design|Microservices|Event-driven|'
    r'SQL|NoSQL|Vector DB|Pinecone|ChromaDB'
    r')\b',
    re.IGNORECASE
)


# ─── Real Adzuna API integration ──────────────────────────────────────────────

def _fetch_from_adzuna(job_title: str, max_jobs: int = 20) -> list[str]:
    """
    Query Adzuna API for recent job postings and extract trending skills.
    Requires ADZUNA_APP_ID and ADZUNA_APP_KEY in environment.
    """
    app_id = os.getenv("ADZUNA_APP_ID", "")
    app_key = os.getenv("ADZUNA_APP_KEY", "")
    if not app_id or not app_key or app_id.startswith("your_"):
        raise EnvironmentError("Adzuna API keys not configured.")

    url = (
        f"https://api.adzuna.com/v1/api/jobs/us/search/1"
        f"?app_id={app_id}&app_key={app_key}"
        f"&results_per_page={max_jobs}"
        f"&what={requests.utils.quote(job_title)}"
        f"&content-type=application/json"
    )
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()

    # Collect all description text and extract skills
    all_text = " ".join(
        job.get("description", "") + " " + job.get("title", "")
        for job in data.get("results", [])
    )
    found = _SKILL_KEYWORDS.findall(all_text)
    # Count frequency and return top unique skills
    from collections import Counter
    counts = Counter(s.strip() for s in found)
    return [skill for skill, _ in counts.most_common(10)]


# ─── Simulated retriever ──────────────────────────────────────────────────────

def _fetch_simulated(job_title: str) -> list[str]:
    """
    Return trending skills from the built-in dataset.
    Finds the closest matching role key via simple substring matching.
    """
    title_lower = job_title.lower()
    for role_key, skills in _MOCK_MARKET_SKILLS.items():
        if role_key in title_lower or title_lower in role_key:
            return skills

    # Partial word match
    title_words = set(title_lower.split())
    best_key, best_overlap = "default", 0
    for role_key in _MOCK_MARKET_SKILLS:
        overlap = len(title_words & set(role_key.split()))
        if overlap > best_overlap:
            best_key, best_overlap = role_key, overlap

    return _MOCK_MARKET_SKILLS[best_key]


# ─── Simple in-memory "RAG" relevance filter ─────────────────────────────────

def _rank_skills_by_relevance(
    candidate_skills: list[str],
    job_description: str,
    top_n: int = 8,
) -> list[str]:
    """
    Lightweight relevance ranking: skills that appear in (or are close to terms in)
    the job description are ranked higher. No external vector DB required.
    """
    jd_lower = job_description.lower()
    scored = []
    for skill in candidate_skills:
        score = 2 if skill.lower() in jd_lower else 1
        # Boost if any word of the skill appears in the JD
        for word in skill.lower().split():
            if len(word) > 3 and word in jd_lower:
                score += 1
        scored.append((skill, score))
    scored.sort(key=lambda x: -x[1])
    return [s for s, _ in scored[:top_n]]


# ─── Public entry point ───────────────────────────────────────────────────────

def get_market_skills(
    job_title: str,
    job_description: str = "",
    use_real_api: Optional[bool] = None,
) -> tuple[list[str], str]:
    """
    Retrieve trending market skills for a role.

    Args:
        job_title:       Extracted or inferred job title.
        job_description: Full JD text for relevance ranking.
        use_real_api:    Override env var. None = read from env.

    Returns:
        (skills_list, source_label) — source_label is "Adzuna API" or "Simulated (2025-Q2)"
    """
    if use_real_api is None:
        use_real_api = os.getenv("USE_REAL_JOB_API", "false").lower() == "true"

    if use_real_api:
        try:
            raw_skills = _fetch_from_adzuna(job_title)
            source = "Adzuna Job API (live)"
        except Exception as e:
            # Graceful fallback
            raw_skills = _fetch_simulated(job_title)
            source = f"Simulated (Adzuna unavailable: {e})"
    else:
        raw_skills = _fetch_simulated(job_title)
        source = "Simulated market data (2025-Q2) — set USE_REAL_JOB_API=true for live data"

    if job_description:
        ranked = _rank_skills_by_relevance(raw_skills, job_description)
    else:
        ranked = raw_skills[:8]

    return ranked, source


# ─── How to extend with a real vector DB ─────────────────────────────────────
#
# To replace the simulated retriever with a real RAG pipeline:
#
# 1. Install: pip install chromadb sentence-transformers
# 2. Fetch real job postings (e.g., from Adzuna, collect 100+ descriptions).
# 3. Embed them with sentence-transformers (e.g., "all-MiniLM-L6-v2").
# 4. Store in a persistent ChromaDB collection.
# 5. At query time, embed the current job description and do a similarity search
#    to retrieve the most relevant postings.
# 6. Extract skill terms from those postings using _SKILL_KEYWORDS.
#
# Example (simplified):
#
#   import chromadb
#   from sentence_transformers import SentenceTransformer
#
#   model = SentenceTransformer("all-MiniLM-L6-v2")
#   client = chromadb.PersistentClient(path="./job_db")
#   collection = client.get_or_create_collection("jobs")
#
#   # Index (run once):
#   for i, desc in enumerate(job_descriptions):
#       embedding = model.encode(desc).tolist()
#       collection.add(documents=[desc], embeddings=[embedding], ids=[str(i)])
#
#   # Query:
#   q_embedding = model.encode(job_description).tolist()
#   results = collection.query(query_embeddings=[q_embedding], n_results=5)
#   relevant_text = " ".join(results["documents"][0])
#   skills = _SKILL_KEYWORDS.findall(relevant_text)
