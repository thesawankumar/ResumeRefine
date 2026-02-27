from langgraph.graph import StateGraph, START, END

from nodes import embed_documents, analyze_resume, generate_suggestions, check_reanalyze, rewrite_resume, calculate_ats_score


def create_resume_graph():
    graph = StateGraph(dict)

    graph.add_node("embed_docs", embed_documents)
    graph.add_node("analyze_resume", analyze_resume)
    graph.add_node("generate_suggestions", generate_suggestions)
    graph.add_node("rewrite_resume", rewrite_resume)
    graph.add_node("calculate_ats_score", calculate_ats_score)
    graph.add_node("check_reanalyze", check_reanalyze)

    graph.set_entry_point("embed_docs")

    graph.add_edge("embed_docs", "analyze_resume")
    graph.add_edge("analyze_resume", "generate_suggestions")
    graph.add_edge("generate_suggestions", "rewrite_resume")
    graph.add_edge("rewrite_resume", "calculate_ats_score")
    graph.add_edge("calculate_ats_score", "check_reanalyze")

    graph.add_conditional_edges(
        "check_reanalyze",
        lambda state: "reanalyze" if state.get("reanalyze") else "end",
        {
            "reanalyze": "analyze_resume",
            "end": END
        }
    )

    return graph.compile()