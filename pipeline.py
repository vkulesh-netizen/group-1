"""Orchestration layer: the LangGraph sleep-health research workflow.

Layers
  Orchestration (this file)  Coordinator: scope and typed worker plan.
                             Delegator: Send assignments and review routing.
  Agent layer                research_agent.py (Research Worker, LLM)
                             reflect_agent.py  (Reflective Worker, deterministic)
  Tool layer                 tools.py (retrieval tool + ChromaDB)
                             feedback_log.py (JSON chat and feedback logs)

Reflection and adaptation loop
  research -> reflect -> route_after_review:
    pass                              -> publish
    gap found, revision_count < 1     -> revise -> research (with the reviewer's instructions)
    gap found after one revision      -> report_limits (what the evidence supports, and where
                                         it falls short)
  Every path ends in record, which writes the JSON log.

  The graph handles one question. Streamlit can subsequently save an analyst
  rating keyed to that run. The separate offline_reflection.py entry point
  examines completed runs so historical analysis adds no model call or latency
  to the live research workflow.
"""
import os
import re

from langchain.agents import create_agent
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from feedback_log import chat_log, write_log
from reflect_agent import feedback_message, limits_of, review_draft
from research_agent import SYSTEM_PROMPT, make_llm, run_research_agent
from shared_state import ResearchState
from tools import build_retrieval_tool, catalog_topics, tokens

MAX_REVISIONS = 1
DEFAULT_LOG_DIR = "logs"


# Planning block. The Coordinator first decides whether this question belongs
# in the prototype. A scope reply skips the worker tasks entirely.
SLEEP_TERMS = {"sleep", "sleeping", "asleep", "bedtime"}
# Personal wording ("should I", "my sleep", "for me") or a request for clinical
# advice. A bare "me" is not personal on its own: "tell me what CDC says" is a
# normal research request, so only "for me" / "to me" count.
PERSONAL = re.compile(
    r"\b(i|i'm|i've|my|mine)\b|\b(for|to) me\b"
    r"|\b(diagnos\w*|dosage|dose|prescri\w*|treat\w*|medicat\w*|supplement\w*|melatonin|pills?)\b"
)


def select(state):
    """Planner/Router, first decision: send in-scope questions to research."""
    question = state["question"].lower()
    in_topic = tokens(question) & SLEEP_TERMS
    return "research" if in_topic and not PERSONAL.search(question) else "scope_reply"


def coordinate(state):
    """Plan the approved workers with typed routing data and a scope guard."""
    workers = ["initial_research", "coverage"] if select(state) == "research" else []
    return {"plan": {"workers": workers}}


def delegate(state):
    """Dispatch independent workers in parallel using the Week 12 Send pattern.

    Only the Research Worker calls Groq. The coverage task uses the local
    topic catalog and writes a separate result field, so no worker can
    overwrite another worker's results in the parallel step.
    """
    workers = state["plan"]["workers"]
    return [Send(worker, {"question": state["question"]}) for worker in workers] or "scope_reply"


def coverage(state):
    """Find catalog topic hints for transparency, without producing evidence."""
    return {"coverage_topics": catalog_topics(state["question"])}


# Review block. The worker returns evidence checks. The Delegator owns the
# decision to publish, revise once, or show only the supported claims.
def route_after_review(state):
    """Planner/Router, second decision: who decides the next step after reflection.

    The Reflective Worker only reports gaps; this router decides whether to
    publish, send the draft back once with the reviewer's instructions, or tell
    the analyst what the evidence supports and where it falls short.
    """
    if state["review"]["verdict"] == "pass":
        return "publish"
    if state.get("revision_count", 0) < MAX_REVISIONS:
        return "revise"
    return "report_limits"


def decision(state, step, reason):
    return {"actor": "langgraph_router", "attempt": state.get("revision_count", 0),
            "decision": step, "reason": reason}


def reflect(state):
    """Reflective Worker node: review the current draft against its evidence."""
    review = review_draft(state.get("evidence", []), state.get("draft", []))
    return {"review": review, "trace": [
        {"actor": "reflective_worker", "attempt": state.get("revision_count", 0), "review": review}
    ]}


def revise(state):
    attempt = state.get("revision_count", 0)
    gaps = ", ".join(sorted({gap["gap"] for gap in state["review"]["gaps"]}))
    return {
        "revision_count": attempt + 1,
        "feedback": feedback_message(state["review"], attempt),
        "trace": [decision(state, "revise", f"Gaps found ({gaps}); revision {attempt + 1} of {MAX_REVISIONS}.")],
    }


