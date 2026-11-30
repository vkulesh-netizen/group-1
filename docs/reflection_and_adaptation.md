
# Reflection and Adaptation Architecture

## 1. Purpose

This architecture extension addresses the separation of
quality assurance, reflection and adaptation in the
Sleep Health Research system.

The current Reflective Worker performs online quality
assurance by comparing generated claims with retrieved
CDC evidence.

The proposed Offline Reflective Worker examines previous
failures to improve future system performance.

## 2. Current Implementation

- Streamlit frontend.
- Deterministic scope selection.
- LangGraph orchestration.
- LangChain tool-using Research Worker.
- Groq-hosted openai/gpt-oss-20b model.
- ChromaDB ephemeral collection.
- Four curated CDC passages.
- Deterministic lexical quality assurance.

The current main branch does not implement QA-triggered
adaptation, persistent feedback history or offline
reflection.

## 3. Proposed Architecture

### Online quality assurance

Checks whether generated claims are supported by
retrieved evidence.

### Immediate adaptation

Uses QA feedback to revise the current research attempt.
A maximum of one additional attempt is proposed.

### Offline reflection

Analyses accumulated feedback to identify recurring
failures and knowledge gaps.

### Long-term adaptation

Uses approved recommendations to improve knowledge
coverage, retrieval behaviour or research prompts.

## 4. Design Patterns

### Routing Pattern

The Planner / Router classifies questions and selects
the appropriate workflow.

### Tool-Using Agent

The Research Worker uses an LLM to select retrieval
queries and invoke a LangChain tool.

### Retrieval-Augmented Generation

The Research Worker generates cited summaries using
retrieved CDC passages.

### Evaluator-Optimizer Pattern

The proposed Quality Assurance Worker evaluates the
draft and provides feedback for a revised research
attempt.

### Reflection Pattern

The proposed offline worker analyses historical
failures and recommends improvements.

### Batch Processing

Offline analysis processes accumulated feedback
independently of individual requests.

### Separation of Concerns

Research, quality assurance, routing, reflection and
knowledge management have distinct responsibilities.

## 5. Proposed Interface Contracts

| Interface | Operation |
|---|---|
| IReviewRouting | route_review(state) |
| IFeedbackLog | log_review(event) |
| IFeedbackHistory | read_feedback() |
| IOfflineReflection | analyse_failures() |
| IAdaptation | apply_approved_changes() |
| IKnowledgeValidation | validate_candidate(record) |
| IKnowledgeStorage | load(), save() |
| IIndexManagement | rebuild_index() |

These are conceptual architectural contracts rather
than implemented Python abstract interfaces.

## 6. Proposed Feedback Record

A feedback record may contain:

- Anonymous run identifier.
- Timestamp.
- General research topic.
- QA verdict.
- Failure category.
- Retrieved evidence IDs.
- Retry count.
- Final outcome.
- Knowledge base version.

Raw personal health questions should not be retained
unless there is a justified and approved requirement.

## 7. Proposed Knowledge Record

An approved knowledge record may contain:

- Unique evidence ID.
- Evidence text.
- Retrieval keywords.
- Source URL.
- Source section.
- Verification date.
- Approval status.
- Corpus version.

## 8. Architectural Trade-offs

Immediate adaptation improves the opportunity to
recover from a failed draft but may increase latency
and LLM usage.

Offline reflection supports long-term improvement but
requires feedback storage and maintenance.

Versioned knowledge storage improves reproducibility
but introduces validation and release procedures.

Human approval reduces the risk of adding unsupported
health information but requires additional effort.

The existing lexical QA mechanism is simple and
testable but cannot guarantee semantic or clinical
correctness.

## 9. Proposed Acceptance Tests

- Supported draft is published without retry.
- Unsupported draft triggers one revision.
- A second failed review returns limitations.
- Feedback records contain no unnecessary personal data.
- Recurring failures produce an improvement report.
- Unapproved knowledge changes are rejected.
- Approved changes pass regression tests before release.
- Updated evidence is available after index rebuilding.

## 10. Implementation Status

The architecture is a proposed extension based on
main commit 004fce4.

The Python implementation remains unchanged by this
architecture contribution.

The proposed interfaces and runtime behaviour require
group agreement, implementation and integration testing.

## 11. References

CDC - About Sleep
https://www.cdc.gov/sleep/about/index.html

LangGraph
https://docs.langchain.com/oss/python/langgraph/overview

LangChain
https://docs.langchain.com/oss/python/langchain/overview

ChromaDB
https://docs.trychroma.com/

Groq
https://console.groq.com/docs/overview

Anthropic - Building Effective Agents
https://www.anthropic.com/research/building-effective-agents
