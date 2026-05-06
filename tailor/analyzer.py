"""
analyzer.py — Extract structured insights from a job description using Groq.
"""

import json
from dataclasses import dataclass, field
from typing import List
from groq import Groq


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


def analyze_jd(jd_text: str, client: Groq, model: str = "llama-3.3-70b-versatile") -> JDAnalysis:
    prompt = f"""You are an expert recruiter and resume coach. Analyze the job description and return a JSON object with exactly these keys:

{{
  "role_title": "exact job title",
  "company": "company name or empty string",
  "seniority": "one of: junior | mid | senior | lead | staff | unknown",
  "required_skills": ["must-have skills and technologies"],
  "preferred_skills": ["nice-to-have skills"],
  "must_include_keywords": ["8-15 ATS keywords — exact phrases from the JD"],
  "responsibilities": ["top 5 core responsibilities, each under 15 words"],
  "tone": "one of: formal | startup | technical | creative | corporate",
  "summary": "2-sentence plain-English summary of what this role needs"
}}

Rules:
- Return ONLY valid JSON, no markdown fences, no explanation.
- must_include_keywords: exact phrases the ATS will scan for.
- Skills should be concrete (e.g. "Python", "React") not vague ("communication skills").

JOB DESCRIPTION:
{jd_text}"""

    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1500,
        temperature=0.1,
    )

    raw = resp.choices[0].message.content.strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model returned invalid JSON: {e}\n\nRaw:\n{raw}")

    return JDAnalysis(
        role_title=data.get("role_title", ""),
        company=data.get("company", ""),
        seniority=data.get("seniority", "unknown"),
        required_skills=data.get("required_skills", []),
        preferred_skills=data.get("preferred_skills", []),
        must_include_keywords=data.get("must_include_keywords", []),
        responsibilities=data.get("responsibilities", []),
        tone=data.get("tone", "formal"),
        summary=data.get("summary", ""),
    )