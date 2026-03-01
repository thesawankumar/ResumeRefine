import json
import re
import numpy as np
from typing import List
from pydantic import BaseModel, Field
from dotenv import load_dotenv, find_dotenv

from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import PydanticOutputParser

load_dotenv(find_dotenv())

# =========================
# DEFAULTS
# =========================
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_GENERATIVE_MODEL = "llama-3.1-8b-instant"


# =========================
# SAFE HELPERS
# =========================

def extract_json(text: str):
    """Extract JSON from LLM response - handles markdown fences, objects, arrays."""
    try:
        # Strip markdown code fences first
        text = re.sub(r"```(?:json)?\s*", "", text).strip()
        text = text.replace("```", "").strip()
        # Try to find JSON object
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return match.group(0)
        # Try JSON array
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if match:
            return match.group(0)
        return text
    except:
        return text


def safe_resume_json(resume_analysis) -> str:
    """Safely convert resume_analysis (Pydantic or dict) to JSON string."""
    try:
        if hasattr(resume_analysis, "model_dump"):
            return json.dumps(resume_analysis.model_dump())
        if isinstance(resume_analysis, dict):
            # Values might themselves be Pydantic objects
            serializable = {}
            for k, v in resume_analysis.items():
                if hasattr(v, "model_dump"):
                    serializable[k] = v.model_dump()
                elif isinstance(v, list):
                    serializable[k] = [
                        item.model_dump() if hasattr(item, "model_dump") else item
                        for item in v
                    ]
                else:
                    serializable[k] = v
            return json.dumps(serializable)
        return json.dumps(resume_analysis)
    except Exception:
        return "{}"


def to_serializable(obj):
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return obj


# =========================
# SCHEMAS
# =========================

