"""
app.py — Resume Tailor  |  Streamlit UI  |  Powered by Groq
"""

import os
import io
import time
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Resume Tailor",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Hero header */
.hero {
    background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    border-radius: 16px;
    padding: 2.5rem 2.5rem 2rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    top: -40px; right: -40px;
    width: 200px; height: 200px;
    background: radial-gradient(circle, rgba(120,80,255,0.25) 0%, transparent 70%);
    border-radius: 50%;
}
.hero-title {
    font-family: 'DM Serif Display', serif;
    font-size: 2.6rem;
    color: #ffffff;
    margin: 0 0 0.4rem;
    line-height: 1.1;
}
.hero-title span { color: #a78bfa; }
.hero-sub {
    font-size: 1rem;
    color: rgba(255,255,255,0.65);
    margin: 0;
    font-weight: 300;
}

/* Step badges */
.step-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background: rgba(167,139,250,0.12);
    border: 1px solid rgba(167,139,250,0.3);
    border-radius: 99px;
    padding: 0.25rem 0.75rem;
    font-size: 0.78rem;
    color: #a78bfa;
    font-weight: 500;
    margin-bottom: 0.6rem;
}

/* Section card */
.section-card {
    background: #1a1a2e;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1rem;
}
.section-card h4 {
    color: #a78bfa;
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin: 0 0 0.75rem;
}
.section-card pre {
    white-space: pre-wrap;
    font-family: 'DM Sans', sans-serif;
    font-size: 0.9rem;
    color: #e2e8f0;
    margin: 0;
    line-height: 1.65;
}

/* Keyword pills */
.kw-pill {
    display: inline-block;
    background: rgba(167,139,250,0.15);
    border: 1px solid rgba(167,139,250,0.35);
    color: #c4b5fd;
    border-radius: 99px;
    padding: 0.15rem 0.65rem;
    font-size: 0.78rem;
    margin: 0.15rem;
}

/* Skill pills */
.skill-pill {
    display: inline-block;
    background: rgba(52,211,153,0.12);
    border: 1px solid rgba(52,211,153,0.3);
    color: #6ee7b7;
    border-radius: 99px;
    padding: 0.15rem 0.65rem;
    font-size: 0.78rem;
    margin: 0.15rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0f0c1e;
    border-right: 1px solid rgba(255,255,255,0.06);
}
[data-testid="stSidebar"] label {
    color: rgba(255,255,255,0.75) !important;
    font-size: 0.85rem;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #7c3aed, #a855f7) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 1rem !important;
    padding: 0.65rem 2rem !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.88 !important; }

/* Download buttons */
.stDownloadButton > button {
    background: rgba(167,139,250,0.12) !important;
    color: #a78bfa !important;
    border: 1px solid rgba(167,139,250,0.4) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-family: 'DM Sans', sans-serif !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    border: 1.5px dashed rgba(167,139,250,0.4) !important;
    border-radius: 10px !important;
    background: rgba(167,139,250,0.04) !important;
}

/* Progress text */
.progress-row {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.4rem 0;
    font-size: 0.9rem;
    color: #cbd5e1;
}
.progress-row .dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: #a78bfa;
    flex-shrink: 0;
    animation: pulse 1.2s ease-in-out infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.4; transform: scale(0.7); }
}
.done-row {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.4rem 0;
    font-size: 0.9rem;
    color: #6ee7b7;
}

/* JD analysis table */
.analysis-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
    margin: 1rem 0;
}
.analysis-cell {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 10px;
    padding: 0.75rem 1rem;
}
.analysis-cell .label {
    font-size: 0.72rem;
    color: #94a3b8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.3rem;
}
.analysis-cell .value {
    font-size: 0.92rem;
    color: #e2e8f0;
    font-weight: 500;
}

/* Divider */
hr { border-color: rgba(255,255,255,0.07) !important; }

/* Expanders */
[data-testid="stExpander"] {
    border: 1px solid rgba(255,255,255,0.08) !important;
    border-radius: 10px !important;
    background: #12111e !important;
}

