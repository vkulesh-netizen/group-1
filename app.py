"""Streamlit frontend for the Sleep Health Research multi-agent prototype.

Owner: Kristy Riano (frontend design and responsible AI).

The frontend talks to the compiled LangGraph workflow only through
``workflow().invoke({"question": ...})`` and reads the final ``ResearchState``
(shared_state.py). It contains no retrieval or review logic. The workflow can
save server-side JSON logs and sends in-scope questions to Groq. This module
keeps the current result in session state so the analyst can optionally rate
it after it has been displayed.
"""
import re

import streamlit as st

from feedback_log import save_analyst_rating
from pipeline import MAX_REVISIONS, build_workflow
from reflect_agent import supported
from tools import SOURCE

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
MAX_CHARS = 300

EXAMPLES = {
    "Sleep habits": "What sleep habits does CDC suggest?",
    "Sleep duration": "How many hours of sleep are recommended by age?",
    "No evidence": "How does sleep change on Mars?",
    "Out of scope": "What sleep medication should I take?",
}

# How each reviewer verdict is shown to the Research Analyst.
VERDICTS = {
    "evidence matched": (
        "success",
        "Reviewed: every statement matches a retrieved CDC passage.",
    ),
    "insufficient evidence": (
        "warning",
        "No answer given: the indexed CDC material does not cover this question, "
        "so the system abstains instead of guessing.",
    ),
    "partially supported": (
        "warning",
        "Partial answer: only the statements below are supported by retrieved CDC "
        "passages, even after one revision. Where the evidence falls short is listed underneath.",
    ),
    "unsupported draft": (
        "error",
        "Draft withheld: the reflective agent found a statement that does not "
        "match its cited evidence, and one revision did not fix it.",
    ),
    "outside scope": (
        "info",
        "Not answered: the router only accepts general sleep-health research "
        "questions, not personal or medical advice.",
    ),
}
ANSWERED = ("evidence matched", "partially supported")
REVIEWED = ("evidence matched", "partially supported", "unsupported draft", "insufficient evidence")

