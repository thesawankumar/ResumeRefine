import streamlit as st
import shutil
import tempfile
import json
from utils import display_pdf_preview, load_resume_documents, OPTIMIZATION_PROMPTS, generate_pdf
from graph import create_resume_graph


# =========================
# STYLE (Optional Polish)
# =========================
st.markdown("""
<style>
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 16px;
        padding: 10px 20px;
    }
</style>
""", unsafe_allow_html=True)


# =========================
# FORMAT HELPERS
# =========================

def format_list(title, items):
    if not items:
        return f"### {title}\n_No data available._"
    bullets = "\n".join(f"- {item}" for item in items)
    return f"### {title}\n{bullets}"


def format_experience(items):
    if not items:
        return "### 💼 Professional Experience\n_No data available._"
    output = "### 💼 Professional Experience\n"
    for exp in items:
        output += f"\n**{exp.get('position','')} – {exp.get('company','')}**  \n"
        output += f"_Duration: {exp.get('duration','')}_\n"
        for ach in exp.get("achievements", []):
            output += f"- {ach}\n"
    return output


def format_education(items):
    if not items:
        return "### 🎓 Education\n_No data available._"
    output = "### 🎓 Education\n"
    for edu in items:
        output += (
            f"- **{edu.get('degree','')}**, {edu.get('institution','')} "
            f"({edu.get('duration','')})\n"
        )
    return output


def format_projects(items):
    if not items:
        return "### 🚀 Notable Projects\n_No data available._"
    output = "### 🚀 Notable Projects\n"
    for proj in items:
        output += f"\n**{proj.get('name','')}**  \n"
        output += f"{proj.get('description','')}\n"
        for ach in proj.get("achievements", []):
            output += f"- {ach}\n"
    return output




# =========================
# MAIN APP
# =========================

