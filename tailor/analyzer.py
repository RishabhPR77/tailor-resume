"""
analyzer.py — Extract structured insights from a job description using Groq.

The Groq response is parsed defensively so one malformed JSON character does not
break the tailoring workflow.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List

if TYPE_CHECKING:
    from groq import Groq
else:
    Groq = Any

from tailor.json_utils import chat_completion_text, listify, parse_json_object, repair_json_with_model


@dataclass
class JDAnalysis:
    role_title: str = ""
    company: str = ""
    seniority: str = ""
    required_skills: List[str] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    must_include_keywords: List[str] = field(default_factory=list)
    responsibilities: List[str] = field(default_factory=list)
    tone: str = ""
    summary: str = ""


JD_SCHEMA = """{
  "role_title": "exact job title",
  "company": "company name or empty string",
  "seniority": "junior | mid | senior | lead | staff | unknown",
  "required_skills": [],
  "preferred_skills": [],
  "must_include_keywords": [],
  "responsibilities": [],
  "tone": "formal | startup | technical | creative | corporate",
  "summary": "2-sentence role summary"
}"""


COMMON_SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "React", "Next.js", "Node.js",
    "Express", "Django", "Flask", "SQL", "MySQL", "PostgreSQL", "MongoDB", "AWS",
    "Azure", "GCP", "Docker", "Kubernetes", "Git", "REST", "GraphQL", "HTML",
    "CSS", "Tailwind", "Machine Learning", "Data Analysis", "Excel", "Power BI",
]


def _safe_list(value: Any, limit: int = 20) -> List[str]:
    return [str(x).strip() for x in listify(value) if str(x).strip()][:limit]


def _guess_role_title(jd_text: str) -> str:
    for line in jd_text.splitlines()[:12]:
        clean = line.strip(" -:|\t")
        if 4 <= len(clean) <= 80 and re.search(r"\b(engineer|developer|analyst|manager|designer|intern|specialist|consultant|architect|lead)\b", clean, re.I):
            return clean
    return "Target Role"


def _extract_keywords(jd_text: str, limit: int = 15) -> List[str]:
    lower = jd_text.lower()
    found = [skill for skill in COMMON_SKILLS if skill.lower() in lower]

    words = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-/]{2,}\b", jd_text)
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

    ranked = [original[k] for k in sorted(freq, key=lambda k: (-freq[k], k))]
    merged = []
    for item in found + ranked:
        if item.lower() not in {x.lower() for x in merged}:
            merged.append(item)
        if len(merged) >= limit:
            break
    return merged


def _fallback_analysis(jd_text: str) -> JDAnalysis:
    keywords = _extract_keywords(jd_text)
    responsibilities = []
    for line in jd_text.splitlines():
        clean = line.strip(" -•*\t")
        if 8 <= len(clean) <= 120 and re.search(r"\b(develop|build|manage|design|implement|analyze|create|support|maintain|collaborate|lead)\b", clean, re.I):
            responsibilities.append(clean)
        if len(responsibilities) >= 5:
            break

    return JDAnalysis(
        role_title=_guess_role_title(jd_text),
        company="",
        seniority="unknown",
        required_skills=keywords[:10],
        preferred_skills=keywords[10:15],
        must_include_keywords=keywords[:15],
        responsibilities=responsibilities or ["Align resume experience with the job description requirements"],
        tone="formal",
        summary="The role requires relevant skills, experience, and clear evidence aligned to the job description.",
    )


def _analysis_from_data(data: Dict[str, Any]) -> JDAnalysis:
    return JDAnalysis(
        role_title=str(data.get("role_title", "") or "").strip(),
        company=str(data.get("company", "") or "").strip(),
        seniority=str(data.get("seniority", "unknown") or "unknown").strip(),
        required_skills=_safe_list(data.get("required_skills")),
        preferred_skills=_safe_list(data.get("preferred_skills")),
        must_include_keywords=_safe_list(data.get("must_include_keywords"), limit=25),
        responsibilities=_safe_list(data.get("responsibilities"), limit=10),
        tone=str(data.get("tone", "formal") or "formal").strip(),
        summary=str(data.get("summary", "") or "").strip(),
    )


def analyze_jd(jd_text: str, client: Groq, model: str = "llama-3.3-70b-versatile") -> JDAnalysis:
    prompt = f"""You are an expert recruiter and resume coach.
Analyze the job description and return ONLY one valid JSON object. Do not use markdown fences. Do not add explanation.
Every object and array must be closed correctly. Do not use trailing commas.
Use exactly this schema:
{JD_SCHEMA}

Rules:
- must_include_keywords: 8-15 exact phrases the ATS will scan for.
- Skills should be concrete, e.g. "Python", "React", not vague phrases like "communication skills".
- responsibilities: top 5 core responsibilities, each under 15 words.

JOB DESCRIPTION:
{jd_text}"""

    try:
        raw = chat_completion_text(
            client=client,
            model=model,
            messages=[
                {"role": "system", "content": "Return only syntactically valid JSON for the requested schema."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=1600,
            temperature=0.0,
            json_mode=True,
        )
        try:
            data = parse_json_object(raw, "JD analysis")
        except ValueError:
            data = repair_json_with_model(raw, client, model, JD_SCHEMA, "JD analysis", max_tokens=1600)

        result = _analysis_from_data(data)
        if not result.must_include_keywords and not result.required_skills:
            return _fallback_analysis(jd_text)
        return result
    except Exception:
        return _fallback_analysis(jd_text)
