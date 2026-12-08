# Reflection and adaptation

GitHub main at `ad8e3b6` incorporates PRs #8 and #9. The Group 1 Teams discussion
on November 26 and 30 calls for an offline loop after the displayed answer,
a JSON feedback record, and diagrams that correspond to the implementation.

| Stage | Python entry point | Result |
|---|---|---|
| Scope selection and live routing | `pipeline.select` and `route_after_review` | Scope reply, publish, revise once, or report limits |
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
