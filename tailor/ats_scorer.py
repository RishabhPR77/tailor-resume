"""
ats_scorer.py — Resume quality scoring and job-match scoring using Groq.

Three important guarantees:
1) ATS Score is resume-only. It never asks for a job description.
2) Job Match compares resume + JD and explains exact gaps.
3) Bad/malformed LLM JSON never crashes the app; the code repairs/retries and
   finally falls back to deterministic scoring if the model still misbehaves.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from groq import Groq
else:
    Groq = Any

from tailor.json_utils import (
    chat_completion_text,
    listify,
    parse_json_object,
    repair_json_with_model,
)


@dataclass
class Improvement:
    priority: str        # "high" | "medium" | "low"
    action: str          # what to do
    impact: str          # why it matters / what it unlocks


@dataclass
class CategoryScore:
    label: str
    score: int           # 0-100
    note: str            # one-line explanation


@dataclass
class ATSResult:
    overall_score: int = 0
    breakdown: List[CategoryScore] = field(default_factory=list)
    matched_keywords: List[str] = field(default_factory=list)
    missing_keywords: List[str] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    improvements: List[Improvement] = field(default_factory=list)


RESUME_ATS_SCHEMA = """{
  "overall_score": 0,
  "breakdown": [
    {"label": "Formatting & Parseability", "score": 0, "note": ""},
    {"label": "Contact & Header", "score": 0, "note": ""},
    {"label": "Section Completeness", "score": 0, "note": ""},
    {"label": "Experience Quality", "score": 0, "note": ""},
    {"label": "Skills Readability", "score": 0, "note": ""}
  ],
  "matched_keywords": [],
  "missing_keywords": [],
  "strengths": [],
  "improvements": [
    {"priority": "high", "action": "", "impact": ""}
  ]
}"""

JOB_MATCH_SCHEMA = """{
  "overall_score": 0,
  "breakdown": [
    {"label": "Keyword Match", "score": 0, "note": ""},
    {"label": "Required Skills Coverage", "score": 0, "note": ""},
    {"label": "Experience Relevance", "score": 0, "note": ""},
    {"label": "Responsibility Alignment", "score": 0, "note": ""},
    {"label": "Resume Completeness", "score": 0, "note": ""}
  ],
  "matched_keywords": [],
  "missing_keywords": [],
  "strengths": [],
  "improvements": [
    {"priority": "high", "action": "", "impact": ""}
  ]
}"""


RESUME_ATS_WEIGHTS = {
    "Formatting & Parseability": 0.25,
    "Contact & Header": 0.15,
    "Section Completeness": 0.25,
    "Experience Quality": 0.20,
    "Skills Readability": 0.15,
}

JOB_MATCH_WEIGHTS = {
    "Keyword Match": 0.25,
    "Required Skills Coverage": 0.25,
    "Experience Relevance": 0.25,
    "Responsibility Alignment": 0.15,
    "Resume Completeness": 0.10,
}


# ── Generic normalization helpers ───────────────────────────────────────────

def _score(value: Any, default: int = 0) -> int:
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return default


def _weighted_overall(breakdown: List[CategoryScore], weights: Dict[str, float], fallback: int) -> int:
    if not breakdown:
        return _score(fallback)

    total = 0.0
    used = 0.0
    for item in breakdown:
        weight = weights.get(item.label)
        if weight is not None:
            total += item.score * weight
            used += weight

    if used <= 0:
        return _score(fallback)
    return _score(total / used)


def _result_from_data(data: Dict[str, Any], weights: Optional[Dict[str, float]] = None) -> ATSResult:
    raw_breakdown = listify(data.get("breakdown"))
    breakdown = [
        CategoryScore(
            label=str(b.get("label", "Category")).strip() or "Category",
            score=_score(b.get("score")),
            note=str(b.get("note", "")).strip(),
        )
        for b in raw_breakdown
        if isinstance(b, dict)
    ]

    raw_improvements = listify(data.get("improvements"))
    improvements = [
        Improvement(
            priority=str(i.get("priority", "medium")).lower().strip() or "medium",
            action=str(i.get("action", "")).strip(),
            impact=str(i.get("impact", "")).strip(),
        )
        for i in raw_improvements
        if isinstance(i, dict)
    ]

    overall = _score(data.get("overall_score"))
    if weights:
        overall = _weighted_overall(breakdown, weights, overall)

    return ATSResult(
        overall_score=overall,
        breakdown=breakdown,
        matched_keywords=[str(x).strip() for x in listify(data.get("matched_keywords")) if str(x).strip()],
        missing_keywords=[str(x).strip() for x in listify(data.get("missing_keywords")) if str(x).strip()],
        strengths=[str(x).strip() for x in listify(data.get("strengths")) if str(x).strip()],
        improvements=[i for i in improvements if i.action or i.impact],
    )


def _load_model_json_or_repair(
    raw: str,
    client: Groq,
    model: str,
    schema_hint: str,
    context: str,
) -> Dict[str, Any]:
    """Parse JSON; if parsing fails, repair once with the model."""
    try:
        return parse_json_object(raw, context)
    except ValueError:
        return repair_json_with_model(raw, client, model, schema_hint, context)


# ── Deterministic fallbacks so the UI never breaks on malformed model JSON ──

def _has_any(text: str, terms: List[str]) -> bool:
    lower = text.lower()
    return any(term in lower for term in terms)


def _extract_basic_keywords(text: str, limit: int = 18) -> List[str]:
    """Small keyword extractor used only as fallback, not as the primary AI result."""
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-/]{2,}\b", text)
    stop = {
        "and", "the", "for", "with", "you", "your", "our", "are", "will", "this", "that",
        "from", "have", "has", "job", "role", "work", "team", "skills", "experience",
        "candidate", "responsibilities", "requirements", "preferred", "required", "ability",
        "using", "use", "including", "such", "their", "they", "them", "about", "into",
    }
    freq: Dict[str, int] = {}
    original: Dict[str, str] = {}
    for word in words:
        key = word.lower().strip(".-/")
        if len(key) < 3 or key in stop:
            continue
        freq[key] = freq.get(key, 0) + 1
        original.setdefault(key, word.strip(".,;:"))

    ranked = sorted(freq, key=lambda k: (-freq[k], k))
    return [original[k] for k in ranked[:limit]]


def _fallback_resume_ats(resume_text: str) -> ATSResult:
    text = resume_text or ""
    lower = text.lower()
    word_count = len(re.findall(r"\b\w+\b", text))
    bullets = len(re.findall(r"(?m)^\s*(?:[-•*]|\d+[.)])\s+", text))

    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text))
    has_phone = bool(re.search(r"(?:\+?\d[\d\s().-]{7,}\d)", text))
    has_link = _has_any(lower, ["linkedin", "github", "portfolio", "behance", "website"])

    section_terms = {
        "Summary": ["summary", "profile", "objective", "professional summary"],
        "Skills": ["skills", "technical skills", "technologies"],
        "Experience": ["experience", "employment", "work history", "projects"],
        "Education": ["education", "degree", "university", "college"],
    }
    present_sections = [name for name, terms in section_terms.items() if _has_any(lower, terms)]

    has_metrics = bool(re.search(r"\b\d+(?:\.\d+)?\s*(?:%|percent|x|k|m|hours|days|users|clients|projects|revenue)\b", lower))
    has_action_verbs = _has_any(lower, [
        "built", "developed", "implemented", "designed", "led", "created", "improved", "optimized",
        "managed", "delivered", "automated", "integrated", "launched", "reduced", "increased",
    ])

    formatting_score = 90 if 250 <= word_count <= 900 else (75 if word_count > 120 else 50)
    if "|" in text or "\t" in text:
        formatting_score -= 8
    contact_score = (45 if has_email else 0) + (35 if has_phone else 0) + (20 if has_link else 0)
    completeness_score = int((len(present_sections) / len(section_terms)) * 100)
    experience_score = 45 + min(25, bullets * 3) + (15 if has_metrics else 0) + (15 if has_action_verbs else 0)
    skills_score = 85 if "skills" in lower and ("," in text or "\n" in text) else (65 if "skills" in lower else 40)

    breakdown = [
        CategoryScore("Formatting & Parseability", _score(formatting_score), "Estimated from resume length, plain-text flow, and ATS-safe layout signals."),
        CategoryScore("Contact & Header", _score(contact_score), "Estimated from email, phone, and professional link availability."),
        CategoryScore("Section Completeness", _score(completeness_score), f"Detected sections: {', '.join(present_sections) or 'none clearly detected'}."),
        CategoryScore("Experience Quality", _score(experience_score), "Estimated from bullet usage, action verbs, and measurable outcomes."),
        CategoryScore("Skills Readability", _score(skills_score), "Estimated from whether skills are clearly labelled and readable."),
    ]
    overall = _weighted_overall(breakdown, RESUME_ATS_WEIGHTS, 0)

    matched = []
    if has_email and has_phone:
        matched.append("complete contact details")
    if bullets:
        matched.append("bullet-based experience")
    if has_metrics:
        matched.append("measurable achievements")
    if present_sections:
        matched.extend([f"{s} section" for s in present_sections[:4]])

    missing = []
    if not has_link:
        missing.append("LinkedIn/GitHub/portfolio link")
    if "Summary" not in present_sections:
        missing.append("professional summary")
    if "Skills" not in present_sections:
        missing.append("dedicated skills section")
    if not has_metrics:
        missing.append("quantified achievements")

    return ATSResult(
        overall_score=overall,
        breakdown=breakdown,
        matched_keywords=matched or ["basic resume text detected"],
        missing_keywords=missing or ["no major structural gaps detected by fallback scoring"],
        strengths=[
            "Resume text was parsed successfully.",
            "The fallback scorer could estimate structure without crashing the app.",
            "Use the improvement list to strengthen ATS readability.",
        ],
        improvements=[
            Improvement("high", "Add or strengthen a professional summary if it is missing.", "ATS and recruiters quickly understand the candidate profile."),
            Improvement("high", "Keep a clearly labelled Skills section with searchable tools and technologies.", "Improves keyword parsing and recruiter scanning."),
            Improvement("medium", "Rewrite experience bullets with action verbs and measurable outcomes.", "Increases resume quality and makes achievements clearer."),
            Improvement("medium", "Add LinkedIn, GitHub, portfolio, or relevant profile links where applicable.", "Improves contact completeness and credibility."),
            Improvement("low", "Avoid tables, columns, icons, and graphics-heavy formatting.", "Plain text layouts parse more reliably in ATS tools."),
        ],
    )


def _fallback_job_match(resume_text: str, jd_text: str) -> ATSResult:
    resume_lower = (resume_text or "").lower()
    jd_keywords = _extract_basic_keywords(jd_text or "", limit=24)
    matched = [kw for kw in jd_keywords if kw.lower() in resume_lower]
    missing = [kw for kw in jd_keywords if kw.lower() not in resume_lower]

    keyword_score = _score((len(matched) / max(1, len(jd_keywords))) * 100)
    has_resume_projects = _has_any(resume_lower, ["experience", "project", "internship", "employment", "work"])
    has_resume_skills = _has_any(resume_lower, ["skills", "technologies", "tools", "languages"])
    has_resume_summary = _has_any(resume_lower, ["summary", "profile", "objective"])

    required_score = keyword_score
    experience_score = min(100, keyword_score + (20 if has_resume_projects else 0))
    responsibility_score = min(100, keyword_score + 10)
    completeness_score = (35 if has_resume_summary else 0) + (35 if has_resume_skills else 0) + (30 if has_resume_projects else 0)

    breakdown = [
        CategoryScore("Keyword Match", keyword_score, f"Fallback detected {len(matched)} of {len(jd_keywords)} important JD terms in the resume."),
        CategoryScore("Required Skills Coverage", required_score, "Estimated from overlap between JD terms and resume text."),
        CategoryScore("Experience Relevance", experience_score, "Estimated from keyword overlap plus experience/project section presence."),
        CategoryScore("Responsibility Alignment", responsibility_score, "Estimated from JD responsibility terminology found in the resume."),
        CategoryScore("Resume Completeness", completeness_score, "Estimated from summary, skills, and experience/project sections."),
    ]
    overall = _weighted_overall(breakdown, JOB_MATCH_WEIGHTS, keyword_score)

    return ATSResult(
        overall_score=overall,
        breakdown=breakdown,
        matched_keywords=matched[:12] or ["no strong JD keyword overlap detected"],
        missing_keywords=missing[:12] or ["no major JD keyword gaps detected by fallback scoring"],
        strengths=[
            f"Matched {len(matched)} important JD terms.",
            "Resume and job description were parsed successfully.",
            "Fallback analysis prevented the app from failing on malformed model JSON.",
        ],
        improvements=[
            Improvement("high", "Add missing JD keywords only where they are truthful.", "Missing role-specific terms directly lower the match score."),
            Improvement("high", "Mirror the JD's required skills in the summary and skills section when you genuinely have them.", "ATS systems often scan these areas first."),
            Improvement("medium", "Reorder experience bullets so the most relevant work appears first.", "Recruiters see role fit faster."),
            Improvement("medium", "Add evidence for missing responsibilities through existing projects or work, only if true.", "Keyword presence is stronger when backed by context."),
            Improvement("low", "Keep formatting simple and ATS-safe after tailoring.", "Parsing quality supports the final match score."),
        ],
    )


# ── Public scoring functions ────────────────────────────────────────────────

def score_resume_ats(
    resume_text: str,
    client: Groq,
    model: str = "llama-3.3-70b-versatile",
) -> ATSResult:
    """
    Resume-only ATS score.
    This does NOT need a job description. It evaluates formatting, structure,
    section completeness, contact info, bullets, and skills readability.
    """

    prompt = f"""You are an expert ATS (Applicant Tracking System) resume auditor.
