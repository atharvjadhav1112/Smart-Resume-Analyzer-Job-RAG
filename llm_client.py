"""
llm_client.py
─────────────
All interactions with the Anthropic Claude API.
Returns typed dicts so the UI layer never touches raw API responses.
"""

import json
import os
import re
from typing import TypedDict

import anthropic


# ── Types ──────────────────────────────────────────────────────────────────────

class ATSResult(TypedDict):
    ats_score: int               # 0-100
    missing_skills: list[str]
    score_explanation: str


class InterviewQuestionsResult(TypedDict):
    questions: list[str]


class RoadmapResult(TypedDict):
    roadmap_markdown: str


# ── Helpers ────────────────────────────────────────────────────────────────────

def _get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key or api_key.startswith("your_"):
        raise EnvironmentError(
            "ANTHROPIC_API_KEY is not set. "
            "Add it to your .env file and restart the app."
        )
    return anthropic.Anthropic(api_key=api_key)


def _extract_json(text: str) -> dict:
    """Pull the first JSON object out of a Claude response."""
    # Try raw parse first
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    # Try code-fence extraction
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # Last resort: find the first {...} block
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"Could not parse JSON from Claude response:\n{text[:500]}")


# ── Public API ─────────────────────────────────────────────────────────────────

def analyze_ats(resume_text: str, job_description: str) -> ATSResult:
    """
    Ask Claude to score the resume against the job description and identify
    missing skills. Returns structured ATS result.
    """
    client = _get_client()

    system = (
        "You are a rigorous ATS (Applicant Tracking System) and senior technical recruiter. "
        "You analyze resumes against job descriptions with strict accuracy. "
        "You NEVER hallucinate skills or experiences. "
        "You ALWAYS respond with pure JSON — no preamble, no markdown, no explanation outside the JSON."
    )

    user = f"""Analyze the following resume against the job description.

## Resume
{resume_text}

## Job Description
{job_description}

Respond with ONLY a JSON object in this exact schema:
{{
  "ats_score": <integer 0-100>,
  "score_explanation": "<2-3 sentences explaining the score>",
  "missing_skills": ["skill1", "skill2", ...]
}}

Scoring rules:
- 90-100: Almost perfect match — nearly all required skills and experience present.
- 70-89: Good match — most key skills present, minor gaps.
- 50-69: Moderate match — relevant background but notable skill gaps.
- 30-49: Weak match — some relevant experience but significant gaps.
- 0-29: Poor match — few overlapping skills.

List missing_skills as concise terms (e.g. "Kubernetes", "System Design", "Python async"). 
Include only skills explicitly required or strongly implied by the job description that are absent from the resume.
"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    raw = response.content[0].text
    data = _extract_json(raw)

    return ATSResult(
        ats_score=int(data.get("ats_score", 0)),
        missing_skills=data.get("missing_skills", []),
        score_explanation=data.get("score_explanation", ""),
    )


def generate_interview_questions(
    job_description: str,
    missing_skills: list[str],
) -> InterviewQuestionsResult:
    """
    Generate 5 targeted interview questions based on the job and skill gaps.
    """
    client = _get_client()
    gaps = ", ".join(missing_skills) if missing_skills else "general role requirements"

    system = (
        "You are an expert technical interviewer and career coach. "
        "Generate highly specific, non-generic interview questions. "
        "Respond with ONLY a JSON object — no extra text."
    )

    user = f"""Based on the job description below, generate exactly 5 interview questions.
Mix technical and behavioral questions. Prioritize the identified skill gaps.

## Job Description
{job_description}

## Identified Skill Gaps
{gaps}

Respond with ONLY this JSON:
{{
  "questions": [
    "Question 1 ...",
    "Question 2 ...",
    "Question 3 ...",
    "Question 4 ...",
    "Question 5 ..."
  ]
}}
"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    raw = response.content[0].text
    data = _extract_json(raw)
    return InterviewQuestionsResult(questions=data.get("questions", []))


def generate_career_roadmap(
    job_description: str,
    missing_skills: list[str],
    market_skills: list[str],
) -> RoadmapResult:
    """
    Generate a 12-week career roadmap in Markdown format.
    """
    client = _get_client()
    gaps = ", ".join(missing_skills) if missing_skills else "general role requirements"
    market = ", ".join(market_skills) if market_skills else "none identified"

    system = (
        "You are a senior career coach and learning strategist with deep knowledge of "
        "the tech job market. Generate actionable, specific, realistic roadmaps. "
        "Use Markdown formatting with headers, bullet points, and emojis for readability."
    )

    user = f"""Create a detailed 12-week career development roadmap for a candidate targeting the role below.

## Target Role
{job_description[:1500]}

## Skills to Acquire (from job description gaps)
{gaps}

## Trending Market Skills for This Role
{market}

Your roadmap must include:
1. **Weeks 1-2**: Foundation — prerequisites, environment setup, core concepts
2. **Weeks 3-5**: Core skill building — focused learning with specific resources
3. **Weeks 6-8**: Hands-on projects — real projects to build the resume
4. **Weeks 9-10**: Advanced topics + market skills
5. **Weeks 11-12**: Job-readiness — portfolio polish, mock interviews, applications

For each phase include:
- Specific courses/resources (name the platform and course — be concrete)
- Mini-projects to build
- Weekly milestones / success criteria
- Tips for adding each skill to the resume

Format the output in clean Markdown. Be specific and actionable — no vague advice.
"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return RoadmapResult(roadmap_markdown=response.content[0].text)