/* General text */
p, li { color: #cbd5e1; }
h1, h2, h3 { color: #f1f5f9; }

/* Success box */
.success-box {
    background: rgba(52,211,153,0.1);
    border: 1px solid rgba(52,211,153,0.3);
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin: 1rem 0;
}
.success-box p { color: #6ee7b7; margin: 0; font-weight: 500; }
</style>
""", unsafe_allow_html=True)


# ── Imports ───────────────────────────────────────────────────────────────────
from tailor.parser import parse_resume, parse_jd
from tailor.analyzer import analyze_jd
from tailor.engine import tailor_resume
from tailor.exporter import export_text, export_docx, generate_output_name


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")

    api_key = st.text_input(
        "Groq API Key",
        value=os.getenv("GROQ_API_KEY", ""),
        type="password",
        placeholder="gsk_...",
        help="Get your free key at console.groq.com",
    )

    model = st.selectbox(
        "Model",
        options=[
            "llama-3.3-70b-versatile",
            "llama3-70b-8192",
            "mixtral-8x7b-32768",
            "gemma2-9b-it",
        ],
        index=0,
        help="llama-3.3-70b-versatile gives the best results.",
    )

    st.markdown("---")
    st.markdown("### 📋 How it works")
    st.markdown("""
1. Upload your **master resume**
2. Paste the **job description**
3. Click **Tailor Resume**
4. Download your tailored resume

The AI rewrites your summary, reprioritises experience bullets, and curates your skills — using only facts from your original resume.
""")
    st.markdown("---")
    st.caption("Powered by [Groq](https://groq.com) · Built with Streamlit")


# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <p class="hero-title">Resume <span>Tailor</span></p>
    <p class="hero-sub">Drop in your master resume + a job description → get a perfectly tailored resume in seconds, powered by Groq's fast inference.</p>
</div>
""", unsafe_allow_html=True)


# ── Input section ─────────────────────────────────────────────────────────────
col1, col2 = st.columns(2, gap="large")

with col1:
    st.markdown('<div class="step-badge">📄 Step 1 — Master Resume</div>', unsafe_allow_html=True)
    resume_file = st.file_uploader(
        "Upload your master resume",
        type=["pdf", "docx", "txt"],
        label_visibility="collapsed",
    )
    if resume_file:
        st.success(f"✓ Loaded: **{resume_file.name}**  ({round(resume_file.size/1024, 1)} KB)")

with col2:
    st.markdown('<div class="step-badge">💼 Step 2 — Job Description</div>', unsafe_allow_html=True)
    jd_mode = st.radio(
        "Input method",
        ["Paste text", "URL", "Upload file"],
        horizontal=True,
        label_visibility="collapsed",
    )

    jd_input = None
    if jd_mode == "Paste text":
        jd_input = st.text_area(
            "Paste the job description here",
            height=220,
            placeholder="Senior Software Engineer at Acme Corp\n\nAbout the role...\nRequirements...",
            label_visibility="collapsed",
        )
    elif jd_mode == "URL":
        jd_input = st.text_input(
            "Job posting URL",
            placeholder="https://jobs.example.com/...",
            label_visibility="collapsed",
        )
    else:
        jd_file = st.file_uploader(
            "Upload job description",
            type=["txt", "pdf", "docx"],
            key="jd_file",
            label_visibility="collapsed",
        )
        if jd_file:
            jd_input = jd_file.read().decode("utf-8", errors="ignore")
            st.success(f"✓ Loaded: **{jd_file.name}**")

st.markdown("<br>", unsafe_allow_html=True)


# ── Tailor button ─────────────────────────────────────────────────────────────
_, btn_col, _ = st.columns([2, 2, 2])
with btn_col:
    run = st.button("🎯  Tailor My Resume", use_container_width=True)


# ── Main logic ────────────────────────────────────────────────────────────────
if run:
    errors = []
    if not api_key:
        errors.append("⚠️ Groq API key is required — add it in the sidebar or your `.env` file.")
    if not resume_file:
        errors.append("⚠️ Please upload your master resume.")
    if not jd_input or not str(jd_input).strip():
        errors.append("⚠️ Please provide the job description.")

    for e in errors:
        st.error(e)

    if not errors:
        from groq import Groq
        client = Groq(api_key=api_key)

        st.markdown("---")

        # ── Parse inputs ──────────────────────────────────────────────────────
        with st.spinner("Reading your files…"):
            # Save resume to temp file for parser
            suffix = Path(resume_file.name).suffix
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(resume_file.read())
                tmp_path = tmp.name

            try:
                resume_text = parse_resume(tmp_path)
            except Exception as e:
                st.error(f"Failed to parse resume: {e}")
                st.stop()
            finally:
                os.unlink(tmp_path)

            try:
                jd_text = parse_jd(str(jd_input))
            except Exception as e:
                st.error(f"Failed to parse job description: {e}")
                st.stop()

        # ── Analyze JD ────────────────────────────────────────────────────────
        with st.spinner("Analyzing job description…"):
            try:
                jd_analysis = analyze_jd(jd_text, client, model)
            except Exception as e:
                st.error(f"JD analysis failed: {e}")
                st.stop()

        # Show JD analysis
        st.markdown("### 🔍 Job Description Analysis")
        st.markdown(f"""
<div class="analysis-grid">
  <div class="analysis-cell">
    <div class="label">Role</div>
    <div class="value">{jd_analysis.role_title or "—"}</div>
  </div>
  <div class="analysis-cell">
    <div class="label">Company</div>
    <div class="value">{jd_analysis.company or "—"}</div>
  </div>
  <div class="analysis-cell">
    <div class="label">Seniority</div>
    <div class="value">{jd_analysis.seniority.title()}</div>
  </div>
  <div class="analysis-cell">
    <div class="label">Tone</div>
    <div class="value">{jd_analysis.tone.title()}</div>
  </div>
</div>
""", unsafe_allow_html=True)

        st.markdown("**ATS Keywords to hit:**")
        pills = " ".join(f'<span class="kw-pill">{kw}</span>' for kw in jd_analysis.must_include_keywords)
        st.markdown(pills, unsafe_allow_html=True)

        st.markdown("**Required skills:**")
        skill_pills = " ".join(f'<span class="skill-pill">{s}</span>' for s in jd_analysis.required_skills)
        st.markdown(skill_pills, unsafe_allow_html=True)

        st.markdown("---")

        # ── Tailor ────────────────────────────────────────────────────────────
        st.markdown("### ✍️ Tailoring Your Resume")

        progress_placeholder = st.empty()
        log = []

        def update_progress(msg):
            log.append(msg)
            html = ""
            for i, m in enumerate(log):
                if i < len(log) - 1:
                    html += f'<div class="done-row"><span>✓</span> {m}</div>'
                else:
                    html += f'<div class="progress-row"><span class="dot"></span> {m}</div>'
            progress_placeholder.markdown(html, unsafe_allow_html=True)

        try:
            tailored = tailor_resume(
                resume_text, jd_analysis, client, model=model, progress_cb=update_progress
            )
        except Exception as e:
            st.error(f"Tailoring failed: {e}")
            st.stop()

        # Final progress — all done
        html = "".join(f'<div class="done-row"><span>✓</span> {m}</div>' for m in log)
        progress_placeholder.markdown(html, unsafe_allow_html=True)

        st.markdown("---")

        # ── Preview ───────────────────────────────────────────────────────────
        st.markdown("### 📄 Tailored Resume Preview")

        if tailored.get("name") or tailored.get("contact"):
            header = f"**{tailored.get('name', '')}**"
            if tailored.get("contact"):
                header += f"\n{tailored['contact']}"
            st.markdown(header)

        sections = [
            ("Professional Summary", tailored.get("summary", "")),
            ("Experience", tailored.get("experience", "")),
            ("Skills", tailored.get("skills", "")),
            ("Education", tailored.get("education", "")),
        ]

        for title, content in sections:
            if content:
                with st.expander(f"📌 {title}", expanded=(title == "Professional Summary")):
                    st.text(content)

        # ── Export ────────────────────────────────────────────────────────────
        st.markdown("---")
        st.markdown("### 💾 Download")

        stem = generate_output_name(jd_analysis.role_title)

        # Generate TXT in memory
        txt_lines = []
        if tailored.get("name"):
            txt_lines += [tailored["name"], ""]
        if tailored.get("contact"):
            txt_lines += [tailored["contact"], ""]
        for sec_title, key in [("PROFESSIONAL SUMMARY", "summary"), ("EXPERIENCE", "experience"),
                                ("SKILLS", "skills"), ("EDUCATION", "education"), ("ADDITIONAL", "other")]:
            if tailored.get(key):
                txt_lines += [sec_title, "─" * 40, tailored[key], ""]
        txt_bytes = "\n".join(txt_lines).encode("utf-8")

        # Generate DOCX in memory via temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
            tmp_docx = tmp.name
        try:
            export_docx(tailored, tmp_docx)
            with open(tmp_docx, "rb") as f:
                docx_bytes = f.read()
        finally:
            if os.path.exists(tmp_docx):
                os.unlink(tmp_docx)

        dl_col1, dl_col2, _ = st.columns([1.5, 1.5, 3])
        with dl_col1:
            st.download_button(
                "📝 Download .txt",
                data=txt_bytes,
                file_name=f"{stem}.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with dl_col2:
            st.download_button(
                "📄 Download .docx",
                data=docx_bytes,
                file_name=f"{stem}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )

        st.markdown("""
<div class="success-box">
<p>✅ Resume tailored successfully! Review the output before sending — verify all facts are accurate and add any personal context the AI couldn't infer (metrics, outcomes, context).</p>
</div>
""", unsafe_allow_html=True)

        # Store in session so result persists on rerun
        st.session_state["last_tailored"] = tailored
        st.session_state["last_jd"] = jd_analysis


# ── Empty state ───────────────────────────────────────────────────────────────
elif "last_tailored" not in st.session_state:
    st.markdown("""
<div style="text-align:center; padding: 3rem 1rem; opacity: 0.5;">
    <div style="font-size: 3rem; margin-bottom: 1rem;">🎯</div>
    <p style="font-size: 1.05rem; color: #94a3b8;">Upload your resume and paste a job description above, then hit <strong>Tailor My Resume</strong>.</p>
</div>
""", unsafe_allow_html=True)