class ExperienceItem(BaseModel):
    company: str = ""
    duration: str = ""
    position: str = ""
    achievements: List[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str = ""
    duration: str = ""
    degree: str = ""
    cgpa: str = ""
    percentage: str = ""


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    achievements: List[str] = Field(default_factory=list)


class ResumeAnalysisSchema(BaseModel):
    key_skills: List[str] = Field(default_factory=list)
    professional_experience: List[ExperienceItem] = Field(default_factory=list)
    education: List[EducationItem] = Field(default_factory=list)
    notable_projects: List[ProjectItem] = Field(default_factory=list)
    career_progression: str = ""


class SuggestionsSchema(BaseModel):
    key_findings: List[str] = Field(default_factory=list)
    specific_improvements: List[str] = Field(default_factory=list)
    action_items: List[str] = Field(default_factory=list)


resume_parser = PydanticOutputParser(pydantic_object=ResumeAnalysisSchema)
suggestions_parser = PydanticOutputParser(pydantic_object=SuggestionsSchema)


# =========================
# EMBEDDING NODE
# =========================
def embed_documents(state):
    try:
        documents = state.get("documents", [])
        if not documents:
            raise ValueError("No documents to embed")

        # Always fallback to default — never pass None to HuggingFaceEmbeddings
        embedding_model = state.get("embedding_model") or DEFAULT_EMBEDDING_MODEL

        embedder = HuggingFaceEmbeddings(model_name=embedding_model)
        vectorstore = FAISS.from_documents(documents, embedder)

        state["vectorstore"] = vectorstore
        state["embedding_model"] = embedding_model  # persist back so ATS node can reuse
        return state

    except Exception as e:
        state["error"] = f"Embedding Error: {str(e)}"
        return state


# =========================
# ANALYZE RESUME
# =========================
def analyze_resume(state):
    try:
        vectorstore = state.get("vectorstore")
        if vectorstore is None:
            raise ValueError("Vectorstore missing")

        llm = ChatGroq(
            model_name=state.get("generative_model") or DEFAULT_GENERATIVE_MODEL,
            temperature=0
        )

        retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
        query = state.get("job_description") or state.get("job_title") or "resume"

        context_docs = retriever.invoke(query)
        context_text = "\n\n".join(doc.page_content for doc in context_docs)

        prompt = f"""
Return ONLY valid JSON.
Do not include explanation text.

{resume_parser.get_format_instructions()}

Resume Content:
{context_text}
"""

        response = llm.invoke(prompt)
        json_text = extract_json(response.content)

        try:
            parsed = resume_parser.parse(json_text)
        except:
            parsed = json.loads(json_text)

        state["resume_analysis"] = parsed
        return state

    except Exception as e:
        state["resume_analysis"] = {}
        state["error"] = f"Analyze Error: {str(e)}"
        return state


# =========================
# GENERATE SUGGESTIONS
# =========================
def generate_suggestions(state):
    try:
        llm = ChatGroq(
            model_name=state.get("generative_model") or DEFAULT_GENERATIVE_MODEL,
            temperature=0
        )

        resume_obj = to_serializable(state.get("resume_analysis", {}))
        resume_analysis_json = json.dumps(resume_obj)

        prompt = f"""
Return ONLY valid JSON.
Do not include explanation text.

{suggestions_parser.get_format_instructions()}

Resume Analysis:
{resume_analysis_json}

Job Title: {state.get("job_title", "")}
Job Description: {state.get("job_description", "")}

Optimization Request:
{state.get("optimization_query", "")}
"""

        response = llm.invoke(prompt)
        json_text = extract_json(response.content)

        try:
            parsed = suggestions_parser.parse(json_text)
        except:
            parsed = json.loads(json_text)

        state["optimization_suggestions"] = parsed
        return state

    except Exception as e:
        state["optimization_suggestions"] = {}
        state["error"] = f"Suggestion Error: {str(e)}"
        return state


# =========================
# REWRITE RESUME
# =========================
def rewrite_resume(state):
    try:
        llm = ChatGroq(
            model_name=state.get("generative_model") or DEFAULT_GENERATIVE_MODEL,
            temperature=0.3
        )

        resume_obj = to_serializable(state.get("resume_analysis", {}))
        resume_analysis = json.dumps(resume_obj)

        prompt = f"""
Rewrite the resume professionally and ATS optimized.
Make it concise, impact-driven, and job-specific.

Resume Analysis:
{resume_analysis}

Job Description:
{state.get("job_description", "")}
"""

        response = llm.invoke(prompt)
        state["rewritten_resume"] = response.content
        return state

    except Exception as e:
        state["rewritten_resume"] = ""
        state["error"] = f"Rewrite Error: {str(e)}"
        return state


# =========================
# ATS SCORING  ← FIXED
# =========================
def calculate_ats_score(state):
    try:
        # BUG WAS HERE: state.get("embedding_model") returned None
        # because app.py never set it in graph_state dict
        # Fix: always fallback to DEFAULT_EMBEDDING_MODEL
        embedding_model = state.get("embedding_model") or DEFAULT_EMBEDDING_MODEL

        embedder = HuggingFaceEmbeddings(model_name=embedding_model)

        resume_obj = to_serializable(state.get("resume_analysis", {}))
        resume_text = json.dumps(resume_obj)
        job_desc = state.get("job_description", "")

        # If no job description, can't compute meaningful score
        if not job_desc.strip():
            state["ats_score"] = 0
            return state

        resume_vector = embedder.embed_query(resume_text)
        job_vector = embedder.embed_query(job_desc)

        # Raw cosine similarity is [-1, 1]
        # Old code: similarity * 100 → could give very low scores (e.g. 0.3 * 100 = 30)
        # Fix: normalize to [0, 100] using (sim + 1) / 2
        raw_similarity = np.dot(resume_vector, job_vector) / (
            np.linalg.norm(resume_vector) * np.linalg.norm(job_vector)
        )
        score = round(float((raw_similarity + 1) / 2 * 100), 2)

        state["ats_score"] = score
        return state

    except Exception as e:
        state["ats_score"] = 0
        state["error"] = f"ATS Error: {str(e)}"
        return state


# =========================
# REANALYZE CHECK
# =========================
def check_reanalyze(state):
    state["reanalyze"] = state.get("trigger_reanalyze", False)
    return state

# =========================
# INTERVIEW QUESTIONS
# =========================
class InterviewQuestion(BaseModel):
    question: str = ""
    category: str = ""
    hint: str = ""

class InterviewQuestionsSchema(BaseModel):
    questions: List[InterviewQuestion] = Field(default_factory=list)

interview_parser = PydanticOutputParser(pydantic_object=InterviewQuestionsSchema)

def generate_interview_questions(resume_analysis, job_title: str, job_description: str,
                                  model: str = DEFAULT_GENERATIVE_MODEL) -> list:
    llm = ChatGroq(model_name=model, temperature=0.4)
    resume_json = safe_resume_json(resume_analysis)

    # Simplified prompt — no format instructions to avoid confusion
    prompt = f"""You are an expert technical interviewer.
Generate exactly 10 interview questions based on the candidate's resume and job.
Mix: 4 Technical questions, 3 Behavioural questions, 3 Situational questions.
For each question add a short 'hint' (1 sentence) on what a strong answer covers.

Return ONLY a valid JSON object in this exact format:
{{
  "questions": [
    {{"question": "...", "category": "Technical", "hint": "..."}},
    {{"question": "...", "category": "Behavioural", "hint": "..."}},
    {{"question": "...", "category": "Situational", "hint": "..."}}
  ]
}}

Resume Analysis:
{resume_json}

Job Title: {job_title}
Job Description: {job_description}
"""
    try:
        resp = llm.invoke(prompt)
        raw_text = resp.content
        json_text = extract_json(raw_text)
        data = json.loads(json_text)
        questions = data.get("questions", data) if isinstance(data, dict) else data
        # Normalise — ensure each item is a dict with required keys
        result = []
        for q in questions:
            if isinstance(q, dict):
                result.append({
                    "question": q.get("question", ""),
                    "category":  q.get("category", "General"),
                    "hint":      q.get("hint", ""),
                })
        return result
    except Exception as e:
        # Last-resort: try pydantic parser
        try:
            parsed = interview_parser.parse(json_text)
            return [q.model_dump() for q in parsed.questions]
        except Exception:
            return []


# =========================
# SKILLS GAP ANALYZER
# =========================
class SkillsGapSchema(BaseModel):
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    nice_to_have: List[str] = Field(default_factory=list)
    match_percentage: float = 0.0
    recommendation: str = ""

skills_gap_parser = PydanticOutputParser(pydantic_object=SkillsGapSchema)

def analyze_skills_gap(resume_analysis, job_title: str, job_description: str,
                        model: str = DEFAULT_GENERATIVE_MODEL) -> dict:
    llm = ChatGroq(model_name=model, temperature=0)
    resume_json = safe_resume_json(resume_analysis)
    prompt = f"""You are a talent acquisition expert.
Compare the candidate's skills against the job requirements.

Return ONLY a valid JSON object in this exact format:
{{
  "matched_skills": ["skill1", "skill2"],
  "missing_skills": ["skill3", "skill4"],
  "nice_to_have": ["skill5"],
  "match_percentage": 72.5,
  "recommendation": "Short 2-3 sentence recommendation."
}}

Resume Analysis:
{resume_json}

Job Title: {job_title}
Job Description: {job_description}
"""
    try:
        resp = llm.invoke(prompt)
        json_text = extract_json(resp.content)
        data = json.loads(json_text)
        return {
            "matched_skills": data.get("matched_skills", []),
            "missing_skills": data.get("missing_skills", []),
            "nice_to_have":   data.get("nice_to_have", []),
            "match_percentage": float(data.get("match_percentage", 0)),
            "recommendation": data.get("recommendation", ""),
        }
    except Exception:
        try:
            parsed = skills_gap_parser.parse(json_text)
            return parsed.model_dump()
        except Exception:
            return {"matched_skills": [], "missing_skills": [], "nice_to_have": [],
                    "match_percentage": 0, "recommendation": "Could not analyze."}


# =========================
# MULTI-RESUME COMPARISON
# =========================
class ResumeCompareItem(BaseModel):
    resume_name: str = ""
    ats_score: float = 0.0
    key_strengths: List[str] = Field(default_factory=list)
    key_weaknesses: List[str] = Field(default_factory=list)
    fit_summary: str = ""

class ResumeCompareSchema(BaseModel):
    candidates: List[ResumeCompareItem] = Field(default_factory=list)
    winner: str = ""
    winner_reason: str = ""

compare_parser = PydanticOutputParser(pydantic_object=ResumeCompareSchema)

def compare_resumes(resumes: list, job_title: str, job_description: str,
                    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
                    generative_model: str = DEFAULT_GENERATIVE_MODEL) -> dict:
    llm = ChatGroq(model_name=generative_model, temperature=0)
    embedder = HuggingFaceEmbeddings(model_name=embedding_model)
    job_vector = embedder.embed_query(job_description) if job_description.strip() else None

    candidates_data = []
    for r in resumes:
        name = r["name"]
        analysis = to_serializable(r["analysis"])
        resume_text = json.dumps(analysis)
        if job_vector is not None:
            rv = embedder.embed_query(resume_text)
            raw_sim = np.dot(rv, job_vector) / (np.linalg.norm(rv) * np.linalg.norm(job_vector))
            ats = round(float((raw_sim + 1) / 2 * 100), 2)
        else:
            ats = 0.0
        candidates_data.append({"name": name, "analysis": resume_text, "ats_score": ats})

    prompt = f"""You are an expert recruiter comparing multiple candidates.
Return ONLY valid JSON.
{compare_parser.get_format_instructions()}

Candidates (with ATS scores):
{json.dumps(candidates_data)}

Job Title: {job_title}
Job Description: {job_description}
"""
    resp = llm.invoke(prompt)
    json_text = extract_json(resp.content)
    try:
        parsed = compare_parser.parse(json_text)
        for c in parsed.candidates:
            for cd in candidates_data:
                if cd["name"] == c.resume_name:
                    c.ats_score = cd["ats_score"]
        return parsed.model_dump()
    except Exception:
        return json.loads(json_text)


# =========================
# RESUME CHAT
# =========================
def chat_with_resume(messages: list, resume_analysis: dict, job_title: str,
                      job_description: str, model: str = DEFAULT_GENERATIVE_MODEL) -> str:
    llm = ChatGroq(model_name=model, temperature=0.5)
    resume_json = safe_resume_json(resume_analysis)
    system = f"""You are an expert career coach and resume consultant.
You have the candidate's resume analysis and target job info.
Answer questions, suggest improvements, explain ATS scores, give career advice.
Be concise, friendly, and actionable.

Resume Analysis:
{resume_json}

Target Job: {job_title}
Job Description: {job_description}
"""
    lc_messages = [{"role": "system", "content": system}]
    for m in messages:
        lc_messages.append({"role": m["role"], "content": m["content"]})
    resp = llm.invoke(lc_messages)
    return resp.content