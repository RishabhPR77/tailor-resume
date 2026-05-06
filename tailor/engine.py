"""
tailor.py — Core tailoring engine using Groq.
Grounding rule: only use facts from the master resume — never hallucinate.
"""

import json
from groq import Groq
from tailor.analyzer import JDAnalysis  # noqa: E402

GROUNDING = (
    "CRITICAL: Only use facts, experiences, skills, and achievements explicitly "
    "present in the master resume. Do NOT invent, add, or embellish anything. "
    "Reframe and reprioritise — never fabricate."
)


def tailor_resume(resume_text: str, jd: JDAnalysis, client: Groq,
                  model: str = "llama-3.3-70b-versatile",
                  progress_cb=None) -> dict:
    """
    Full tailoring pipeline. progress_cb(step: str) is called for UI updates.
    Returns dict with keys: name, contact, summary, experience, skills, education, other
    """
    def _cb(msg):
        if progress_cb:
            progress_cb(msg)

    _cb("Parsing resume sections…")
    sections = _parse_sections(resume_text, client, model)

    _cb("Rewriting professional summary…")
    summary = _tailor_summary(sections.get("summary", ""), jd, resume_text, client, model)

    _cb("Reprioritising experience bullets…")
    experience = _tailor_experience(sections.get("experience", ""), jd, client, model)

    _cb("Curating skills section…")
    skills = _tailor_skills(sections.get("skills", ""), jd, client, model)

    _cb("Done ✓")
    return {
        "name": sections.get("name", ""),
        "contact": sections.get("contact", ""),
        "summary": summary,
        "experience": experience,
        "skills": skills,
        "education": sections.get("education", ""),
        "other": sections.get("other", ""),
        "_jd": jd,
    }


def _call(client, model, prompt, max_tokens=3000):
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0.2,
    )
    return resp.choices[0].message.content.strip()


def _strip_fences(text):
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1] if len(parts) > 1 else text
        if text.startswith("json"):
            text = text[4:]
    return text.strip()


def _parse_sections(resume_text: str, client: Groq, model: str) -> dict:
    prompt = f"""Parse the resume into JSON sections. Return ONLY valid JSON with these exact keys:
{{
  "name": "candidate full name",
  "contact": "email, phone, LinkedIn, location on one line",
  "summary": "professional summary paragraph(s)",
  "experience": "full work experience — preserve all bullets verbatim",
  "skills": "skills section content",
  "education": "education section content",
  "other": "certifications, projects, awards, anything else"
}}

Rules: preserve original text faithfully. Empty string if section missing. No markdown fences.

RESUME:
{resume_text}"""

    raw = _call(client, model, prompt, max_tokens=4000)
    raw = _strip_fences(raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"name": "", "contact": "", "summary": "", "experience": resume_text,
                "skills": "", "education": "", "other": ""}


def _tailor_summary(summary, jd, full_resume, client, model):
    prompt = f"""You are a professional resume writer. Rewrite the professional summary for this target job.

{GROUNDING}

TARGET: {jd.role_title} at {jd.company or "the company"} ({jd.seniority} level)
TONE: {jd.tone}
JOB SUMMARY: {jd.summary}
MUST-INCLUDE KEYWORDS: {", ".join(jd.must_include_keywords[:8])}
KEY RESPONSIBILITIES: {"; ".join(jd.responsibilities[:3])}

ORIGINAL SUMMARY:
{summary or "(none — write one based on the full resume below)"}

FULL RESUME (context only):
{full_resume[:2500]}

Write 2-4 sentences, 60-90 words. Lead with candidate identity → value proposition → fit.
Naturally include 3-5 keywords. Match {jd.tone} tone.
Output ONLY the summary text."""

    return _call(client, model, prompt, max_tokens=300)


def _tailor_experience(experience, jd, client, model):
    if not experience:
        return ""
    prompt = f"""You are a professional resume writer. Rewrite the work experience section for this target role.

{GROUNDING}

TARGET: {jd.role_title} ({jd.seniority} level)
REQUIRED SKILLS: {", ".join(jd.required_skills[:10])}
MUST-INCLUDE KEYWORDS: {", ".join(jd.must_include_keywords)}
RESPONSIBILITIES TO ECHO: {"; ".join(jd.responsibilities)}

ORIGINAL EXPERIENCE:
{experience}

Instructions:
- Keep ALL job titles, companies, dates EXACTLY as-is — never change these.
- Reorder bullets within each role: most relevant to this JD first.
- Rewrite bullets with strong action verbs; quantify where original data supports it.
- Weave in must-include keywords naturally and truthfully.
- Remove or minimise bullets clearly irrelevant to this role.
- Preserve company/title/date/bullets structure.
Output ONLY the rewritten experience section."""

    return _call(client, model, prompt, max_tokens=3000)


def _tailor_skills(skills, jd, client, model):
    prompt = f"""Curate the skills section for this target role.

{GROUNDING}

TARGET: {jd.role_title}
REQUIRED (prioritise): {", ".join(jd.required_skills)}
PREFERRED (include if present): {", ".join(jd.preferred_skills)}

ORIGINAL SKILLS:
{skills or "(none)"}

Keep only skills from the original. Required first, preferred second, others last.
Preserve any category structure. Output ONLY the rewritten skills section."""

    return _call(client, model, prompt, max_tokens=500)