Evaluate ONLY the resume below. Do not compare it to any job description.

Return ONLY one valid JSON object. Do not use markdown fences. Do not add text before or after JSON.
Every object and array must be closed correctly. Do not use trailing commas.
Use exactly this schema:
{RESUME_ATS_SCHEMA}

Scoring criteria:
- Formatting & Parseability (25%): Plain text flow, no table/graphics dependency, readable order, ATS-safe layout.
- Contact & Header (15%): Name, email, phone, location, LinkedIn/portfolio/GitHub if relevant.
- Section Completeness (25%): Summary, skills, experience/projects, education, certifications where relevant.
- Experience Quality (20%): Bullet clarity, action verbs, measurable outcomes, dates, company/project context.
- Skills Readability (15%): Skills are grouped, specific, searchable, and not buried in paragraphs.

Rules:
- overall_score = weighted average of the five breakdown scores.
- matched_keywords must contain ATS-positive resume signals, not JD keywords.
- missing_keywords must contain missing/weak resume elements, not JD keywords.
- improvements: 5-7 concrete items total.
- Be practical and specific.

RESUME:
{resume_text}"""

    raw = chat_completion_text(
        client=client,
        model=model,
        messages=[
            {"role": "system", "content": "Return only syntactically valid JSON for the requested schema."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=2200,
        temperature=0.0,
        json_mode=True,
    )

    try:
        data = _load_model_json_or_repair(raw, client, model, RESUME_ATS_SCHEMA, "resume-only ATS scoring")
        result = _result_from_data(data, RESUME_ATS_WEIGHTS)
        return result if result.breakdown else _fallback_resume_ats(resume_text)
    except Exception:
        # Do not break the user flow for a formatting mistake in model output.
        return _fallback_resume_ats(resume_text)


def score_job_match(
    resume_text: str,
    jd_text: str,
    client: Groq,
    model: str = "llama-3.3-70b-versatile",
) -> ATSResult:
    """
    Score a resume against a job description and return a structured match report.
    This is the JD-based workflow: match %, missing keywords/skills, and gap analysis.
    """

    prompt = f"""You are an expert recruiter, ATS analyst, and resume coach.
