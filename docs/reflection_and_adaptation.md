# Reflection and adaptation

GitHub main at `ad8e3b6` incorporates PRs #8 and #9. The Group 1 Teams discussion
on November 26 and 30 calls for an offline loop after the displayed answer,
a JSON feedback record, and diagrams that correspond to the implementation.

| Stage | Python entry point | Result |
|---|---|---|
| Scope selection and live routing | `pipeline.select` and `route_after_review` | Scope reply, publish, revise once, or report limits |
| CWD planning and dispatch | `pipeline.coordinate` and `delegate` | Typed plan and parallel LangGraph assignments |
| Coverage check | `pipeline.coverage` and `tools.catalog_topics` | Topic hints from catalog tags |
| Online quality assurance | `reflect_agent.review_draft` | Citation checks, lexical support, gaps and instructions |
| Immediate adaptation | `pipeline.revise` | Research gets gap-specific instructions for one more attempt |
| Post-answer feedback | `app.show_result` and `feedback_log.save_analyst_rating` | Optional rating in a JSON sidecar keyed to the run |
| Offline reflection | `offline_reflection.analyze` | Prioritized recommendations in an aggregate JSON report |
| Long-term adaptation | Project team review | Approved changes to the prompt, retrieval, or corpus after regression testing |

## Lab techniques in the project

**Lab 10 Lab 1 (Utility Function)** evaluates candidates with a weighted sum
and selects higher-scoring options. Here the candidates are improvement
categories. Priority equals affected runs plus twice the unresolved runs plus
analyst-flagged runs in the category. These are project-chosen demonstration
weights. Each gap counts once per run and ties sort by category. A rating
co-occurs with a gap for scoring purposes and does not establish its cause.
The offline activity diagram follows the lab's decision-and-score layout,
including an explicit path for an empty batch.

**Lab 11 (Metareasoning)** uses saved feedback to improve future decisions.
This project reads prior feedback as a batch and recommends changes for the
team to review. The team applies any approved changes manually. The lexical
support check is a classroom heuristic with limited semantic accuracy.
The two-loop diagram adapts Lab 11's persistent-memory workflow (Figure 2),
with JSON recording the analyst response for a later run of the analyzer.
The offline activity diagram also adapts the review gate from Lab 11 Lab 2.
The team looks for sufficient evidence, tests a candidate change, and approves
it before release.

**Week 11 Labs 1 and 2.** Persistent JSON logs feed sequential stages for
collecting feedback, ranking improvements, and proposing a normalized weight
profile. Three distinct runs with a QA gap or a needs-improvement flag are
required before a proposal. Each criterion gets a multiplier from 1.00 to
1.10 based on its share of those runs, followed by normalization. The initial
profile is 0.25 frequency, 0.50 unresolved gaps, and 0.25 analyst flags.
Selecting an approved profile is explicit. Running the report again against
the same data and active profile gives the same candidate. This implements
the Lab 2 role separation in the project's existing LangGraph/Python stack.

**Week 11 Lab 3.** The transparency panel identifies the catalog lookup,
retrieved passages, model-generated draft, and deterministic checks. Topic
hints describe the catalog. Only passage IDs returned by retrieval qualify
as evidence.

**Week 12 CWD Lab.** The Coordinator writes a typed plan, the Delegator sends
two initial assignments, and LangGraph joins their separate state updates
before QA. Scope replies skip the workers. A revision repeats drafting
and QA while keeping the catalog result. Local JSON records provide a
trace of model messages, tool calls, coverage hints, and review decisions.

## Demo

1. Run the Streamlit app as described in the README. Ask a general question
   such as “What sleep habits does CDC suggest?”
2. Show the citations and review trace. Save a rating after the response.
3. Try “How does sleep change on Mars?” to demonstrate one retry and an
   evidence limit. Rate that result as needing improvement.
4. Run `py -3.13 offline_reflection.py --log-dir logs`. Explain how the two
   runs contribute to the categories and scores. The report omits questions,
   claims and transcripts. Those still reside in the enabled QA logs.
5. Use the overall architecture and offline activity diagrams to trace the
   data from the live QA log and rating through ranking and team review.

See [overall architecture](../diagrams/architecture.puml),
[component diagram](../components.puml), and
[offline activity diagram](../diagrams/offline_reflection.puml).
