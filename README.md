# COMP 248 Sleep Health Research

Section 401, Team 1. The submission includes the
[project report](COMP248_Project_Report_Team1_Submission.pdf),
the [eight-slide deck](COMP248_Project_Presentation_Team1_Submission.pptx),
and editable PlantUML sources.

## Read the design

- [Architecture](diagrams/rendered/HealthResearchArchitecture.png)
- [UML components](diagrams/rendered/components.png)
- [UML sequence](diagrams/rendered/interaction.png)
- [Coordinator](diagrams/rendered/router_workflow.png), [research](diagrams/rendered/research_workflow.png),
  [coverage](diagrams/rendered/CoverageWorkflow.png), and [review](diagrams/rendered/reflect_workflow.png) workflows
- [Live and offline feedback](diagrams/rendered/TwoFeedbackLoops.png)

## Run the prototype

Use Python 3.13. From the extracted project directory:

    py -3.13 -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe -m unittest -v
    .venv\Scripts\python.exe -m streamlit run app.py

The research agent needs a Groq API key (free at https://console.groq.com). Create a `.env` file in the project directory, which git ignores:

    GROQ_API_KEY=your_groq_api_key_here
    LLM_MODEL=openai/gpt-oss-20b

The unit tests replace the LLM with a scripted stand-in and run without a key. One extra test calls Groq and is skipped when no key is set. No embedding download is needed.

The prototype indexes four curated paraphrases from CDC About Sleep in an in-memory Chroma collection. The Coordinator checks scope and produces a typed plan. The LangGraph Delegator uses `Send` to run drafting and a catalog coverage check in parallel. The research agent uses the retrieval tool and writes a cited draft. The coverage worker uses the catalog tool and returns topic hints. Once both finish, the Reflective Worker checks the cited claims. The router publishes, requests one revision, or reports evidence limits.

Each run is logged to `logs/run-*.json` (git-ignored; schema in `schemas/feedback_log.schema.json`, example in `docs/feedback_log_example.json`). Set `FEEDBACK_LOG_DIR=` (empty) in `.env` to turn logging off.

After seeing an answer, the analyst can save a helpfulness rating. The app
saves it beside the QA log as `*.rating.json`. Run the offline review from the
project folder with `py -3.13 offline_reflection.py --log-dir logs`. Pass the
configured log directory if it differs from `logs`. The command prints an
aggregate JSON report and requires no API key. The [overall architecture](diagrams/architecture.puml)
and [offline workflow](diagrams/offline_reflection.puml) show how the two loops
connect. For the demo, use the [two feedback loops diagram](diagrams/rendered/TwoFeedbackLoops.png).
See [reflection and adaptation](docs/reflection_and_adaptation.md) for
the Lab 10 and 11 mapping and demo steps.

Week 11 profile demo (requires at least three saved runs with QA gaps or analyst
flags):

    py -3.13 offline_reflection.py --log-dir logs --write-candidate candidate-weights.json
    py -3.13 offline_reflection.py --log-dir logs --profile candidate-weights.json

Use the second command only after team review. Profiles change the ranking of
offline recommendations. The live answer continues to use the citation QA workflow.

Code layers: `app.py` (presentation), `pipeline.py` (orchestration), `research_agent.py` and `reflect_agent.py` (agent layer), `tools.py` and `feedback_log.py` (tool layer).

Try the example questions in the Streamlit app. The tests also show the reviewer flagging an invented claim and a citation to a passage that was never retrieved.

The report retains the team's meeting register and documents the Teams
decisions that informed the current prototype. Each team member submits
their peer evaluation separately through the course shell.