Score how well the resume matches the job description.

Return ONLY one valid JSON object. Do not use markdown fences. Do not add text before or after JSON.
Every object and array must be closed correctly. Do not use trailing commas.
Use exactly this schema:
{JOB_MATCH_SCHEMA}

Scoring criteria:
- Keyword Match (25%): Exact JD terms, role title phrases, tools, technologies, methods, domain terms.
- Required Skills Coverage (25%): Required and preferred skills represented truthfully in the resume.
- Experience Relevance (25%): Candidate work/projects align with role responsibilities and seniority.
- Responsibility Alignment (15%): Resume bullets mirror the tasks and outcomes expected in the JD.
- Resume Completeness (10%): Standard resume sections are present and support the application.

Rules:
- overall_score = weighted average of the five breakdown scores.
- matched_keywords: exact phrases from the JD that appear in the resume, not generic single words.
- missing_keywords: max 12, ranked by score impact.
- improvements must explain why the score is low and where the candidate is lacking.
- Do not suggest inventing experience. Say "add only if true" where a gap requires evidence.

JOB DESCRIPTION:
{jd_text}

RESUME:
{resume_text}"""

    raw = chat_completion_text(
        client=client,
        model=model,
        messages=[
            {"role": "system", "content": "Return only syntactically valid JSON for the requested schema."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=2400,
        temperature=0.0,
        json_mode=True,
    )

    try:
        data = _load_model_json_or_repair(raw, client, model, JOB_MATCH_SCHEMA, "job match scoring")
        result = _result_from_data(data, JOB_MATCH_WEIGHTS)
        return result if result.breakdown else _fallback_job_match(resume_text, jd_text)
    except Exception:
        # Do not break the user flow for a formatting mistake in model output.
        return _fallback_job_match(resume_text, jd_text)


# Backward-compatible alias for older imports/calls.
def score_resume(
    resume_text: str,
    jd_text: str,
    client: Groq,
    model: str = "llama-3.3-70b-versatile",
) -> ATSResult:
    return score_job_match(resume_text, jd_text, client, model)
