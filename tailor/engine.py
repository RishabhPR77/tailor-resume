"""
engine.py — Core tailoring engine using Groq.
Goal: produce a resume optimised for both human readers AND ATS systems.
Grounding rule: only use facts from the master resume — never hallucinate.
"""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from groq import Groq
else:
    Groq = Any
from tailor.analyzer import JDAnalysis
from tailor.json_utils import chat_completion_text, parse_json_object

GROUNDING = (
    "CRITICAL: Only use facts, experiences, skills, and achievements explicitly "
    "present in the master resume. Do NOT invent, add, or embellish anything. "
    "Reframe and reprioritise — never fabricate."
)

ATS_GOAL = (
    "ATS OPTIMISATION GOAL: The output resume must score as high as possible on "
    "Applicant Tracking Systems. This means: (1) use exact keyword phrases from the JD "
    "verbatim where truthfully applicable, (2) place the most critical keywords in the "
    "summary and first bullet of each role, (3) avoid tables, columns, graphics, or "
    "special characters that ATS parsers choke on, (4) spell out acronyms at least once "
    "(e.g. 'Machine Learning (ML)'), and (5) ensure every required skill from the JD "
    "appears somewhere in the resume if the candidate has that skill."
)


def tailor_resume(resume_text: str, jd: JDAnalysis, client: Groq,
                  model: str = "llama-3.3-70b-versatile",
                  progress_cb=None) -> dict:
    """
    Full ATS-optimised tailoring pipeline.
    progress_cb(step: str) is called at each step for UI live updates.
    """
    def _cb(msg):
        if progress_cb:
            progress_cb(msg)

    _cb("Parsing resume into sections…")
    sections = _parse_sections(resume_text, client, model)

    _cb("Writing ATS-optimised summary…")
    summary = _tailor_summary(sections.get("summary", ""), jd, resume_text, client, model)

    _cb("Reprioritising & keyword-optimising experience…")
    experience = _tailor_experience(sections.get("experience", ""), jd, client, model)

    _cb("Curating ATS-friendly skills section…")
    skills = _tailor_skills(sections.get("skills", ""), jd, client, model)

    _cb("Finalising tailored resume ✓")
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
    return chat_completion_text(
        client=client,
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0.2,
        json_mode=False,
    )


def _parse_sections(resume_text: str, client: Groq, model: str) -> dict:
    schema = """{
  "name": "candidate full name",
  "contact": "email, phone, LinkedIn, location on one line",
  "summary": "professional summary paragraph(s)",
  "experience": "full work experience — preserve all bullets verbatim",
  "skills": "skills section content",
  "education": "education section content",
  "other": "certifications, projects, awards, anything else"
}"""
    prompt = f"""Parse the resume into JSON sections. Return ONLY one valid JSON object.
Do not use markdown fences. Do not add explanation.
Use exactly this schema:
{schema}

Rules: preserve original text faithfully. Empty string if section missing.

RESUME:
{resume_text}"""

    try:
        raw = chat_completion_text(
            client=client,
            model=model,
            messages=[
                {"role": "system", "content": "Return only syntactically valid JSON for the requested schema."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=4000,
            temperature=0.0,
            json_mode=True,
        )
        data = parse_json_object(raw, "resume section parsing")
        return {
            "name": str(data.get("name", "") or ""),
            "contact": str(data.get("contact", "") or ""),
            "summary": str(data.get("summary", "") or ""),
            "experience": str(data.get("experience", "") or resume_text),
            "skills": str(data.get("skills", "") or ""),
            "education": str(data.get("education", "") or ""),
            "other": str(data.get("other", "") or ""),
        }
    except Exception:
        return {"name": "", "contact": "", "summary": "", "experience": resume_text,
                "skills": "", "education": "", "other": ""}


def _tailor_summary(summary, jd, full_resume, client, model):
    prompt = f"""You are a professional resume writer and ATS optimisation expert.
Rewrite the professional summary to maximise both ATS score and recruiter impact for this specific role.

{GROUNDING}
{ATS_GOAL}

TARGET ROLE: {jd.role_title} at {jd.company or "the company"} ({jd.seniority} level)
TONE: {jd.tone}
JOB SUMMARY: {jd.summary}
ATS KEYWORDS TO EMBED (use verbatim where truthful): {", ".join(jd.must_include_keywords[:10])}
KEY RESPONSIBILITIES: {"; ".join(jd.responsibilities[:3])}

ORIGINAL SUMMARY:
{summary or "(none — write one based on the full resume below)"}

FULL RESUME (context only):
{full_resume[:2500]}

Instructions:
- 2-4 sentences, 60-90 words.
- Open with candidate's title/identity, then value prop, then direct fit for this role.
- Embed at least 4-5 ATS keywords verbatim and naturally — front-load the most important.
- Match {jd.tone} tone.
- Output ONLY the summary text, no labels, no explanation."""

    return _call(client, model, prompt, max_tokens=300)


def _tailor_experience(experience, jd, client, model):
    if not experience:
        return ""
    prompt = f"""You are a professional resume writer and ATS optimisation expert.
Rewrite the work experience section to maximise ATS score and relevance for this target role.

{GROUNDING}
{ATS_GOAL}

TARGET ROLE: {jd.role_title} ({jd.seniority} level)
REQUIRED SKILLS: {", ".join(jd.required_skills[:10])}
ATS KEYWORDS (embed verbatim where truthful): {", ".join(jd.must_include_keywords)}
RESPONSIBILITIES TO MIRROR: {"; ".join(jd.responsibilities)}

ORIGINAL EXPERIENCE:
{experience}

Instructions:
- Keep ALL job titles, companies, and dates EXACTLY as written — never alter these.
- Within each role, reorder bullets: most JD-relevant first.
- Rewrite bullets with strong action verbs and quantified impact where original data supports it.
- Embed ATS keywords verbatim and naturally — especially in the first 1-2 bullets of each role.
- Spell out any acronyms at least once per section.
- Remove or compress bullets clearly irrelevant to this role.
- No tables, no columns, no special characters — plain ATS-safe text only.
Output ONLY the rewritten experience section."""

    return _call(client, model, prompt, max_tokens=3000)


def _tailor_skills(skills, jd, client, model):
    prompt = f"""You are a professional resume writer and ATS optimisation expert.
Curate the skills section to maximise ATS keyword match for this role.

{GROUNDING}
{ATS_GOAL}

TARGET ROLE: {jd.role_title}
REQUIRED SKILLS (must appear if present in original): {", ".join(jd.required_skills)}
PREFERRED SKILLS (include if present): {", ".join(jd.preferred_skills)}
ATS KEYWORDS: {", ".join(jd.must_include_keywords)}

ORIGINAL SKILLS:
{skills or "(none)"}

Instructions:
- Only include skills present in the original — never add new ones.
- Order: required skills first, preferred second, others last.
- Use the exact same spelling/casing as the JD uses (e.g. if JD says "PostgreSQL" not "Postgres").
- Spell out acronyms at least once (e.g. "Natural Language Processing (NLP)").
- Preserve any category structure (Languages, Tools, etc.).
Output ONLY the rewritten skills section."""

    return _call(client, model, prompt, max_tokens=600)
