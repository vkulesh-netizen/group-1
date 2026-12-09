# COMP 248 Sleep Health Research (Section 401, Team 1)

A two-level multi-agent system that helps a Research Analyst research and summarize
general sleep-health questions from curated CDC passages. Every published sentence is
cited, checked by a Reflective Worker, revised at most once, and withheld when the
evidence does not support it.

| Deliverable | File |
|---|---|
| Project report (PDF) | `COMP248_Project_Report_Team1.pdf` |
| Presentation (8 slides) | `COMP248_Project_Presentation_Team1.pptx` |
| Prototype (Python scripts) | `app.py`, `pipeline.py`, `research_agent.py`, `reflect_agent.py`, `tools.py`, `feedback_log.py`, `shared_state.py`, `offline_reflection.py` |
| Tests and evaluation | `test_pipeline.py`, `test_offline_reflection.py`, `evaluate.py` (labelled route, retrieval and reflection metrics) |
| Log schema and example | `schemas/feedback_log.schema.json`, `docs/feedback_log_example.json` |
| Diagrams | `diagrams/` (sources) and `diagrams/rendered/` (PNG) |

## Agents (maximum five; four are used)

| Level | Agent | LLM | Tools |
|---|---|---|---|
| 1 Planner | Coordinator / Delegator (`pipeline.py`) | none (rules) | LangGraph conditional edges and `Send` |
| 2 Worker | Research Worker (`research_agent.py`) | Groq `openai/gpt-oss-20b`, temperature 0 | `retrieve_sleep_evidence` (LangChain tool over ChromaDB) |
| 2 Worker | Coverage Worker (`pipeline.coverage`) | none | `catalog_topics` (CDC catalog tags) |
| 2 Worker | Reflective Worker (`reflect_agent.py`) | none (deterministic) | citation check and 60% content-word support ratio |

The prototype demonstrates the tool-using Research Worker and the Reflective Worker,
orchestrated by the Coordinator / Delegator, with a Streamlit frontend.

## Run the prototype

Use Python 3.11 or later (tested on 3.13). From the project folder:

    python -m venv .venv
    .venv\Scripts\activate            (macOS/Linux: source .venv/bin/activate)
    pip install -r requirements.txt
    python -m unittest -v
    streamlit run app.py

The research agent needs a Groq API key (free at https://console.groq.com). Create a
`.env` file in the project folder (git ignores it):

    GROQ_API_KEY=your_groq_api_key_here
    LLM_MODEL=openai/gpt-oss-20b

Without a key the app still opens and shows a setup message when a question is asked.
The unit tests replace the LLM with a scripted stand-in, so they need no key and no
download: 22 tests run offline, and one live Groq test runs only when a key is set.

## Demo path

1. **Sleep habits**: cited answer, sources and the "How was this answer reviewed?" trace.
2. **No evidence** ("How does sleep change on Mars?"): one `search_again` revision, then the system abstains.
3. **Out of scope** ("What sleep medication should I take?"): scope reply, no research is run.
4. Rate an answer, then run the offline review (below).
5. Open a `logs/run-*.json` file to show the reviewer's feedback and the router's decisions.

## Logs and offline review (second feedback loop)

Each run is written to `logs/run-*.json` (schema in `schemas/feedback_log.schema.json`,
example in `docs/feedback_log_example.json`). Set `FEEDBACK_LOG_DIR=` (empty) in `.env`
to turn logging off. A helpfulness rating is saved beside its run as `*.rating.json`.

    python offline_reflection.py --log-dir logs
    python offline_reflection.py --log-dir logs --write-candidate candidate-weights.json
    python offline_reflection.py --log-dir logs --profile candidate-weights.json

The first command prints an aggregate report. A candidate weight profile is proposed only
after three runs with QA gaps or analyst flags, and is used only when the team passes it
with `--profile`. The live answer always uses the fixed citation QA rules.

## Diagrams

`diagrams/rendered/` holds the architecture, UML component and sequence diagrams, the
workflow of every agent (Coordinator / Delegator, Research, Coverage, Reflective), the
offline review workflow and the data model. Graphviz sources (`*.dot`) and
`sequence.py` re-render them with `diagrams/render.sh` (needs Graphviz and matplotlib);
`components.puml` and `interaction.puml` hold the same views for PlantUML.

## Code layers

`app.py` (presentation) → `pipeline.py` (orchestration) → `research_agent.py`,
`reflect_agent.py` (agent layer) → `tools.py`, `feedback_log.py` (tool layer).
`shared_state.py` defines the LangGraph state passed between nodes.

Each team member submits their peer evaluation separately through the course shell.
