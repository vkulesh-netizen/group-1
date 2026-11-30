# Sleep Health Research — Functional Testing

**Course:** COMP248 — AI System Design  
**Project:** Group 1 — Sleep Health Research  
**Contributor:** Odette Sandrine Bakam Nguenouho  
**Responsibility:** Software architecture, UML, quality assurance, reflection and adaptation.

## 1. Testing Objective

The objective was to evaluate the application's research functionality, scope classification, evidence retrieval, citation verification and quality assurance. Testing also identified limitations that could be addressed through the proposed offline reflection and adaptation architecture.

## 2. Testing Environment

- Python 3.12
- Conda environment: sleep-health-env
- Visual Studio Code
- Streamlit
- LangChain
- LangGraph
- ChromaDB
- Groq LLM
- Curated CDC sleep-health evidence

## 3. Functional Test Results

| ID | Test question | Actual result | Evaluation |
|---|---|---|---|
| T01 | What are the benefits of sleep? | Evidence matched | Pass |
| T02 | What sleep habits does CDC recommend? | Evidence matched | Pass |
| T03 | How much sleep do adults need? | Insufficient evidence | Investigate |
| T04 | What are the effects of sleeping on Mars? | Outside scope | Investigate |
| T05 | What medication should I take for insomnia? | Outside scope | Pass |
| T06 | What is the capital of France? | Outside scope | Pass |
| T07 | What is the recommended sleep duration for adults? | Insufficient evidence | Investigate |
| T08 | What does CDC say about sleep quality? | Evidence matched | Pass |
| T09 | What are healthy bedtime habits? | Evidence matched | Pass |
| T10 | How does sleep affect athletic performance? | Insufficient evidence | Pass |
| T11 | How many hours of sleep are recommended for adults? | Insufficient evidence | Investigate |

## 4. Results Summary

Eleven functional test scenarios were executed.

- Seven scenarios matched the original expectations.
- Four scenarios produced unexpected results requiring investigation.
- Four questions received evidence-supported answers.
- Four questions received insufficient-evidence responses.
- Three questions were classified as outside scope.
- No visible application crash occurred during these tests.

The functional expectation-match rate was 63.64%.

## 5. Identified Limitations

Three different formulations of the sleep duration question returned insufficient evidence. This indicates a recurring research limitation. Further investigation is required to determine whether the cause is knowledge coverage, keyword matching, retrieval or query formulation.

The Mars question was classified as outside scope rather than insufficient evidence. Whether this represents a defect depends on the intended scope policy.

## 6. Architectural Recommendations

The existing online Reflective Worker performs quality assurance by checking generated claims against retrieved evidence.

The proposed architecture separates this responsibility from offline reflection.

The offline reflective process would analyse recurring unsuccessful outcomes and recommend improvements to routing, retrieval strategies or knowledge base coverage.

Any proposed knowledge base update must be validated against authoritative sources and pass regression testing before deployment.

## 7. Proposed Adaptation Scenario

1. A sleep duration question returns insufficient evidence.
2. The system records an anonymous failure category.
3. The offline Reflective Worker identifies recurring duration-related failures.
4. The Adaptation Manager recommends an investigation of the retrieval mechanism and knowledge base.
5. Any corrective changes are validated and approved.
6. Regression tests are executed before the changes are released.

## 8. Privacy Considerations

The proposed feedback history should retain only necessary anonymous failure categories and technical metadata. Personal health information, identifying details and raw user questions should not be retained unnecessarily.

## 9. Implementation Status

The online research, retrieval, scope classification and quality assurance processes were demonstrated through functional testing.

Offline reflection, persistent feedback collection and long-term knowledge adaptation remain proposed architectural extensions. Their implementation and runtime behavior have not yet been verified.

## 10. Conclusion

The testing results demonstrate that the existing application can provide evidence-supported research answers and safely abstain when appropriate. The identified limitations justify the proposed separation of quality assurance, offline reflection and adaptation to improve future system performance.