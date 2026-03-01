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
    try:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return match.group(0)
        return text
    except:
        return text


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