def publish(state):
    claims = state["review"]["claims"]
    return {
        "verdict": "evidence matched",
        "answer": "\n\n".join(f'{claim["claim"]} [{claim["citation"]}]' for claim in claims),
        "limits": [],
        "trace": [decision(state, "publish", "Every claim is supported by its cited passage.")],
    }


def report_limits(state):
    """Tell the analyst what the evidence supports and where it falls short."""
    review = state["review"]
    backed = [claim for claim in review["claims"] if claim["supported"]]
    if backed:
        verdict = "partially supported"
        answer = "\n\n".join(f'{claim["claim"]} [{claim["citation"]}]' for claim in backed)
    elif review["verdict"] == "insufficient":
        verdict = "insufficient evidence"
        answer = "The indexed CDC material did not match this question."
    else:
        verdict = "unsupported draft"
        answer = "The review found a claim without matching evidence, and the revision did not fix it."
    return {
        "verdict": verdict,
        "answer": answer,
        "limits": limits_of(review),
        "trace": [decision(state, "report_limits",
                           f"Gaps remain after {state.get('revision_count', 0)} revision(s).")],
    }


def scope_reply(state):
    return {
        "verdict": "outside scope",
        "answer": "Ask a general research question about sleep health.",
        "limits": [],
        "trace": [decision(state, "scope_reply", "Not a general sleep question, or asks for personal advice.")],
    }


def build_workflow(llm=None, log_dir=None):
    """Compile the LangGraph workflow.

    ``llm`` defaults to the Groq model in .env. ``log_dir`` defaults to the
    FEEDBACK_LOG_DIR environment variable, or "logs"; an empty string turns
    the JSON logs off.
    """
    if log_dir is None:
        log_dir = os.getenv("FEEDBACK_LOG_DIR", DEFAULT_LOG_DIR)
    # Bind the retrieval tool to the single model-backed worker. Passing a
    # scripted model here lets the tests exercise the real graph offline.
    agent = create_agent(
        llm or make_llm(), [build_retrieval_tool()],
        system_prompt=SYSTEM_PROMPT, name="research_worker",
    )

    def research(state):
        attempt = state.get("revision_count", 0)
        feedback = state.get("feedback") if attempt else None
        result = run_research_agent(agent, state["question"], feedback)
        # A revision can cite passages retrieved on either attempt. The draft
        # is replaced, while the evidence is merged by ID to retain provenance.
        evidence = {item["id"]: item for item in state.get("evidence", [])}
        for item in result["evidence"]:
            evidence.setdefault(item["id"], item)
        return {
            "revision_count": attempt,
            "evidence": list(evidence.values()),
            "draft": result["draft"],
            "trace": [{
                "actor": "research_worker",
                "attempt": attempt,
                "feedback_received": feedback,
                "messages": chat_log(result["messages"]),
                "output": {"evidence_ids": [item["id"] for item in result["evidence"]],
                           "draft": result["draft"]},
            }],
        }

    def record(state):
        return {"log_path": write_log(log_dir, state, MAX_REVISIONS) if log_dir else ""}

    # Graph wiring block. Each node returns only the state fields it changes.
    # The join below waits for both initial tasks before reviewing the draft.
    graph = StateGraph(ResearchState)
    for name, node in [("coordinate", coordinate), ("initial_research", research),
                       ("coverage", coverage), ("research", research),
                       ("reflect", reflect), ("revise", revise),
                       ("publish", publish), ("report_limits", report_limits),
                       ("scope_reply", scope_reply), ("record", record)]:
        graph.add_node(name, node)
    graph.add_edge(START, "coordinate")
    graph.add_conditional_edges("coordinate", delegate, ["initial_research", "coverage", "scope_reply"])
    # A list of start nodes creates a join: QA sees the merged results once.
    # A revision runs only the writer and reuses the original coverage result.
    graph.add_edge(["initial_research", "coverage"], "reflect")
    graph.add_edge("research", "reflect")
    graph.add_conditional_edges("reflect", route_after_review,
                                {"publish": "publish", "revise": "revise", "report_limits": "report_limits"})
    graph.add_edge("revise", "research")
    for name in ("publish", "report_limits", "scope_reply"):
        graph.add_edge(name, "record")
    graph.add_edge("record", END)
    return graph.compile()