def main():
    st.set_page_config(
        page_title="Resume Optimizer",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    

    st.markdown(
        """
        <h1 style="text-align:center;">📄 AI Resume Optimizer</h1>
        <p style="text-align:center; color:gray;">
        Optimize your resume for ATS & job roles using AI
        </p>
        """,
        unsafe_allow_html=True
    )

    # =========================
    # SESSION STATE
    # =========================
    session_defaults = {
        "resume_analysis": {},
        "optimization_suggestions": {},
        "current_pdf": None,
        "documents": None,
        "temp_dir": None,
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "generative_model": "llama-3.1-8b-instant",
        "last_result": None,
        "rewritten_resume": None,
    }

    for k, v in session_defaults.items():
        st.session_state.setdefault(k, v)

    # =========================
    # SIDEBAR
    # =========================
    with st.sidebar:
        st.divider()
        st.header("⚙️ Configuration")

        st.session_state.generative_model = st.selectbox(
            "LLM Model",
            ["llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        )

        st.session_state.embedding_model = st.selectbox(
            "Embedding Model",
            [
                "sentence-transformers/all-MiniLM-L6-v2",
                "sentence-transformers/all-mpnet-base-v2",
            ],
        )

        st.divider()
        st.subheader("📤 Upload Resume")

        uploaded_file = st.file_uploader(
            "Upload PDF Resume",
            type=["pdf"]
        )

        if uploaded_file and uploaded_file != st.session_state.current_pdf:
            st.session_state.current_pdf = uploaded_file

            if st.session_state.temp_dir:
                shutil.rmtree(st.session_state.temp_dir, ignore_errors=True)

            st.session_state.temp_dir = tempfile.mkdtemp()
            path = f"{st.session_state.temp_dir}/{uploaded_file.name}"

            with open(path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            st.session_state.documents = load_resume_documents(path)
            st.success("Resume loaded successfully")
            display_pdf_preview(uploaded_file)

    left, right = st.columns([1, 1.4])

    # =========================
    # LEFT SIDE (INPUT)
    # =========================
    with left:
        st.subheader("🧾 Job Details")

        job_title = st.text_input("Job Title")
        job_description = st.text_area("Job Description", height=180)

        optimization_type = st.selectbox(
            "Optimization Goal",
            list(OPTIMIZATION_PROMPTS.keys())
        )

        st.divider()

        if st.button("🚀 Optimize Resume", use_container_width=True):
            if not st.session_state.documents:
                st.error("Please upload a resume PDF.")
                st.stop()

            if not job_title or not job_description:
                st.error("Job title & description are required.")
                st.stop()

            graph = create_resume_graph()

            graph_state = {
                "documents": st.session_state.documents,
                "embedding_model": st.session_state.embedding_model,
                "generative_model": st.session_state.generative_model,
                "job_title": job_title,
                "job_description": job_description,
                "optimization_query": OPTIMIZATION_PROMPTS[optimization_type],
            }

            with st.spinner("Analyzing & optimizing resume..."):
                result = graph.invoke(graph_state)

            if result.get("error"):
                st.error(result["error"])
                st.stop()

            st.session_state.last_result = result

            ra = result.get("resume_analysis", {})
            if hasattr(ra, "model_dump"):
                ra = ra.model_dump()

            sug = result.get("optimization_suggestions", {})
            if hasattr(sug, "model_dump"):
                sug = sug.model_dump()

            st.session_state.resume_analysis = ra
            st.session_state.optimization_suggestions = sug
            st.session_state.rewritten_resume = result.get("rewritten_resume")

            st.success("Resume optimized successfully!")

    # =========================
    # RIGHT SIDE (TABS)
    # =========================
    with right:
        st.subheader("📊 Optimization Results")

        if not st.session_state.resume_analysis:
            st.info("Upload and optimize to see results here.")
        else:
            tab1, tab2, tab3, tab4, tab5 = st.tabs([
                "📊 Analysis",
                "💡 Suggestions",
                "📝 Rewritten Resume",
                "📈 ATS Score",
                "🔍 Raw JSON"
            ])

            # Analysis Tab
            with tab1:
                st.markdown(
                    format_list("🧠 Key Skills", st.session_state.resume_analysis.get("key_skills"))
                    + "\n\n"
                    + format_experience(st.session_state.resume_analysis.get("professional_experience"))
                    + "\n\n"
                    + format_education(st.session_state.resume_analysis.get("education"))
                    + "\n\n"
                    + format_projects(st.session_state.resume_analysis.get("notable_projects"))
                    + "\n\n"
                    + f"### 📈 Career Progression\n{st.session_state.resume_analysis.get('career_progression','_No data_')}"
                )

            # Suggestions Tab
            with tab2:
                st.markdown(
                    format_list("🔎 Key Findings", st.session_state.optimization_suggestions.get("key_findings"))
                    + "\n\n"
                    + format_list("🚀 Improvements", st.session_state.optimization_suggestions.get("specific_improvements"))
                    + "\n\n"
                    + format_list("✅ Action Items", st.session_state.optimization_suggestions.get("action_items"))
                )

            # Rewritten Resume Tab
            with tab3:
                if st.session_state.rewritten_resume:
                    st.markdown(st.session_state.rewritten_resume)

                    pdf_buffer = generate_pdf(st.session_state.rewritten_resume)
                    st.download_button(
                        "📥 Download Optimized Resume (PDF)",
                        data=pdf_buffer,
                        file_name="optimized_resume.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                else:
                    st.info("No rewritten resume generated.")

            # ATS Score Tab
            with tab4:
                ats_score = st.session_state.last_result.get("ats_score")

                if ats_score is not None:
                    colA, colB = st.columns([1, 2])

                    with colA:
                        st.metric("ATS Score", f"{ats_score}%")

                    with colB:
                        st.progress(min(int(ats_score), 100))

                    if ats_score >= 80:
                        st.success("Excellent ATS alignment.")
                    elif ats_score >= 60:
                        st.warning("Moderate alignment. Can improve.")
                    else:
                        st.error("Low ATS match. Needs optimization.")
                else:
                    st.info("ATS score not available.")

            # Raw JSON Tab
            with tab5:
                st.json(st.session_state.last_result or {})


if __name__ == "__main__":
    main()