"""
app.py
──────
Smart Resume Analyzer + Job RAG — Streamlit Frontend
Run with: streamlit run app.py
"""

import os
import sys

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Page config (must be FIRST Streamlit call) ─────────────────────────────────
st.set_page_config(
    page_title="Smart Resume Analyzer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Local imports ───────────────────────────────────────────────────────────────
from resume_parser import parse_resume
from llm_client import analyze_ats, generate_interview_questions, generate_career_roadmap
from market_skills_rag import get_market_skills
from utils import extract_job_title, truncate_text


# ── Custom CSS ──────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Base ── */
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
}

/* ── Header ── */
.main-header {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
    padding: 2.5rem 2rem;
    border-radius: 16px;
    margin-bottom: 2rem;
    border: 1px solid rgba(99,102,241,0.3);
    position: relative;
    overflow: hidden;
}
.main-header::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(ellipse at center, rgba(99,102,241,0.15) 0%, transparent 60%);
    pointer-events: none;
}
.main-header h1 {
    color: #f8fafc;
    font-size: 2.4rem;
    font-weight: 700;
    margin: 0;
    letter-spacing: -0.02em;
}
.main-header p {
    color: #94a3b8;
    margin: 0.4rem 0 0;
    font-size: 1.05rem;
}
.accent { color: #818cf8; }

/* ── Score gauge ── */
.score-container {
    background: #0f172a;
    border: 1px solid rgba(99,102,241,0.25);
    border-radius: 12px;
    padding: 1.5rem;
    text-align: center;
}
.score-number {
    font-size: 4.5rem;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    line-height: 1;
    margin: 0.5rem 0;
}
.score-label { color: #94a3b8; font-size: 0.85rem; letter-spacing: 0.1em; text-transform: uppercase; }

/* ── Result cards ── */
.result-card {
    background: #0f172a;
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1rem;
}
.result-card h3 {
    color: #e2e8f0;
    font-size: 1rem;
    font-weight: 600;
    margin: 0 0 0.75rem;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}

/* ── Skill badges ── */
.skill-badge {
    display: inline-block;
    background: rgba(239,68,68,0.15);
    border: 1px solid rgba(239,68,68,0.4);
    color: #fca5a5;
    border-radius: 6px;
    padding: 3px 10px;
    font-size: 0.82rem;
    margin: 3px;
    font-family: 'JetBrains Mono', monospace;
}
.market-badge {
    background: rgba(99,102,241,0.15);
    border-color: rgba(99,102,241,0.4);
    color: #a5b4fc;
}

/* ── Question cards ── */
.q-card {
    background: rgba(30,41,59,0.6);
    border-left: 3px solid #818cf8;
    border-radius: 0 8px 8px 0;
    padding: 0.75rem 1rem;
    margin-bottom: 0.6rem;
    color: #e2e8f0;
    font-size: 0.95rem;
}
.q-num {
    color: #818cf8;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    margin-right: 8px;
}

/* ── Roadmap ── */
.roadmap-container {
    background: #0f172a;
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 12px;
    padding: 1.5rem;
    color: #e2e8f0;
}
.roadmap-container h1, .roadmap-container h2, .roadmap-container h3 {
    color: #a5b4fc;
}
.roadmap-container strong { color: #c7d2fe; }
.roadmap-container code {
    background: rgba(99,102,241,0.2);
    padding: 2px 5px;
    border-radius: 4px;
    color: #a5b4fc;
}

/* ── Source tag ── */
.source-tag {
    font-size: 0.75rem;
    color: #64748b;
    font-style: italic;
    margin-top: 0.5rem;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.6rem 2rem !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.9 !important; }

/* ── File uploader / text area ── */
.stFileUploader, .stTextArea { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🎯 Smart Resume <span class="accent">Analyzer</span></h1>
    <p>AI-powered ATS scoring · skill gap analysis · career roadmap · live market trends</p>
</div>
""", unsafe_allow_html=True)


# ── API key warning ────────────────────────────────────────────────────────────
if not os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_API_KEY", "").startswith("your_"):
    st.error(
        "⚠️ **ANTHROPIC_API_KEY not set.** "
        "Copy `.env.example` to `.env`, add your key, and restart."
        " Get a key at https://console.anthropic.com/"
    )


# ── Layout: two columns ────────────────────────────────────────────────────────
col_input, col_results = st.columns([1, 1.4], gap="large")

with col_input:
    st.markdown("### 📄 Upload Resume")
    uploaded_file = st.file_uploader(
        "PDF or DOCX — max 10 MB",
        type=["pdf", "docx"],
        label_visibility="collapsed",
    )

    st.markdown("### 📋 Job Description")
    job_description = st.text_area(
        "Paste the full job description here",
        height=280,
        placeholder="Paste the job description here...\n\nInclude the title, responsibilities, and requirements.",
        label_visibility="collapsed",
    )

    analyze_btn = st.button("🔍 Analyze Resume", use_container_width=True)

    # Show resume preview
    if uploaded_file:
        with st.expander("📝 Extracted Resume Text (preview)"):
            try:
                resume_text_preview = parse_resume(uploaded_file.read(), uploaded_file.name)
                uploaded_file.seek(0)
                st.text_area(
                    "Resume text",
                    value=resume_text_preview[:2000] + ("…" if len(resume_text_preview) > 2000 else ""),
                    height=200,
                    disabled=True,
                    label_visibility="collapsed",
                )
            except ValueError as e:
                st.warning(str(e))


# ── Analysis logic ─────────────────────────────────────────────────────────────
with col_results:

    if analyze_btn:
        # ── Validation ──
        if not uploaded_file:
            st.error("Please upload a resume file.")
            st.stop()
        if not job_description.strip():
            st.error("Please paste a job description.")
            st.stop()

        # ── Parse resume ──
        try:
            resume_bytes = uploaded_file.read()
            resume_text = parse_resume(resume_bytes, uploaded_file.name)
        except ValueError as e:
            st.error(f"Resume parsing failed: {e}")
            st.stop()

        # Truncate to avoid token limits
        resume_text_trimmed = truncate_text(resume_text, 5000)
        jd_trimmed = truncate_text(job_description, 3000)

        # ── Market skills (fast, no LLM needed) ──
        job_title = extract_job_title(job_description)
        with st.spinner("🌐 Fetching market trends…"):
            try:
                market_skills, market_source = get_market_skills(job_title, job_description)
            except Exception as e:
                market_skills, market_source = [], f"Unavailable ({e})"

        # ── ATS analysis ──
        with st.spinner("🤖 Analyzing ATS score and skill gaps…"):
            try:
                ats_result = analyze_ats(resume_text_trimmed, jd_trimmed)
            except EnvironmentError as e:
                st.error(str(e))
                st.stop()
            except Exception as e:
                st.error(f"ATS analysis failed: {e}")
                st.stop()

        # ── Interview questions ──
        with st.spinner("💬 Generating interview questions…"):
            try:
                iq_result = generate_interview_questions(jd_trimmed, ats_result["missing_skills"])
            except Exception as e:
                iq_result = {"questions": [f"(Could not generate: {e})"]}

        # ── Career roadmap ──
        with st.spinner("🗺️ Building your career roadmap…"):
            try:
                roadmap_result = generate_career_roadmap(
                    jd_trimmed,
                    ats_result["missing_skills"],
                    market_skills,
                )
            except Exception as e:
                roadmap_result = {"roadmap_markdown": f"*(Could not generate roadmap: {e})*"}

        # ──────────────────────────────────────────────────────────────────────
        # DISPLAY RESULTS
        # ──────────────────────────────────────────────────────────────────────

        score = ats_result["ats_score"]
        # Choose score color
        if score >= 80:
            score_color = "#4ade80"
            score_label = "Strong Match 💚"
        elif score >= 60:
            score_color = "#facc15"
            score_label = "Good Match 💛"
        elif score >= 40:
            score_color = "#fb923c"
            score_label = "Moderate Match 🧡"
        else:
            score_color = "#f87171"
            score_label = "Weak Match ❤️"

        # ── ATS Score ──
        st.markdown(f"""
        <div class="score-container">
            <div class="score-label">ATS COMPATIBILITY SCORE</div>
            <div class="score-number" style="color:{score_color}">{score}</div>
            <div style="color:{score_color}; font-weight:600; margin-bottom:0.5rem">{score_label}</div>
        </div>
        """, unsafe_allow_html=True)

        st.progress(score / 100)

        with st.expander("ℹ️ Score explanation"):
            st.write(ats_result["score_explanation"])

        st.markdown("---")

        # ── Missing Skills ──
        if ats_result["missing_skills"]:
            badges = "".join(
                f'<span class="skill-badge">{s}</span>'
                for s in ats_result["missing_skills"]
            )
            st.markdown(f"""
            <div class="result-card">
                <h3>⚠️ Missing Skills</h3>
                {badges}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.success("✅ No significant skill gaps detected!")

        # ── Market Skills ──
        if market_skills:
            mbadges = "".join(
                f'<span class="skill-badge market-badge">{s}</span>'
                for s in market_skills
            )
            st.markdown(f"""
            <div class="result-card">
                <h3>📈 Trending Skills in the Market for <em>{job_title}</em></h3>
                {mbadges}
                <div class="source-tag">Source: {market_source}</div>
            </div>
            """, unsafe_allow_html=True)

        # ── Interview Questions ──
        with st.expander("🎤 Top 5 Interview Questions", expanded=True):
            for i, q in enumerate(iq_result["questions"], 1):
                st.markdown(f"""
                <div class="q-card">
                    <span class="q-num">Q{i}.</span>{q}
                </div>
                """, unsafe_allow_html=True)

        # ── Career Roadmap ──
        with st.expander("🗺️ 12-Week Career Roadmap", expanded=False):
            st.markdown(
                f'<div class="roadmap-container">{roadmap_result["roadmap_markdown"]}</div>',
                unsafe_allow_html=True,
            )

    else:
        # Placeholder state
        st.markdown("""
        <div style="
            height: 350px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: #0f172a;
            border: 2px dashed rgba(99,102,241,0.25);
            border-radius: 16px;
            color: #475569;
            text-align: center;
            padding: 2rem;
        ">
            <div style="font-size:3rem;margin-bottom:1rem">🎯</div>
            <div style="font-size:1.1rem;font-weight:600;color:#64748b">
                Upload your resume and paste a job description,<br>then click <strong>Analyze Resume</strong> to get started.
            </div>
            <div style="font-size:0.85rem;margin-top:1rem;color:#334155">
                ATS Score · Missing Skills · Interview Questions · Career Roadmap · Market Trends
            </div>
        </div>
        """, unsafe_allow_html=True)


# ── Footer ──────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    '<p style="text-align:center;color:#334155;font-size:0.8rem">'
    'Smart Resume Analyzer · Powered by Claude claude-sonnet-4-20250514 · Built with Streamlit'
    '</p>',
    unsafe_allow_html=True,
)
