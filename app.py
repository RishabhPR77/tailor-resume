"""
app.py — Resume Tailor  |  Streamlit UI  |  Powered by Groq
Three tabs: Tailor Resume  |  ATS Score  |  Job Match
"""

import os
import html
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Resume Tailor", page_icon="🎯", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;}
.hero{background:linear-gradient(135deg,#0f0c29,#302b63,#24243e);border-radius:16px;padding:2.2rem 2.5rem 1.8rem;margin-bottom:1.5rem;position:relative;overflow:hidden;}
.hero::before{content:'';position:absolute;top:-40px;right:-40px;width:200px;height:200px;background:radial-gradient(circle,rgba(120,80,255,.25) 0%,transparent 70%);border-radius:50%;}
.hero-title{font-family:'DM Serif Display',serif;font-size:2.4rem;color:#fff;margin:0 0 .35rem;line-height:1.1;}
.hero-title span{color:#a78bfa;}
.hero-sub{font-size:.97rem;color:rgba(255,255,255,.62);margin:0;font-weight:300;}
.step-badge{display:inline-flex;align-items:center;gap:.5rem;background:rgba(167,139,250,.12);border:1px solid rgba(167,139,250,.3);border-radius:99px;padding:.25rem .75rem;font-size:.78rem;color:#a78bfa;font-weight:500;margin-bottom:.6rem;}
.progress-row{display:flex;align-items:center;gap:.6rem;padding:.4rem 0;font-size:.9rem;color:#cbd5e1;}
.progress-row .dot{width:8px;height:8px;border-radius:50%;background:#a78bfa;flex-shrink:0;animation:pulse 1.2s ease-in-out infinite;}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.4;transform:scale(.7)}}
.done-row{display:flex;align-items:center;gap:.6rem;padding:.4rem 0;font-size:.9rem;color:#6ee7b7;}
.kw-pill{display:inline-block;background:rgba(167,139,250,.15);border:1px solid rgba(167,139,250,.35);color:#c4b5fd;border-radius:99px;padding:.15rem .65rem;font-size:.78rem;margin:.15rem;}
.skill-pill{display:inline-block;background:rgba(52,211,153,.12);border:1px solid rgba(52,211,153,.3);color:#6ee7b7;border-radius:99px;padding:.15rem .65rem;font-size:.78rem;margin:.15rem;}
.kw-missing{display:inline-block;background:rgba(248,113,113,.1);border:1px solid rgba(248,113,113,.3);color:#fca5a5;border-radius:99px;padding:.15rem .65rem;font-size:.78rem;margin:.15rem;}
.analysis-grid{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin:1rem 0;}
.analysis-cell{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:.75rem 1rem;}
.analysis-cell .label{font-size:.72rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.08em;margin-bottom:.3rem;}
.analysis-cell .value{font-size:.92rem;color:#e2e8f0;font-weight:500;}
.stButton>button{background:linear-gradient(135deg,#7c3aed,#a855f7)!important;color:#fff!important;border:none!important;border-radius:10px!important;font-weight:600!important;font-family:'DM Sans',sans-serif!important;font-size:1rem!important;padding:.65rem 2rem!important;}
.stButton>button:hover{opacity:.88!important;}
.stDownloadButton>button{background:rgba(167,139,250,.12)!important;color:#a78bfa!important;border:1px solid rgba(167,139,250,.4)!important;border-radius:8px!important;font-weight:500!important;}
[data-testid="stFileUploader"]{border:1.5px dashed rgba(167,139,250,.4)!important;border-radius:10px!important;background:rgba(167,139,250,.04)!important;}
.ats-hero{display:flex;align-items:center;gap:2.5rem;background:#12111e;border:1px solid rgba(255,255,255,.08);border-radius:16px;padding:1.75rem 2rem;margin:1rem 0 1.5rem;}
.ats-dial{flex-shrink:0;position:relative;width:120px;height:120px;}
.ats-dial svg{width:120px;height:120px;}
.ats-dial .dial-num{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;}
.ats-dial .dial-num span:first-child{font-size:2rem;font-weight:700;color:#f1f5f9;line-height:1;}
.ats-dial .dial-num span:last-child{font-size:.7rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.08em;}
.ats-meta{flex:1;}
.ats-meta h3{color:#f1f5f9;margin:0 0 .3rem;font-size:1.15rem;}
.ats-meta p{color:#94a3b8;margin:0;font-size:.9rem;line-height:1.5;}
.ats-bar-row{margin-bottom:.85rem;}
.ats-bar-label{display:flex;justify-content:space-between;font-size:.82rem;color:#94a3b8;margin-bottom:.3rem;}
.ats-bar-label span:last-child{color:#e2e8f0;font-weight:600;}
.ats-bar-track{height:7px;background:rgba(255,255,255,.07);border-radius:99px;overflow:hidden;}
.ats-bar-fill{height:100%;border-radius:99px;}
.imp-card{background:#12111e;border:1px solid rgba(255,255,255,.07);border-left:3px solid #6b7280;border-radius:10px;padding:.9rem 1.1rem;margin-bottom:.65rem;}
.imp-card.high{border-left-color:#f87171;}
.imp-card.medium{border-left-color:#fbbf24;}
.imp-card.low{border-left-color:#34d399;}
.imp-badge{font-size:.68rem;font-weight:700;text-transform:uppercase;letter-spacing:.08em;padding:.1rem .5rem;border-radius:99px;}
.badge-high{background:rgba(248,113,113,.15);color:#f87171;}
.badge-medium{background:rgba(251,191,36,.15);color:#fbbf24;}
.badge-low{background:rgba(52,211,153,.15);color:#34d399;}
.imp-card .imp-action{font-size:.9rem;color:#e2e8f0;font-weight:500;}
.imp-card .imp-impact{font-size:.82rem;color:#94a3b8;margin-top:.25rem;}
.strength-row{display:flex;align-items:flex-start;gap:.6rem;padding:.4rem 0;font-size:.9rem;color:#cbd5e1;border-bottom:1px solid rgba(255,255,255,.04);}
.strength-row:last-child{border-bottom:none;}
.strength-row .check{color:#34d399;flex-shrink:0;}
[data-testid="stSidebar"]{background:#0f0c1e;border-right:1px solid rgba(255,255,255,.06);}
[data-testid="stSidebar"] label{color:rgba(255,255,255,.75)!important;font-size:.85rem;}
.success-box{background:rgba(52,211,153,.1);border:1px solid rgba(52,211,153,.3);border-radius:10px;padding:1rem 1.25rem;margin:1rem 0;}
.success-box p{color:#6ee7b7;margin:0;font-weight:500;}
hr{border-color:rgba(255,255,255,.07)!important;}
p,li{color:#cbd5e1;}
h1,h2,h3{color:#f1f5f9;}
[data-testid="stExpander"]{border:1px solid rgba(255,255,255,.08)!important;border-radius:10px!important;background:#12111e!important;}
</style>
""", unsafe_allow_html=True)

from tailor.parser import parse_resume, parse_jd
from tailor.analyzer import analyze_jd
from tailor.engine import tailor_resume
from tailor.exporter import export_docx, generate_output_name
from tailor.ats_scorer import score_resume_ats, score_job_match

api_key = os.getenv("GROQ_API_KEY", "")


def get_client():
    if not api_key:
        st.error("⚠️ GROQ_API_KEY is not set. Please configure it as an environment variable.")
        st.stop()
    from groq import Groq
    return Groq(api_key=api_key)


def save_to_tmp(uploaded_file):
    suffix = Path(uploaded_file.name).suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.read())
        return tmp.name


def read_uploaded_jd(uploaded_file):
    """Parse an uploaded JD file correctly whether it is TXT, PDF, or DOCX."""
    tmp = save_to_tmp(uploaded_file)
    try:
        return parse_jd(tmp)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def esc(value):
    return html.escape(str(value or ""), quote=False)


def render_ats(ats, report_type="ats"):
    score = max(0, min(100, int(ats.overall_score or 0)))
    arc_color = '#34d399' if score >= 80 else ('#fbbf24' if score >= 60 else '#f87171')
    r, circ = 46, 2 * 3.14159 * 46
    dash, gap = circ * score / 100, circ - circ * score / 100

    is_match = report_type == "match"
    if is_match:
        verdict = ('Excellent match — resume is strongly aligned 🎉' if score >= 80
                   else 'Moderate match — important gaps remain' if score >= 60
                   else 'Low match — major JD gaps to fix')
        left_label = "✅ Matched JD Keywords"
        right_label = "❌ Missing JD Keywords / Skills"
        improve_title = "🛠 Gap Analysis — Why the Match Is Low"
        empty_left = "No direct JD keyword overlap detected"
        empty_right = "No major JD gaps detected"
    else:
        verdict = ('Excellent ATS readiness 🎉' if score >= 80
                   else 'Good ATS readiness — a few improvements needed' if score >= 60
                   else 'Needs Work — structure or completeness issues detected')
        left_label = "✅ ATS-Positive Signals"
        right_label = "❌ Missing / Weak Resume Items"
        improve_title = "🛠 What to Improve"
        empty_left = "No strong ATS signals detected"
        empty_right = "No major structural issues detected"

    st.markdown(f"""
<div class="ats-hero">
  <div class="ats-dial">
    <svg viewBox="0 0 120 120">
      <circle cx="60" cy="60" r="{r}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="10"/>
      <circle cx="60" cy="60" r="{r}" fill="none" stroke="{arc_color}" stroke-width="10"
        stroke-dasharray="{dash:.1f} {gap:.1f}" stroke-dashoffset="{circ/4:.1f}" stroke-linecap="round"/>
    </svg>
    <div class="dial-num"><span>{score}</span><span>/100</span></div>
  </div>
  <div class="ats-meta">
    <h3>{esc(verdict)}</h3>
    <p>{esc(ats.strengths[0] if ats.strengths else '')}</p>
  </div>
</div>""", unsafe_allow_html=True)

    st.markdown("**Score Breakdown**")
    for cat in ats.breakdown:
        cat_score = max(0, min(100, int(cat.score or 0)))
        bc = '#34d399' if cat_score >= 80 else ('#fbbf24' if cat_score >= 60 else '#f87171')
        st.markdown(f"""
<div class="ats-bar-row">
  <div class="ats-bar-label"><span>{esc(cat.label)}</span><span>{cat_score}/100</span></div>
  <div class="ats-bar-track"><div class="ats-bar-fill" style="width:{cat_score}%;background:linear-gradient(90deg,{bc}cc,{bc});"></div></div>
  <div style="font-size:.78rem;color:#64748b;margin-top:.25rem;">{esc(cat.note)}</div>
</div>""", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"**{left_label}**")
        st.markdown(" ".join(f'<span class="skill-pill">{esc(k)}</span>' for k in ats.matched_keywords) or f"<span style='color:#64748b'>{empty_left}</span>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"**{right_label}**")
        st.markdown(" ".join(f'<span class="kw-missing">{esc(k)}</span>' for k in ats.missing_keywords) or f"<span style='color:#64748b'>{empty_right}</span>", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("**💪 Strengths**")
    rows = "".join(f'<div class="strength-row"><span class="check">✓</span> {esc(s)}</div>' for s in ats.strengths)
    if not rows:
        rows = '<div class="strength-row">No clear strengths were returned by the model.</div>'
    st.markdown(f'<div style="background:#12111e;border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:.75rem 1rem;">{rows}</div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown(f"**{improve_title}**")
    for imp in sorted(ats.improvements, key=lambda x: {"high":0,"medium":1,"low":2}.get(str(x.priority).lower(),2)):
        p = str(imp.priority or "medium").lower()
        if p not in {"high", "medium", "low"}:
            p = "medium"
        st.markdown(f"""
<div class="imp-card {p}">
  <div style="margin-bottom:.3rem;"><span class="imp-badge badge-{p}">{p.upper()} PRIORITY</span></div>
  <div class="imp-action">{esc(imp.action)}</div>
  <div class="imp-impact">💡 {esc(imp.impact)}</div>
</div>""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    model = st.selectbox("Model",
        ["llama-3.3-70b-versatile","llama3-70b-8192","mixtral-8x7b-32768","gemma2-9b-it"],
        help="llama-3.3-70b-versatile gives the best results.")
    st.markdown("---")
    st.markdown("### 📋 How it works")
    st.markdown("""
**🎯 Tailor Resume**
Upload your master resume + job description → get an ATS-optimised tailored resume

**🤖 ATS Score**
Upload any resume only → get formatting, completeness, and structure score

**📊 Job Match**
Upload resume + job description → get match %, missing skills, and gap analysis
""")
    st.markdown("---")
    st.caption("Powered by [Groq](https://groq.com) · Built with Streamlit")


# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <p class="hero-title">Resume <span>Tailor</span></p>
  <p class="hero-sub">Tailor your resume, audit ATS readiness, and compare it with any job description — powered by Groq's fast inference.</p>
</div>""", unsafe_allow_html=True)


# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_tailor, tab_ats, tab_match = st.tabs(["🎯  Tailor Resume", "🤖  ATS Score", "📊  Job Match"])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — TAILOR RESUME
# ══════════════════════════════════════════════════════════════════════════════
with tab_tailor:
    t_col1, t_col2 = st.columns(2, gap="large")

    with t_col1:
        st.markdown('<div class="step-badge">📄 Step 1 — Master Resume</div>', unsafe_allow_html=True)
        t_resume_file = st.file_uploader("Master resume", type=["pdf","docx","txt"],
                                         label_visibility="collapsed", key="t_resume")
        if t_resume_file:
            st.success(f"✓ **{t_resume_file.name}**  ({round(t_resume_file.size/1024,1)} KB)")

    with t_col2:
        st.markdown('<div class="step-badge">💼 Step 2 — Job Description</div>', unsafe_allow_html=True)
        t_jd_mode = st.radio("JD mode", ["Paste text","URL","Upload file"],
                             horizontal=True, label_visibility="collapsed", key="t_jd_mode")
        t_jd_input = None
        if t_jd_mode == "Paste text":
            t_jd_input = st.text_area("Paste JD", height=200,
                placeholder="Senior Software Engineer at Acme Corp\n\nAbout the role...\nRequirements...",
                label_visibility="collapsed", key="t_jd_text")
        elif t_jd_mode == "URL":
            t_jd_input = st.text_input("Job URL", placeholder="https://jobs.example.com/...",
                                       label_visibility="collapsed", key="t_jd_url")
        else:
            t_jd_file = st.file_uploader("JD file", type=["txt","pdf","docx"],
                                         label_visibility="collapsed", key="t_jd_file")
            if t_jd_file:
                try:
                    t_jd_input = read_uploaded_jd(t_jd_file)
                    st.success(f"✓ **{t_jd_file.name}**")
                except Exception as e:
                    st.error(f"JD file parse error: {e}")

    st.markdown("<br>", unsafe_allow_html=True)
    _, t_btn, _ = st.columns([2,2,2])
    with t_btn:
        run_tailor = st.button("🎯  Tailor My Resume", use_container_width=True, key="btn_tailor")

    if run_tailor:
        errs = []
        if not t_resume_file: errs.append("⚠️ Please upload your master resume.")
        if not t_jd_input or not str(t_jd_input).strip(): errs.append("⚠️ Please provide the job description.")
        for e in errs: st.error(e)

        if not errs:
            client = get_client()
            st.markdown("---")

            with st.spinner("Reading files…"):
                tmp = save_to_tmp(t_resume_file)
                try:    resume_text = parse_resume(tmp)
                except Exception as e: st.error(f"Resume parse error: {e}"); st.stop()
                finally: os.unlink(tmp)
                try:    jd_text = parse_jd(str(t_jd_input))
                except Exception as e: st.error(f"JD parse error: {e}"); st.stop()

            with st.spinner("Analysing job description…"):
                try:    jd_analysis = analyze_jd(jd_text, client, model)
                except Exception as e: st.error(f"JD analysis failed: {e}"); st.stop()

            st.markdown("### 🔍 Job Description Analysis")
            st.markdown(f"""
<div class="analysis-grid">
  <div class="analysis-cell"><div class="label">Role</div><div class="value">{jd_analysis.role_title or '—'}</div></div>
  <div class="analysis-cell"><div class="label">Company</div><div class="value">{jd_analysis.company or '—'}</div></div>
  <div class="analysis-cell"><div class="label">Seniority</div><div class="value">{jd_analysis.seniority.title()}</div></div>
  <div class="analysis-cell"><div class="label">Tone</div><div class="value">{jd_analysis.tone.title()}</div></div>
</div>""", unsafe_allow_html=True)
            st.markdown("**ATS Keywords to hit:**")
            st.markdown(" ".join(f'<span class="kw-pill">{kw}</span>' for kw in jd_analysis.must_include_keywords), unsafe_allow_html=True)
            st.markdown("**Required skills:**")
            st.markdown(" ".join(f'<span class="skill-pill">{s}</span>' for s in jd_analysis.required_skills), unsafe_allow_html=True)
            st.markdown("---")

            st.markdown("### ✍️ Tailoring Your Resume")
            st.info("✨ Generating an ATS-optimised resume — keywords are embedded verbatim, bullets are reprioritised, and skills are curated for maximum ATS score.")

            prog_ph = st.empty()
            log = []
            def on_progress(msg):
                log.append(msg)
                prog_ph.markdown("".join(
                    f'<div class="done-row"><span>✓</span> {m}</div>' if i < len(log)-1
                    else f'<div class="progress-row"><span class="dot"></span> {m}</div>'
                    for i,m in enumerate(log)), unsafe_allow_html=True)

            try:    tailored = tailor_resume(resume_text, jd_analysis, client, model=model, progress_cb=on_progress)
            except Exception as e: st.error(f"Tailoring failed: {e}"); st.stop()

            prog_ph.markdown("".join(f'<div class="done-row"><span>✓</span> {m}</div>' for m in log), unsafe_allow_html=True)
            st.markdown("---")

            st.markdown("### 📄 Tailored Resume Preview")
            if tailored.get("name") or tailored.get("contact"):
                st.markdown(f"**{tailored.get('name','')}**\n{tailored.get('contact','')}")
            for title, key in [("Professional Summary","summary"),("Experience","experience"),("Skills","skills"),("Education","education")]:
                if tailored.get(key):
                    with st.expander(f"📌 {title}", expanded=(title=="Professional Summary")):
                        st.text(tailored[key])

            st.markdown("---")
            st.markdown("### 💾 Download")
            stem = generate_output_name(jd_analysis.role_title)

            txt_lines = []
            if tailored.get("name"):    txt_lines += [tailored["name"],""]
            if tailored.get("contact"): txt_lines += [tailored["contact"],""]
            for sec,key in [("PROFESSIONAL SUMMARY","summary"),("EXPERIENCE","experience"),
                            ("SKILLS","skills"),("EDUCATION","education"),("ADDITIONAL","other")]:
                if tailored.get(key): txt_lines += [sec,"─"*40,tailored[key],""]
            txt_bytes = "\n".join(txt_lines).encode("utf-8")

            with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as t:
                tmp_docx = t.name
            try:
                export_docx(tailored, tmp_docx)
                docx_bytes = open(tmp_docx,"rb").read()
            finally:
                if os.path.exists(tmp_docx): os.unlink(tmp_docx)

            dl1,dl2,_ = st.columns([1.5,1.5,3])
            with dl1: st.download_button("📝 Download .txt", data=txt_bytes, file_name=f"{stem}.txt", mime="text/plain", use_container_width=True)
            with dl2: st.download_button("📄 Download .docx", data=docx_bytes, file_name=f"{stem}.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)

            st.markdown('<div class="success-box"><p>✅ Resume tailored and ATS-optimised! Review before sending — verify all facts are accurate and add any personal context the AI could not infer.</p></div>', unsafe_allow_html=True)
            st.session_state["t_done"] = True

    elif "t_done" not in st.session_state:
        st.markdown('<div style="text-align:center;padding:3rem 1rem;opacity:.5;"><div style="font-size:3rem;margin-bottom:1rem;">🎯</div><p style="font-size:1.05rem;color:#94a3b8;">Upload your resume and paste a job description above, then hit <strong>Tailor My Resume</strong>.</p></div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — ATS SCORE (RESUME ONLY)
# ══════════════════════════════════════════════════════════════════════════════
with tab_ats:
    st.markdown("Upload **any resume only** to check ATS formatting, completeness, structure, parseability, and resume quality. No job description is needed here.")
    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown('<div class="step-badge">📄 Resume to Audit</div>', unsafe_allow_html=True)
    a_resume_file = st.file_uploader("Resume to audit", type=["pdf","docx","txt"],
                                     label_visibility="collapsed", key="a_resume")
    if a_resume_file:
        st.success(f"✓ **{a_resume_file.name}**  ({round(a_resume_file.size/1024,1)} KB)")

    st.markdown("<br>", unsafe_allow_html=True)
    _, a_btn, _ = st.columns([2,2,2])
    with a_btn:
        run_ats = st.button("🤖  Check ATS Score", use_container_width=True, key="btn_ats")

    if run_ats:
        if not a_resume_file:
            st.error("⚠️ Please upload a resume to score.")
        else:
            client = get_client()
            st.markdown("---")

            with st.spinner("Parsing resume…"):
                tmp = save_to_tmp(a_resume_file)
                try:
                    a_resume_text = parse_resume(tmp)
                except Exception as e:
                    st.error(f"Resume parse error: {e}")
                    st.stop()
                finally:
                    if os.path.exists(tmp):
                        os.unlink(tmp)

            with st.spinner("Auditing ATS readiness…"):
                try:
                    ats_result = score_resume_ats(a_resume_text, client, model)
                except Exception as e:
                    st.error(f"ATS scoring failed: {e}")
                    st.stop()

            st.markdown("### 🤖 ATS Score Report")
            render_ats(ats_result, report_type="ats")

            st.markdown("---")
            st.markdown('<div class="success-box"><p>✅ This score checks resume structure only. Use the <strong>📊 Job Match</strong> tab when you want to compare the resume with a specific job description.</p></div>', unsafe_allow_html=True)
            st.session_state["a_done"] = True

    elif "a_done" not in st.session_state:
        st.markdown('<div style="text-align:center;padding:3rem 1rem;opacity:.5;"><div style="font-size:3rem;margin-bottom:1rem;">🤖</div><p style="font-size:1.05rem;color:#94a3b8;">Upload a resume only, then hit <strong>Check ATS Score</strong>.</p></div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — JOB MATCH (RESUME + JD)
# ══════════════════════════════════════════════════════════════════════════════
with tab_match:
    st.markdown("Upload a **resume** and provide a **job description** to get a match percentage, missing keyword/skill gaps, and exact reasons why the match score is low.")
    st.markdown("<br>", unsafe_allow_html=True)

    m_col1, m_col2 = st.columns(2, gap="large")

    with m_col1:
        st.markdown('<div class="step-badge">📄 Resume</div>', unsafe_allow_html=True)
        m_resume_file = st.file_uploader("Resume for match", type=["pdf","docx","txt"],
                                         label_visibility="collapsed", key="m_resume")
        if m_resume_file:
            st.success(f"✓ **{m_resume_file.name}**  ({round(m_resume_file.size/1024,1)} KB)")

    with m_col2:
        st.markdown('<div class="step-badge">💼 Job Description</div>', unsafe_allow_html=True)
        m_jd_mode = st.radio("JD mode", ["Paste text","URL","Upload file"],
                             horizontal=True, label_visibility="collapsed", key="m_jd_mode")
        m_jd_input = None
        if m_jd_mode == "Paste text":
            m_jd_input = st.text_area("Paste JD", height=200, placeholder="Paste the job description here…",
                                      label_visibility="collapsed", key="m_jd_text")
        elif m_jd_mode == "URL":
            m_jd_input = st.text_input("Job URL", placeholder="https://jobs.example.com/...",
                                       label_visibility="collapsed", key="m_jd_url")
        else:
            m_jd_file = st.file_uploader("JD file", type=["txt","pdf","docx"],
                                         label_visibility="collapsed", key="m_jd_file")
            if m_jd_file:
                try:
                    m_jd_input = read_uploaded_jd(m_jd_file)
                    st.success(f"✓ **{m_jd_file.name}**")
                except Exception as e:
                    st.error(f"JD file parse error: {e}")

    st.markdown("<br>", unsafe_allow_html=True)
    _, m_btn, _ = st.columns([2,2,2])
    with m_btn:
        run_match = st.button("📊  Check Job Match", use_container_width=True, key="btn_match")

    if run_match:
        errs = []
        if not m_resume_file:
            errs.append("⚠️ Please upload a resume for job matching.")
        if not m_jd_input or not str(m_jd_input).strip():
            errs.append("⚠️ Please provide the job description.")
        for e in errs:
            st.error(e)

        if not errs:
            client = get_client()
            st.markdown("---")

            with st.spinner("Parsing resume and job description…"):
                tmp = save_to_tmp(m_resume_file)
                try:
                    m_resume_text = parse_resume(tmp)
                except Exception as e:
                    st.error(f"Resume parse error: {e}")
                    st.stop()
                finally:
                    if os.path.exists(tmp):
                        os.unlink(tmp)
                try:
                    m_jd_text = parse_jd(str(m_jd_input))
                except Exception as e:
                    st.error(f"JD parse error: {e}")
                    st.stop()

            with st.spinner("Calculating resume-to-job match…"):
                try:
                    match_result = score_job_match(m_resume_text, m_jd_text, client, model)
                except Exception as e:
                    st.error(f"Job match scoring failed: {e}")
                    st.stop()

            st.markdown("### 📊 Job Match Report")
            render_ats(match_result, report_type="match")

            st.markdown("---")
            st.markdown('<div class="success-box"><p>💡 Use the <strong>🎯 Tailor Resume</strong> tab to generate a version targeted to this job description.</p></div>', unsafe_allow_html=True)
            st.session_state["m_done"] = True

    elif "m_done" not in st.session_state:
        st.markdown('<div style="text-align:center;padding:3rem 1rem;opacity:.5;"><div style="font-size:3rem;margin-bottom:1rem;">📊</div><p style="font-size:1.05rem;color:#94a3b8;">Upload a resume and job description, then hit <strong>Check Job Match</strong>.</p></div>', unsafe_allow_html=True)
