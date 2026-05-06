# 🎯 Resume Tailor

An AI-powered web app that takes your **master resume** + any **job description** and produces a perfectly tailored resume in seconds — powered by **Groq**'s fast inference and built with **Streamlit**.

---

## ✨ Features

- **Upload your resume** as PDF, DOCX, or TXT
- **Job description** via paste, URL, or file upload
- **AI analysis** — extracts role, seniority, ATS keywords, required skills, and tone from the JD
- **Smart tailoring** — rewrites your summary, reprioritises experience bullets, and curates your skills list
- **Grounded output** — the AI only reframes what's in your resume, never fabricates
- **Download** the tailored resume as `.txt` or formatted `.docx`
- **Live progress** — see each tailoring step as it runs
- **Model picker** — choose from 4 Groq models in the sidebar

---

## 🗂 Project Structure

```
resume_tailor/
├── app.py                 ← Streamlit app (entry point)
├── requirements.txt
├── .env.example
├── README.md
└── tailor/
    ├── __init__.py
    ├── parser.py          ← Extract text from PDF / DOCX / URL / TXT
    ├── analyzer.py        ← Groq: analyze JD → role, skills, ATS keywords
    ├── engine.py          ← Groq: tailor each resume section
    └── exporter.py        ← Write .txt and .docx output
```

---

## ⚙️ Setup

### 1. Clone / navigate to the project
```bash
cd resume_tailor
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Add your Groq API key
```bash
cp .env.example .env
```
Open `.env` and set your key:
```
GROQ_API_KEY=gsk_your-key-here
```
Get a free key at → [console.groq.com](https://console.groq.com)

---

## 🚀 Run the app

```bash
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

---

## 🖥 How to use

| Step | What to do |
|------|------------|
| **1** | Upload your master resume (PDF, DOCX, or TXT) |
| **2** | Paste the job description, enter a URL, or upload a file |
| **3** | Click **🎯 Tailor My Resume** |
| **4** | Review the JD analysis — role, keywords, required skills |
| **5** | Watch the live progress as each section is tailored |
| **6** | Preview the output and download as `.txt` or `.docx` |

Your Groq API key can also be entered directly in the sidebar if you prefer not to use `.env`.

---

## 🤖 Models available

| Model | Best for |
|-------|----------|
| `llama-3.3-70b-versatile` | Best quality — recommended |
| `llama3-70b-8192` | Fast, solid results |
| `mixtral-8x7b-32768` | Long context, good for large resumes |
| `gemma2-9b-it` | Lightweight, quickest |

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `groq` | LLM inference (fast!) |
| `streamlit` | Web UI |
| `pdfplumber` | Extract text from PDFs |
| `python-docx` | Read/write DOCX files |
| `requests` + `beautifulsoup4` | Scrape JD from a URL |
| `python-dotenv` | Load `.env` variables |

---

## 💡 Tips

- **Master resume = everything.** Include all your experience, skills, and projects. The AI selectively surfaces what's relevant to each JD.
- **Longer JDs = better results.** If a URL doesn't scrape cleanly, paste the text directly.
- **Always review before sending.** The AI reframes truthfully, but you should verify every line and add metrics or context it couldn't infer.
- **One tailored resume per application.** Even small differences between JDs produce meaningfully different outputs.

---

## 🔧 Extending the project

| Feature | Where to add it |
|---------|----------------|
| Cover letter generator | `tailor/cover_letter.py` |
| ATS match score | `tailor/ats_scorer.py` |
| Application history (save past runs) | Add SQLite via `sqlite3` + new sidebar panel in `app.py` |
| Deploy to cloud | Push to [Streamlit Community Cloud](https://streamlit.io/cloud) — free, just connect your GitHub repo |