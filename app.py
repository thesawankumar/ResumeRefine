import streamlit as st
import shutil
import tempfile
from utils import display_pdf_preview, load_resume_documents, OPTIMIZATION_PROMPTS, generate_pdf
from graph import create_resume_graph
from nodes import (
    generate_interview_questions,
    analyze_skills_gap,
    compare_resumes,
    chat_with_resume,
    embed_documents as node_embed,
    analyze_resume as node_analyze,
    DEFAULT_GENERATIVE_MODEL,
)

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(page_title="ResumeRefine", layout="wide", page_icon="✦")

# =========================
# THEME STATE
# =========================
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

def apply_theme():
    if st.session_state.theme == "dark":
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

        .stApp {
            background-color: #080b14;
            background-image:
                radial-gradient(ellipse 80% 60% at 50% -20%, rgba(99,102,241,0.18) 0%, transparent 60%),
                radial-gradient(ellipse 40% 40% at 85% 60%, rgba(16,185,129,0.07) 0%, transparent 50%);
            font-family: 'DM Sans', sans-serif;
        }

        /* Hide default streamlit chrome */
        #MainMenu, footer, header { visibility: hidden; }
        .block-container { padding: 2rem 3rem 4rem 3rem !important; max-width: 1300px !important; }

        /* ---- TYPOGRAPHY ---- */
        h1, h2, h3, h4, h5 {
            font-family: 'Syne', sans-serif !important;
        }
        h1 { color: #f0f4ff !important; font-size: 3rem !important; font-weight: 800 !important; letter-spacing: -1.5px !important; line-height: 1.1 !important; }
        h2 { color: #c7d2fe !important; font-size: 1rem !important; font-weight: 600 !important; letter-spacing: 2px !important; text-transform: uppercase !important; }
        h3 { color: #e2e8f0 !important; font-size: 0.85rem !important; font-weight: 600 !important; letter-spacing: 1.5px !important; text-transform: uppercase !important; }
        p, div, span, label { color: #94a3b8 !important; font-family: 'DM Sans', sans-serif !important; }

        /* ---- HERO ---- */
        .hero-wrap {
            text-align: center;
            padding: 3.5rem 0 3rem 0;
            position: relative;
        }
        .hero-eyebrow {
            display: inline-block;
            font-family: 'DM Sans', sans-serif;
            font-size: 0.75rem;
            letter-spacing: 3px;
            text-transform: uppercase;
            color: #818cf8 !important;
            background: rgba(99,102,241,0.12);
            border: 1px solid rgba(99,102,241,0.25);
            border-radius: 100px;
            padding: 4px 16px;
            margin-bottom: 20px;
        }
        .hero-title {
            font-family: 'Syne', sans-serif;
            font-size: 3.4rem;
            font-weight: 800;
            letter-spacing: -2px;
            line-height: 1.08;
            color: #f0f4ff;
            margin-bottom: 18px;
        }
        .hero-title .accent { color: #818cf8; }
        .hero-sub {
            font-family: 'DM Sans', sans-serif;
            font-size: 1.05rem;
            color: #64748b !important;
            font-weight: 300;
            letter-spacing: 0.2px;
        }
        .hero-divider {
            width: 60px;
            height: 2px;
            background: linear-gradient(90deg, #6366f1, #10b981);
            margin: 28px auto 0 auto;
            border-radius: 2px;
        }

        /* ---- CARDS ---- */
        .card {
            background: rgba(15, 23, 42, 0.7);
            border: 1px solid rgba(51, 65, 85, 0.6);
            border-radius: 20px;
            padding: 32px 28px;
            backdrop-filter: blur(20px);
            position: relative;
            overflow: hidden;
        }
        .card::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(99,102,241,0.4), transparent);
        }

        .section-label {
            font-family: 'Syne', sans-serif;
            font-size: 0.7rem;
            letter-spacing: 2.5px;
            text-transform: uppercase;
            color: #6366f1 !important;
            margin-bottom: 8px;
            display: block;
        }
        .section-title {
            font-family: 'Syne', sans-serif;
            font-size: 1.15rem;
            font-weight: 700;
            color: #e2e8f0 !important;
            margin-bottom: 20px;
        }

        /* ---- INPUTS ---- */
        .stTextInput label, .stTextArea label, .stSelectbox label, .stFileUploader label {
            font-family: 'DM Sans', sans-serif !important;
            font-size: 0.78rem !important;
            font-weight: 500 !important;
            letter-spacing: 1px !important;
            text-transform: uppercase !important;
            color: #64748b !important;
            margin-bottom: 6px !important;
        }
        .stTextInput input {
            background: rgba(8, 11, 20, 0.8) !important;
            color: #e2e8f0 !important;
            border: 1px solid rgba(51,65,85,0.8) !important;
            border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important;
            font-size: 0.9rem !important;
            padding: 10px 14px !important;
            transition: border-color 0.2s !important;
        }
        .stTextInput input:focus {
            border-color: #6366f1 !important;
            box-shadow: 0 0 0 3px rgba(99,102,241,0.12) !important;
        }
        .stTextArea textarea {
            background: rgba(8, 11, 20, 0.8) !important;
            color: #e2e8f0 !important;
            border: 1px solid rgba(51,65,85,0.8) !important;
            border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important;
            font-size: 0.88rem !important;
            line-height: 1.6 !important;
            transition: border-color 0.2s !important;
        }
        .stTextArea textarea:focus {
            border-color: #6366f1 !important;
            box-shadow: 0 0 0 3px rgba(99,102,241,0.12) !important;
        }
        .stSelectbox > div > div {
            background: rgba(8, 11, 20, 0.8) !important;
            color: #e2e8f0 !important;
            border: 1px solid rgba(51,65,85,0.8) !important;
            border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important;
        }

        /* ---- FILE UPLOADER ---- */
        [data-testid="stFileUploader"] {
            background: rgba(8, 11, 20, 0.6) !important;
            border: 1.5px dashed rgba(99,102,241,0.3) !important;
            border-radius: 12px !important;
            padding: 14px !important;
            transition: border-color 0.2s !important;
        }
        [data-testid="stFileUploader"]:hover {
            border-color: rgba(99,102,241,0.6) !important;
        }

        /* ---- BUTTON ---- */
        .stButton > button {
            width: 100%;
            background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
            color: #fff !important;
            border: none !important;
            border-radius: 12px !important;
            padding: 13px 24px !important;
            font-family: 'Syne', sans-serif !important;
            font-size: 0.85rem !important;
            font-weight: 700 !important;
            letter-spacing: 1.5px !important;
            text-transform: uppercase !important;
            cursor: pointer !important;
            transition: all 0.25s ease !important;
            box-shadow: 0 4px 20px rgba(99,102,241,0.3) !important;
            margin-top: 8px !important;
        }
        .stButton > button:hover {
            background: linear-gradient(135deg, #818cf8 0%, #6366f1 100%) !important;
            box-shadow: 0 8px 30px rgba(99,102,241,0.45) !important;
            transform: translateY(-2px) !important;
        }
        .stButton > button:active {
            transform: translateY(0) !important;
        }

        /* ---- THEME TOGGLE (top-right) ---- */
        div[data-testid="column"]:last-child .stButton > button {
            width: auto !important;
            background: rgba(15,23,42,0.8) !important;
            border: 1px solid rgba(51,65,85,0.6) !important;
            border-radius: 10px !important;
            padding: 8px 14px !important;
            font-size: 1rem !important;
            letter-spacing: 0 !important;
            box-shadow: none !important;
            margin-top: 0 !important;
        }
        div[data-testid="column"]:last-child .stButton > button:hover {
            background: rgba(30, 41, 59, 0.9) !important;
            transform: none !important;
            box-shadow: none !important;
        }

        /* ---- TABS ---- */
        .stTabs [data-baseweb="tab-list"] {
            background: rgba(8, 11, 20, 0.5) !important;
            border-radius: 10px !important;
            padding: 4px !important;
            gap: 2px !important;
            border: 1px solid rgba(51,65,85,0.4) !important;
        }
        .stTabs [data-baseweb="tab"] {
            background: transparent !important;
            border-radius: 8px !important;
            color: #64748b !important;
            font-family: 'DM Sans', sans-serif !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            letter-spacing: 0.5px !important;
            padding: 7px 16px !important;
            transition: all 0.2s !important;
        }
        .stTabs [aria-selected="true"] {
            background: rgba(99,102,241,0.15) !important;
            color: #818cf8 !important;
            font-weight: 600 !important;
        }
        .stTabs [data-baseweb="tab-highlight"] {
            display: none !important;
        }
        .stTabs [data-baseweb="tab-panel"] {
            padding: 20px 0 0 0 !important;
        }

        /* ---- METRICS ---- */
        div[data-testid="stMetric"] {
            background: rgba(99,102,241,0.06) !important;
            border: 1px solid rgba(99,102,241,0.2) !important;
            border-radius: 14px !important;
            padding: 22px 26px !important;
        }
        div[data-testid="stMetricValue"] {
            font-family: 'Syne', sans-serif !important;
            font-size: 2.5rem !important;
            color: #818cf8 !important;
            font-weight: 800 !important;
        }
        div[data-testid="stMetricLabel"] {
            color: #64748b !important;
            font-size: 0.78rem !important;
            letter-spacing: 1.5px !important;
            text-transform: uppercase !important;
        }

        /* ---- PROGRESS BAR ---- */
        .stProgress > div > div {
            background: linear-gradient(90deg, #6366f1, #10b981) !important;
            border-radius: 4px !important;
        }
        .stProgress > div {
            background: rgba(51,65,85,0.4) !important;
            border-radius: 4px !important;
            height: 8px !important;
        }

        /* ---- ALERTS / INFO ---- */
        .stAlert {
            background: rgba(99,102,241,0.06) !important;
            border: 1px solid rgba(99,102,241,0.2) !important;
            border-radius: 12px !important;
            color: #94a3b8 !important;
        }
        .stSuccess {
            background: rgba(16,185,129,0.06) !important;
            border: 1px solid rgba(16,185,129,0.25) !important;
            border-radius: 12px !important;
        }

        /* ---- JSON ---- */
        .stJson {
            background: rgba(8,11,20,0.9) !important;
            border: 1px solid rgba(51,65,85,0.5) !important;
            border-radius: 10px !important;
        }

        /* ---- DOWNLOAD BUTTON ---- */
        .stDownloadButton > button {
            background: rgba(16,185,129,0.1) !important;
            border: 1px solid rgba(16,185,129,0.35) !important;
            color: #34d399 !important;
            border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important;
            font-weight: 600 !important;
            letter-spacing: 0.5px !important;
            box-shadow: none !important;
        }
        .stDownloadButton > button:hover {
            background: rgba(16,185,129,0.18) !important;
            border-color: rgba(16,185,129,0.55) !important;
            transform: translateY(-1px) !important;
            box-shadow: 0 4px 16px rgba(16,185,129,0.15) !important;
        }

        /* ---- SPINNER ---- */
        .stSpinner > div {
            border-top-color: #6366f1 !important;
        }

        /* Scrollbar */
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #080b14; }
        ::-webkit-scrollbar-thumb { background: #334155; border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: #475569; }
        </style>
        """, unsafe_allow_html=True)

    else:  # LIGHT
        st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;1,300&display=swap');

        *, *::before, *::after { box-sizing: border-box; }

        .stApp {
            background-color: #f5f7ff;
            background-image:
                radial-gradient(ellipse 80% 50% at 50% -10%, rgba(99,102,241,0.10) 0%, transparent 60%);
            font-family: 'DM Sans', sans-serif;
        }

        #MainMenu, footer, header { visibility: hidden; }
        .block-container { padding: 2rem 3rem 4rem 3rem !important; max-width: 1300px !important; }

        h1, h2, h3, h4, h5 { font-family: 'Syne', sans-serif !important; }
        h1 { color: #0f172a !important; font-size: 3rem !important; font-weight: 800 !important; letter-spacing: -1.5px !important; }
        h2 { color: #4338ca !important; font-size: 1rem !important; font-weight: 600 !important; letter-spacing: 2px !important; text-transform: uppercase !important; }
        h3 { color: #1e293b !important; font-size: 0.85rem !important; font-weight: 600 !important; letter-spacing: 1.5px !important; text-transform: uppercase !important; }
        p, div, span, label { color: #64748b !important; font-family: 'DM Sans', sans-serif !important; }

        .hero-wrap { text-align: center; padding: 3.5rem 0 3rem 0; }
        .hero-eyebrow {
            display: inline-block;
            font-size: 0.75rem; letter-spacing: 3px; text-transform: uppercase;
            color: #6366f1 !important;
            background: rgba(99,102,241,0.08);
            border: 1px solid rgba(99,102,241,0.2);
            border-radius: 100px; padding: 4px 16px; margin-bottom: 20px;
        }
        .hero-title {
            font-family: 'Syne', sans-serif; font-size: 3.4rem; font-weight: 800;
            letter-spacing: -2px; line-height: 1.08; color: #0f172a; margin-bottom: 18px;
        }
        .hero-title .accent { color: #6366f1; }
        .hero-sub { font-family: 'DM Sans', sans-serif; font-size: 1.05rem; color: #94a3b8 !important; font-weight: 300; }
        .hero-divider { width: 60px; height: 2px; background: linear-gradient(90deg, #6366f1, #10b981); margin: 28px auto 0 auto; border-radius: 2px; }

        .card {
            background: #ffffff;
            border: 1px solid rgba(99,102,241,0.12);
            border-radius: 20px; padding: 32px 28px;
            box-shadow: 0 4px 24px rgba(99,102,241,0.06);
            position: relative; overflow: hidden;
        }
        .card::before {
            content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
            background: linear-gradient(90deg, #6366f1, #818cf8, #10b981);
        }
        .section-label { font-family: 'Syne', sans-serif; font-size: 0.7rem; letter-spacing: 2.5px; text-transform: uppercase; color: #6366f1 !important; margin-bottom: 8px; display: block; }
        .section-title { font-family: 'Syne', sans-serif; font-size: 1.15rem; font-weight: 700; color: #0f172a !important; margin-bottom: 20px; }

        .stTextInput label, .stTextArea label, .stSelectbox label, .stFileUploader label {
            font-family: 'DM Sans', sans-serif !important; font-size: 0.78rem !important;
            font-weight: 500 !important; letter-spacing: 1px !important; text-transform: uppercase !important;
            color: #94a3b8 !important; margin-bottom: 6px !important;
        }
        .stTextInput input {
            background: #f8fafc !important; color: #0f172a !important;
            border: 1px solid #e2e8f0 !important; border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important; font-size: 0.9rem !important;
        }
        .stTextInput input:focus { border-color: #6366f1 !important; box-shadow: 0 0 0 3px rgba(99,102,241,0.10) !important; }
        .stTextArea textarea {
            background: #f8fafc !important; color: #0f172a !important;
            border: 1px solid #e2e8f0 !important; border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important; font-size: 0.88rem !important;
        }
        .stTextArea textarea:focus { border-color: #6366f1 !important; box-shadow: 0 0 0 3px rgba(99,102,241,0.10) !important; }
        .stSelectbox > div > div {
            background: #f8fafc !important; color: #0f172a !important;
            border: 1px solid #e2e8f0 !important; border-radius: 10px !important;
        }
        [data-testid="stFileUploader"] {
            background: #f8fafc !important; border: 1.5px dashed rgba(99,102,241,0.3) !important;
            border-radius: 12px !important; padding: 14px !important;
        }
        .stButton > button {
            width: 100%; background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
            color: #fff !important; border: none !important; border-radius: 12px !important;
            padding: 13px 24px !important; font-family: 'Syne', sans-serif !important;
            font-size: 0.85rem !important; font-weight: 700 !important; letter-spacing: 1.5px !important;
            text-transform: uppercase !important; cursor: pointer !important;
            box-shadow: 0 4px 20px rgba(99,102,241,0.25) !important; margin-top: 8px !important;
            transition: all 0.25s ease !important;
        }
        .stButton > button:hover {
            box-shadow: 0 8px 28px rgba(99,102,241,0.38) !important;
            transform: translateY(-2px) !important;
        }
        div[data-testid="column"]:last-child .stButton > button {
            width: auto !important; background: #ffffff !important;
            border: 1px solid #e2e8f0 !important; border-radius: 10px !important;
            padding: 8px 14px !important; font-size: 1rem !important;
            letter-spacing: 0 !important; box-shadow: 0 1px 4px rgba(0,0,0,0.06) !important;
            color: #1e293b !important; margin-top: 0 !important;
        }
        div[data-testid="column"]:last-child .stButton > button:hover { transform: none !important; }
        .stTabs [data-baseweb="tab-list"] {
            background: #f1f5f9 !important; border-radius: 10px !important; padding: 4px !important; gap: 2px !important;
        }
        .stTabs [data-baseweb="tab"] {
            background: transparent !important; border-radius: 8px !important;
            color: #94a3b8 !important; font-family: 'DM Sans', sans-serif !important;
            font-size: 0.82rem !important; font-weight: 500 !important; padding: 7px 16px !important;
        }
        .stTabs [aria-selected="true"] { background: #ffffff !important; color: #6366f1 !important; font-weight: 600 !important; box-shadow: 0 1px 6px rgba(0,0,0,0.08) !important; }
        .stTabs [data-baseweb="tab-highlight"] { display: none !important; }
        .stTabs [data-baseweb="tab-panel"] { padding: 20px 0 0 0 !important; }
        div[data-testid="stMetric"] {
            background: rgba(99,102,241,0.04) !important; border: 1px solid rgba(99,102,241,0.15) !important;
            border-radius: 14px !important; padding: 22px 26px !important;
        }
        div[data-testid="stMetricValue"] { font-family: 'Syne', sans-serif !important; font-size: 2.5rem !important; color: #6366f1 !important; font-weight: 800 !important; }
        .stProgress > div > div { background: linear-gradient(90deg, #6366f1, #10b981) !important; border-radius: 4px !important; }
        .stProgress > div { background: #e2e8f0 !important; border-radius: 4px !important; height: 8px !important; }
        .stDownloadButton > button {
            background: rgba(16,185,129,0.06) !important; border: 1px solid rgba(16,185,129,0.3) !important;
            color: #059669 !important; border-radius: 10px !important;
            font-family: 'DM Sans', sans-serif !important; font-weight: 600 !important;
        }
        .stDownloadButton > button:hover { background: rgba(16,185,129,0.12) !important; transform: translateY(-1px) !important; }
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #f5f7ff; }
        ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 3px; }
        </style>
        """, unsafe_allow_html=True)

apply_theme()

# =========================
# HEADER ROW
# =========================
col_space, col_toggle = st.columns([11, 1])
with col_toggle:
    if st.button("🌙" if st.session_state.theme == "light" else "☀️"):
        st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
        st.rerun()

# =========================
# HERO SECTION
# =========================
st.markdown("""
<div class="hero-wrap">
    <div class="hero-eyebrow">✦ AI-Powered Career Tool</div>
    <div class="hero-title">
        Land Your <span class="accent">Dream Job</span><br>With a Smarter Resume
    </div>
    <div class="hero-sub">Boost ATS scores · Match job descriptions · Get hired faster</div>
    <div class="hero-divider"></div>
</div>
""", unsafe_allow_html=True)

# =========================
# SESSION DEFAULTS
# =========================
defaults = {
    "documents": None,
    "current_pdf": None,
    "temp_dir": None,
    "last_result": None,
    "resume_analysis": {},
    "optimization_suggestions": {},
    "rewritten_resume": None,
    # new features
    "interview_questions": None,
    "skills_gap": None,
    "compare_resumes_data": [],      # list of {name, documents, analysis}
    "compare_result": None,
    "chat_messages": [],
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

# =========================
# MAIN CONTENT
# =========================
left, right = st.columns([1, 1.35], gap="large")

# ---- LEFT CARD ----
with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)

    st.markdown('<span class="section-label">Step 1</span>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Job Details</div>', unsafe_allow_html=True)

    job_title = st.text_input("Job Title", placeholder="e.g. Senior Software Engineer")
    job_description = st.text_area("Job Description", height=160, placeholder="Paste the full job description here...")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<span class="section-label">Step 2</span>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Optimization Goal</div>', unsafe_allow_html=True)

    optimization_type = st.selectbox(
        "Optimization Goal",
        list(OPTIMIZATION_PROMPTS.keys()),
        label_visibility="collapsed"
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<span class="section-label">Step 3</span>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Upload Resume</div>', unsafe_allow_html=True)

    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"], label_visibility="collapsed")

    if uploaded_file and uploaded_file != st.session_state.current_pdf:
        st.session_state.current_pdf = uploaded_file
        if st.session_state.temp_dir:
            shutil.rmtree(st.session_state.temp_dir, ignore_errors=True)
        st.session_state.temp_dir = tempfile.mkdtemp()
        path = f"{st.session_state.temp_dir}/{uploaded_file.name}"
        with open(path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        st.session_state.documents = load_resume_documents(path)
        st.success("✓ Resume loaded successfully")

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button("✦ Optimize Resume", use_container_width=True):
        if not st.session_state.documents:
            st.error("⚠️ Please upload a resume PDF first.")
        elif not job_title and not job_description:
            st.error("⚠️ Please enter a Job Title or Job Description.")
        else:
            graph = create_resume_graph()
            # Save for use in new feature tabs
            st.session_state.job_title_saved = job_title
            st.session_state.job_desc_saved = job_description
            # Reset derived results when re-optimizing
            st.session_state.interview_questions = None
            st.session_state.skills_gap = None
            st.session_state.chat_messages = []

            graph_state = {
                "documents": st.session_state.documents,
                "job_title": job_title,
                "job_description": job_description,
                "optimization_query": OPTIMIZATION_PROMPTS[optimization_type],
            }

            # ── Step-by-step progress UI ──────────────────────────────────
            import time

            STEPS = [
                ("embed_docs",           "🔍", "Embedding Resume Documents"),
                ("analyze_resume",       "🧠", "Analyzing Resume Content"),
                ("generate_suggestions", "💡", "Generating Optimization Suggestions"),
                ("rewrite_resume",       "✍️",  "Rewriting Resume (ATS Optimized)"),
                ("calculate_ats_score",  "🎯", "Calculating ATS Score"),
                ("check_reanalyze",      "🔄", "Finalizing Results"),
            ]
            node_to_idx = {node_id: i for i, (node_id, _, _) in enumerate(STEPS)}

            # We'll render each step as individual st elements inside a container
            step_placeholders = []
            with st.container():
                for i, (_, icon, label) in enumerate(STEPS):
                    step_placeholders.append(st.empty())

            def update_step(idx, status):
                icon = STEPS[idx][1]
                label = STEPS[idx][2]
                if status == "running":
                    step_placeholders[idx].markdown(f"⏳ **{icon} {label}**")
                elif status == "done":
                    step_placeholders[idx].markdown(f"✅ ~~{icon} {label}~~ &nbsp; *done*")
                elif status == "error":
                    step_placeholders[idx].markdown(f"❌ {icon} {label}")
                else:
                    step_placeholders[idx].markdown(f"⬜ {icon} {label}")

            # Init all as pending
            for i in range(len(STEPS)):
                update_step(i, "pending")

            result = None
            try:
                for event in graph.stream(graph_state, stream_mode="updates"):
                    for node_name in event.keys():
                        idx = node_to_idx.get(node_name)
                        if idx is not None:
                            update_step(idx, "running")
                            time.sleep(0.25)
                            update_step(idx, "done")

                result = graph.invoke(graph_state)

            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                result = {}

            if result:
                st.session_state.last_result = result
                st.session_state.resume_analysis = result.get("resume_analysis", {})
                st.session_state.optimization_suggestions = result.get("optimization_suggestions", {})
                st.session_state.rewritten_resume = result.get("rewritten_resume")
                st.success("✅ Resume optimized successfully!")
                st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# ---- RIGHT CARD ----
with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<span class="section-label">Results</span>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">Optimization Output</div>', unsafe_allow_html=True)

    if not st.session_state.resume_analysis:
        st.markdown("""
        <div style="text-align:center; padding: 60px 0; opacity: 0.4;">
            <div style="font-size: 3rem; margin-bottom: 16px;">✦</div>
            <div style="font-family: 'DM Sans', sans-serif; font-size: 0.95rem; color: #64748b;">
                Fill in the details on the left and<br>hit <b>Optimize Resume</b> to get started.
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        tabs = st.tabs(["📊 Analysis", "💡 Suggestions", "📄 Rewritten", "🎯 ATS Score",
                         "🎤 Interview Prep", "🔍 Skills Gap", "💬 Chat"])

        # ── Tab 0: Analysis ──────────────────────────────────────────────
        with tabs[0]:
            st.json(st.session_state.resume_analysis)

        # ── Tab 1: Suggestions ───────────────────────────────────────────
        with tabs[1]:
            st.json(st.session_state.optimization_suggestions)

        # ── Tab 2: Rewritten Resume ──────────────────────────────────────
        with tabs[2]:
            st.markdown(st.session_state.rewritten_resume)
            pdf = generate_pdf(st.session_state.rewritten_resume)
            st.download_button(
                "⬇ Download Optimized PDF",
                data=pdf,
                file_name="optimized_resume.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        # ── Tab 3: ATS Score ─────────────────────────────────────────────
        with tabs[3]:
            ats = st.session_state.last_result.get("ats_score", 0)
            st.metric("ATS Compatibility Score", f"{ats}%")
            st.markdown("<br>", unsafe_allow_html=True)
            st.progress(int(ats))
            verdict = (
                "🟢 Great match! Your resume is well-optimized for this role." if ats >= 80
                else "🟡 Decent score. Apply the suggestions to push above 80." if ats >= 60
                else "🔴 Low match. Review the suggestions carefully to improve."
            )
            st.caption(verdict)

        # ── Tab 4: Interview Prep ─────────────────────────────────────────
        with tabs[4]:
            col_gen, col_regen = st.columns([3, 1])
            with col_gen:
                gen_btn = st.button("🎤 Generate Interview Questions", 
                                     use_container_width=True,
                                     key="gen_interview_btn")
            with col_regen:
                regen_btn = st.button("🔄 Reset", key="regen_interview_btn",
                                       use_container_width=True)

            if regen_btn:
                st.session_state.interview_questions = None
                st.rerun()

            if gen_btn:
                with st.spinner("Generating 10 interview questions..."):
                    qs = generate_interview_questions(
                        st.session_state.resume_analysis,
                        st.session_state.get("job_title_saved", ""),
                        st.session_state.get("job_desc_saved", ""),
                    )
                if qs:
                    st.session_state.interview_questions = qs
                    st.rerun()
                else:
                    st.error("❌ Could not generate questions. Try again.")

            if st.session_state.interview_questions:
                cat_colors = {
                    "Technical":    ("🔧", "#6366f1"),
                    "Behavioural":  ("🧠", "#10b981"),
                    "Situational":  ("💼", "#f59e0b"),
                }
                st.markdown(f"**{len(st.session_state.interview_questions)} questions generated**")
                st.markdown("---")
                for i, q in enumerate(st.session_state.interview_questions, 1):
                    cat = q.get("category", "General")
                    icon, _ = cat_colors.get(cat, ("❓", "#94a3b8"))
                    question_text = q.get("question", "")
                    hint_text = q.get("hint", "")
                    with st.expander(f"{icon} Q{i}: {question_text}"):
                        st.caption(f"**Category:** {cat}")
                        if hint_text:
                            st.info(f"💡 **Answer Hint:** {hint_text}")
            elif not gen_btn:
                st.caption("Click **Generate Interview Questions** to get started.")

        # ── Tab 5: Skills Gap ─────────────────────────────────────────────
        with tabs[5]:
            sg_col1, sg_col2 = st.columns([3, 1])
            with sg_col1:
                sg_btn = st.button("🔍 Analyze Skills Gap", use_container_width=True, key="skills_gap_btn")
            with sg_col2:
                sg_reset = st.button("🔄 Reset", use_container_width=True, key="skills_gap_reset")

            if sg_reset:
                st.session_state.skills_gap = None
                st.rerun()

            if sg_btn:
                with st.spinner("Analyzing skills gap..."):
                    gap = analyze_skills_gap(
                        st.session_state.resume_analysis,
                        st.session_state.get("job_title_saved", ""),
                        st.session_state.get("job_desc_saved", ""),
                    )
                st.session_state.skills_gap = gap
                st.rerun()

            if st.session_state.skills_gap:
                gap = st.session_state.skills_gap
                match_pct = float(gap.get("match_percentage", 0))

                col_a, col_b = st.columns([1, 2])
                with col_a:
                    st.metric("Skills Match", f"{match_pct:.0f}%")
                with col_b:
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.progress(int(min(match_pct, 100)))

                rec = gap.get("recommendation", "")
                if rec:
                    st.info(f"💡 {rec}")
                st.markdown("---")

                c1, c2, c3 = st.columns(3)
                with c1:
                    matched = gap.get("matched_skills", [])
                    st.markdown(f"**✅ Matched ({len(matched)})**")
                    for s in matched:
                        st.markdown(f"- {s}")
                with c2:
                    missing = gap.get("missing_skills", [])
                    st.markdown(f"**❌ Missing ({len(missing)})**")
                    for s in missing:
                        st.markdown(f"- {s}")
                with c3:
                    nth = gap.get("nice_to_have", [])
                    st.markdown(f"**🟡 Nice to Have ({len(nth)})**")
                    for s in nth:
                        st.markdown(f"- {s}")
            elif not sg_btn:
                st.caption("Click **Analyze Skills Gap** to compare your resume against the job.")

        # ── Tab 6: Chat ───────────────────────────────────────────────────
        with tabs[6]:
            st.caption("Ask anything about your resume, ATS score, or how to improve for this job.")

            # Display chat history
            for msg in st.session_state.chat_messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            # Chat input
            if user_input := st.chat_input("Ask about your resume..."):
                st.session_state.chat_messages.append({"role": "user", "content": user_input})
                with st.chat_message("user"):
                    st.markdown(user_input)

                with st.chat_message("assistant"):
                    with st.spinner("Thinking..."):
                        reply = chat_with_resume(
                            st.session_state.chat_messages,
                            st.session_state.resume_analysis,
                            st.session_state.get("job_title_saved", ""),
                            st.session_state.get("job_desc_saved", ""),
                        )
                    st.markdown(reply)
                st.session_state.chat_messages.append({"role": "assistant", "content": reply})

            if st.session_state.chat_messages:
                if st.button("🗑 Clear Chat", use_container_width=False):
                    st.session_state.chat_messages = []
                    st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════
# MULTI-RESUME COMPARISON  (full-width section below main columns)
# ════════════════════════════════════════════════════════════════════
st.markdown("<br>", unsafe_allow_html=True)
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<span class="section-label">Bonus Feature</span>', unsafe_allow_html=True)
st.markdown('<div class="section-title">📊 Multi-Resume Comparison</div>', unsafe_allow_html=True)
st.caption("Upload 2–3 resumes and compare them side-by-side for the same job.")

upload_cols = st.columns(3)
for ci, col in enumerate(upload_cols):
    with col:
        up = st.file_uploader(f"Resume {ci+1}", type=["pdf"], key=f"compare_pdf_{ci}")
        if up:
            already = any(r["name"] == up.name for r in st.session_state.compare_resumes_data)
            if not already:
                import tempfile, shutil
                td = tempfile.mkdtemp()
                path = f"{td}/{up.name}"
                with open(path, "wb") as f:
                    f.write(up.getbuffer())
                docs = load_resume_documents(path)
                if docs:
                    embed_state = {"documents": docs}
                    embed_state = node_embed(embed_state)
                    analyze_state = {**embed_state,
                                     "job_description": st.session_state.get("job_desc_saved", ""),
                                     "job_title": st.session_state.get("job_title_saved", "")}
                    analyze_state = node_analyze(analyze_state)
                    st.session_state.compare_resumes_data.append({
                        "name": up.name,
                        "analysis": analyze_state.get("resume_analysis", {})
                    })
                    shutil.rmtree(td, ignore_errors=True)
                    st.success(f"✓ {up.name} loaded")

if len(st.session_state.compare_resumes_data) >= 2:
    if st.button("📊 Compare Resumes", use_container_width=True):
        with st.spinner("Comparing resumes..."):
            result_cmp = compare_resumes(
                st.session_state.compare_resumes_data,
                st.session_state.get("job_title_saved", ""),
                st.session_state.get("job_desc_saved", ""),
            )
        st.session_state.compare_result = result_cmp

if st.session_state.compare_result:
    cmp = st.session_state.compare_result
    winner = cmp.get("winner", "")
    st.success(f"🏆 Best Candidate: **{winner}** — {cmp.get('winner_reason', '')}")
    st.markdown("---")

    cmp_cols = st.columns(len(cmp.get("candidates", [])))
    for ci, (cand, col) in enumerate(zip(cmp.get("candidates", []), cmp_cols)):
        with col:
            is_winner = cand.get("resume_name", "") == winner
            border = "2px solid #10b981" if is_winner else "1px solid #334155"
            st.markdown(
                f'<div style="border:{border};border-radius:12px;padding:14px;">',
                unsafe_allow_html=True
            )
            st.markdown(f"**{'🏆 ' if is_winner else ''}{cand.get('resume_name', 'Candidate')}")
            st.metric("ATS Score", f"{cand.get('ats_score', 0):.1f}%")
            st.caption(cand.get("fit_summary", ""))
            st.markdown("**✅ Strengths**")
            for s in cand.get("key_strengths", []):
                st.markdown(f"- {s}")
            st.markdown("**⚠️ Weaknesses**")
            for w in cand.get("key_weaknesses", []):
                st.markdown(f"- {w}")
            st.markdown("</div>", unsafe_allow_html=True)

    if st.button("🗑 Clear Comparison", use_container_width=False):
        st.session_state.compare_resumes_data = []
        st.session_state.compare_result = None
        st.rerun()

st.markdown('</div>', unsafe_allow_html=True)