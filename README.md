# 🎯 Smart Resume Analyzer + Job RAG

An AI-powered web app that analyzes your resume against a job description and provides:

- **ATS Score** (0–100) with explanation
- **Missing Skills** identified from the JD
- **Top 5 Interview Questions** targeting your gaps
- **12-Week Career Roadmap** with specific resources and projects
- **Trending Market Skills** for the target role (live or simulated)

Built with: **Streamlit · FastAPI · Claude claude-sonnet-4-20250514 · Python**

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/) (Claude access)

### 2. Clone / download the project
```bash
# If using git:
git clone <your-repo-url>
cd smart-resume-analyzer

# Or just place all files in a folder named smart-resume-analyzer/
```

### 3. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure environment variables
```bash
cp .env.example .env
```
Open `.env` and fill in:
```
ANTHROPIC_API_KEY=sk-ant-...your-key-here...
```

### 6. Run the app
```bash
streamlit run app.py
```
The app opens at **http://localhost:8501** in your browser.

---

## 🔑 Getting an Anthropic API Key

1. Go to [https://console.anthropic.com/](https://console.anthropic.com/)
2. Sign up or log in
3. Navigate to **API Keys** → **Create Key**
4. Copy the key into your `.env` file

> ⚠️ The Claude API has per-token costs. A typical resume analysis costs roughly **$0.01–0.03** (uses ~2,000–5,000 tokens). Keep your key private.

---

## 🌐 Enabling Real Job Market Data (Optional)

By default, the app uses a **simulated market skills dataset** (curated Q2-2025 data). To use live job postings from **Adzuna**:

### Get a free Adzuna API key
1. Register at [https://developer.adzuna.com/](https://developer.adzuna.com/)
2. Create an application → you get an **App ID** and **App Key**
3. Free tier: **250 API calls/month**

### Configure
In your `.env`:
```
ADZUNA_APP_ID=your-app-id
ADZUNA_APP_KEY=your-app-key
USE_REAL_JOB_API=true
```

Restart the app — market skills will now be fetched from live Adzuna job postings.

---

## 📁 Project Structure

```
smart-resume-analyzer/
├── app.py                 # Streamlit UI + analysis orchestration
├── resume_parser.py       # PDF/DOCX text extraction
├── llm_client.py          # Anthropic Claude API wrapper
├── market_skills_rag.py   # Job market skills retriever (real + simulated)
├── utils.py               # Helpers (job title extraction, text truncation)
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
└── README.md              # This file
```

---

## 🔧 How It Works

```
User Upload ──► resume_parser.py ──► clean resume text
                                          │
Job Description ─────────────────────────┤
                                          ▼
                               utils.extract_job_title()
                                          │
                               ┌──────────┴──────────┐
                               │                     │
                    market_skills_rag.py       llm_client.py
                    (trending skills)          (Claude API)
                               │                     │
                               │              ┌──────┴──────┐
                               │              │  ATS Score  │
                               │              │  Missing    │
                               │              │  Skills     │
                               │              │  Questions  │
                               │              │  Roadmap    │
                               │              └──────────────┘
                               └──────────────────────┐
                                                      ▼
                                              Streamlit UI
```

### RAG Pipeline Details

The "RAG" (Retrieval-Augmented Generation) component works like this:

1. **Retrieval**: `market_skills_rag.py` fetches trending skills from either:
   - Adzuna API (live job postings) — top skills extracted via regex from 20 job descriptions
   - Simulated dataset — curated, role-specific skill lists updated quarterly

2. **Relevance ranking**: A lightweight in-memory ranker scores each market skill by how relevant it is to the current job description (substring + keyword matching). No vector DB required for this step, but see below for how to upgrade.

3. **Augmentation**: The top-ranked market skills are injected into the Claude prompt for roadmap generation, enriching the AI's context beyond just the provided JD.

### Upgrading to a Full Vector RAG Pipeline

See the comments at the bottom of `market_skills_rag.py` for a ChromaDB + sentence-transformers implementation guide.

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| `EnvironmentError: ANTHROPIC_API_KEY not set` | Add your key to `.env` and restart |
| `Failed to parse PDF` | Ensure the PDF contains text (not a scanned image). Try converting to DOCX. |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` again inside your virtualenv |
| Streamlit port in use | Run `streamlit run app.py --server.port 8502` |
| Slow responses | Claude API latency varies. The roadmap generation (~2,000 tokens) may take 5–15s |

---

## 📈 Extending the App

- **Add more file types**: Extend `resume_parser.py` with `python-pptx` or `openpyxl`
- **Persistent history**: Use SQLite to save past analyses
- **Cover letter generator**: Add a new `generate_cover_letter()` function in `llm_client.py`
- **LinkedIn integration**: Scrape public profiles via a headless browser for more context
- **Real vector RAG**: See `market_skills_rag.py` comments for ChromaDB integration

---

*All rights are reserved by Atharv Jadhav*