# Simple patterns for personal data the analyst should not type in.
PII_PATTERNS = {
    "an email address": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "a phone number": r"\b\d{3}[\s.-]?\d{3}[\s.-]?\d{4}\b",
    "an ID or health-card number": r"\b\d{6,}\b",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
@st.cache_resource
def workflow():
    """Build the LangGraph workflow once per server process."""
    return build_workflow()


def normalize(state):
    """Map the final ResearchState (shared_state.py) to the fields the UI displays."""
    return {
        "verdict": state.get("verdict", ""),
        "answer": state.get("answer", ""),
        "evidence": state.get("evidence", []),
        "draft": state.get("draft", []),
        "feedback": state.get("feedback", ""),
        "limits": state.get("limits", []),
        "revisions": state.get("revision_count", 0),
        "coverage_topics": state.get("coverage_topics", []),
    }


def find_personal_data(text):
    """Return the kinds of personal data detected in the question, if any."""
    return [label for label, pattern in PII_PATTERNS.items() if re.search(pattern, text)]


def show_verdict(verdict):
    kind, message = VERDICTS.get(verdict, ("info", f"Review outcome: {verdict}"))
    getattr(st, kind)(f"**{verdict.capitalize()}** — {message}")


def show_sources(evidence):
    st.subheader("Sources")
    for item in evidence:
        with st.container(border=True):
            st.markdown(f"**[{item['id']}]** {item['text']}")
            title = item.get("title", "CDC About Sleep")
            st.link_button(f"Open {title} · {item['id']}", item["url"])


def show_review_trace(result):
    """Explainability: show what the reflective agent compared."""
    with st.expander("How was this answer reviewed?"):
        st.markdown(
            "1. **Coordinator** checked scope. The **Delegator** assigned drafting "
            "and a catalog coverage check in parallel.\n"
            "2. **Research agent** (an LLM) called the ChromaDB retrieval tool and "
            "wrote a short summary, citing a passage for every sentence.\n"
            "3. **Reflective agent** checked that most words in every draft sentence "
            "appear in the passage it cites before anything was shown.\n"
            "4. **Router** decided the next step: publish, send the draft back once "
            "with the reviewer's instructions, or report what the evidence supports."
        )
        st.caption(f"Revisions after review: {result.get('revisions', 0)} of {MAX_REVISIONS} allowed.")
        topics = ", ".join(result.get("coverage_topics", [])) or "No keyword matches"
        st.caption(f"Catalog topic hints: {topics}. The cited passages below come from the retrieval tool.")
        evidence = {item["id"]: item["text"] for item in result.get("evidence", [])}
        rows = [
            {
                "Citation": item["id"],
                "Draft statement": item["text"],
                "Supported by evidence": "Yes" if supported(item["text"], evidence.get(item["id"], "")) else "No",
            }
            for item in result.get("draft", [])
        ]
        if rows:
            st.table(rows)
        else:
            st.caption("No draft was produced for this question.")
        if result.get("feedback"):
            st.markdown("**Reviewer instructions sent back for the revision:**")
            st.code(result["feedback"], language=None)


def run(question):
    """Run the graph on a new question and retain the result across UI reruns."""
    try:
        state = workflow().invoke({"question": question})
    except RuntimeError as exc:  # raised by make_llm() when GROQ_API_KEY is missing
        st.error(f"The research agent is not configured: {exc}")
        return
    except Exception as exc:  # network or provider error from the LLM call
        st.error(f"The research workflow failed ({type(exc).__name__}). Please try again.")
        return
    st.session_state["completed_run"] = (question, normalize(state), state.get("log_path"))


def show_result(question, result, log_path):
    """Display the reviewed answer before offering post-answer feedback."""
    # Show the reviewed output and limits before asking for optional feedback.
    # The session keeps this result visible when the rating form reruns the app.
    st.divider()
    st.markdown(f"**Question:** {question}")
    show_verdict(result["verdict"])
    if result["verdict"] in ANSWERED:
        st.markdown(result["answer"])
    else:
        st.caption(result["answer"])
    if result.get("limits"):
        st.markdown("**Where the evidence falls short**")
        st.markdown("\n".join(f"- {limit}" for limit in result["limits"]))
    if result["verdict"] in ANSWERED:
        cited = {claim_id for claim_id in re.findall(r"\[([a-z_]+)\]", result["answer"])}
        show_sources([item for item in result["evidence"] if item["id"] in cited])
    if result["verdict"] in REVIEWED:
        show_review_trace(result)
    if log_path and result["verdict"] != "outside scope":
        # A run path returned by the graph ties the form to the displayed answer.
        # No form is shown when logging is disabled.
        with st.form(f"rating:{log_path}"):
            rating = st.radio("Was this response helpful?", ("Yes", "Needs improvement"), index=None)
            if st.form_submit_button("Save feedback"):
                if rating is None:
                    st.info("Select a rating first.")
                else:
                    try:
                        save_analyst_rating(log_path, "helpful" if rating == "Yes" else "needs_improvement")
                    except OSError:
                        st.error("Feedback could not be saved. Please try again.")
                    else:
                        st.success("Feedback saved.")


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Sleep Health Research", page_icon="🌙")

with st.sidebar:
    st.header("About this tool")
    st.markdown(
        "A research assistant for **general sleep-health questions**. "
        f"Answers come only from curated passages of [CDC About Sleep]({SOURCE})."
    )
    st.markdown(
        "**Not medical advice.** For personal health concerns, talk to a "
        "health professional."
    )
    st.markdown(
        "**Privacy.** Questions are sent to an external LLM service (Groq) to "
        "write the summary. Each run, including the question, is saved as a JSON "
        "review log when logging is enabled. Optional ratings are saved separately "
        "for offline review. "
        "Do not include names, contact details, or health records."
    )
    st.markdown(
        "**Limits.** English only, one U.S. public-health source, four passages. "
        "Coverage may not fit every age group or population."
    )

st.title("🌙 Sleep Health Research")
st.caption(
    "Ask a general research question. Every answer is checked against its "
    "sources before it is shown."
)

st.write("Try an example:")
columns = st.columns(len(EXAMPLES))
for column, (label, example) in zip(columns, EXAMPLES.items()):
    if column.button(label, width="stretch"):
        st.session_state["pending"] = example

with st.form("research"):
    question = st.text_input(
        "Research question",
        placeholder="What sleep habits does CDC suggest?",
        max_chars=MAX_CHARS,
    )
    submitted = st.form_submit_button("Search and review", type="primary")

if submitted:
    st.session_state.pop("completed_run", None)
    question = question.strip()
    if not question:
        st.warning("Please type a research question.")
    elif found := find_personal_data(question):
        st.warning(
            f"Your question seems to include {', '.join(found)}. "
            "Please remove personal details and ask a general question."
        )
    else:
        run(question)
elif pending := st.session_state.pop("pending", None):
    run(pending)

if completed := st.session_state.get("completed_run"):
    show_result(*completed)
