"""
utils.py
─────────
Lightweight helpers: job-title extraction, text truncation, etc.
"""

import re
from typing import Optional


# Common job-title keywords to help the extractor
_TITLE_PATTERNS = [
    r"(?:position|role|job title|title)[:\s]+([A-Za-z ]+)",
    r"(?:looking for|seeking|hiring)[a-z ,]*?([A-Z][a-z]+(?: [A-Z][a-z]+){0,4})",
    r"^([A-Z][a-zA-Z ]+(?:Engineer|Developer|Manager|Analyst|Designer|Scientist|Architect|Lead|Director|Specialist|Consultant))",
]


def extract_job_title(job_description: str) -> str:
    """
    Best-effort extraction of the job title from a job description.
    Falls back to "Software Engineer" if nothing is found.
    """
    first_200 = job_description[:400]

    for pattern in _TITLE_PATTERNS:
        m = re.search(pattern, first_200, re.IGNORECASE | re.MULTILINE)
        if m:
            title = m.group(1).strip()
            # Remove trailing filler words
            title = re.sub(r'\s+(at|in|for|with|the)\s*$', '', title, flags=re.I)
            if 3 < len(title) < 60:
                return title

    # Last resort: grab the first line that looks like a title
    for line in job_description.splitlines():
        line = line.strip()
        if 5 < len(line) < 80 and not line.endswith('.'):
            return line

    return "Software Engineer"


def truncate_text(text: str, max_chars: int = 6000) -> str:
    """
    Truncate text to max_chars while trying to break at a sentence boundary.
    Used to keep prompts within token limits.
    """
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    # Try to cut at last sentence end
    last_period = truncated.rfind('.')
    if last_period > max_chars * 0.7:
        return truncated[:last_period + 1] + "\n[... truncated for brevity ...]"
    return truncated + "\n[... truncated for brevity ...]"


def format_skills_list(skills: list[str]) -> str:
    """Format a list of skills as a bullet string."""
    return "\n".join(f"• {s}" for s in skills)
