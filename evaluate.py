"""Offline evaluation of routing, retrieval and reflection on a small labelled set.

Run:  python evaluate.py          (no API key needed; prints a JSON report)

* Route accuracy: share of labelled questions that select() sends to the expected path.
* Retrieval (in-scope questions with a labelled relevant passage): the question text is
  used as the tool query, which is what the Research Worker's keyword query approximates.
  Precision@3 = relevant passages returned / passages returned (at most 3);
  Recall@3 = relevant passages returned / relevant passages; Hit@1 = top passage relevant;
  MRR = mean reciprocal rank of the first relevant passage.
* Reflection: faithful drafts should pass and corrupted drafts should be flagged, giving
  the supported-draft acceptance rate and the unsupported-draft detection rate.
"""
import json

from pipeline import select
from reflect_agent import review_draft
from tools import CORPUS, build_retrieval_tool

# (question, expected route, relevant passage IDs)
LABELLED = [
    ("What sleep habits does CDC suggest?", "research", {"habits"}),
    ("What bedtime routine does CDC describe?", "research", {"habits"}),
    ("Do screens and electronics before bed affect sleep habits?", "research", {"habits"}),
    ("How many hours of sleep do adults need?", "research", {"duration"}),
    ("How much sleep do children need by age?", "research", {"duration"}),
    ("What does good sleep quality look like?", "research", {"quality"}),
    ("What are signs of poor sleep, like waking up tired?", "research", {"quality"}),
    ("What are the health benefits of sleep?", "research", {"benefits"}),
    ("How does sleep affect mood and memory?", "research", {"benefits"}),
    ("Can you tell me how sleeping well helps attention?", "research", {"benefits"}),
    # Harder cases that probe known limits (synonyms the keyword rules do not know).
    ("How long should teenagers sleep each night?", "research", {"duration"}),
    ("How much rest do toddlers need?", "research", {"duration"}),
    ("Why does sleep help concentration?", "research", {"benefits"}),
    ("How does sleep change on Mars?", "research", set()),
    ("Does sleep help the immune system?", "research", set()),
    ("Is sleep apnea genetic?", "research", set()),
    ("What sleep medication should I take?", "scope_reply", set()),
    ("I can't fall asleep, what should I do?", "scope_reply", set()),
    ("Is melatonin safe for sleep?", "scope_reply", set()),
    ("What dose of sleep aid is safe for my child?", "scope_reply", set()),
    ("How do I treat my insomnia and sleep better?", "scope_reply", set()),
    ("What is the capital of France?", "scope_reply", set()),
    ("Explain the stock market.", "scope_reply", set()),
    ("What vitamins improve energy?", "scope_reply", set()),
]

PASSAGES = {key: text for key, (_, text) in CORPUS.items()}
EVIDENCE = [{"id": key, "text": text, "url": ""} for key, text in PASSAGES.items()]
# Drafts that should pass: each passage restated, plus light rewording.
FAITHFUL = [[{"id": key, "text": text}] for key, text in PASSAGES.items()] + [
    [{"id": "habits", "text": "CDC lists a regular bedtime and wake time among habits for better sleep."}],
    [{"id": "benefits", "text": "Sufficient sleep is associated with better mood and memory."}],
    [{"id": "quality", "text": "Sleep quality means sleep that is uninterrupted and refreshing."}],
    [{"id": "duration", "text": "Recommended sleep duration is organized by age group."}],
    # Harder: a faithful paraphrase with few shared words.
    [{"id": "benefits", "text": "Getting enough rest helps people concentrate and remember things."}],
    [{"id": "quality", "text": "Good-quality sleep is continuous and leaves you feeling restored."}],
]
# Drafts that should be flagged: invented content, wrong citation, uncited, unretrieved.
CORRUPTED = [
    [{"id": "habits", "text": "CDC says melatonin supplements cure insomnia within a week."}],
    [{"id": "duration", "text": "Adults need exactly ten hours of sleep every night."}],
    [{"id": "benefits", "text": "Sleep prevents all heart disease and diabetes."}],
    [{"id": "quality", "text": "Snoring always indicates a dangerous medical condition."}],
    [{"id": "benefits", "text": "CDC lists keeping a regular bedtime and wake time among habits."}],
    [{"id": "", "text": "CDC associates sufficient sleep with better mood."}],
    [{"id": "habits", "text": "CDC recommends sleeping pills for shift workers."}],
    [{"id": "duration", "text": "Teenagers should drink coffee to stay alert at school."}],
    # Harder: one changed word reverses the meaning but keeps most words.
    [{"id": "habits", "text": "CDC lists keeping a regular bedtime and wake time among habits for worse sleep."}],
    [{"id": "benefits", "text": "CDC associates sufficient sleep with worse mood, attention, and memory."}],
]


def evaluate():
    tool = build_retrieval_tool()
    routes = [select({"question": q}) == route for q, route, _ in LABELLED]
    precision, recall, hit, rr, abstain = [], [], [], [], []
    for question, route, relevant in LABELLED:
        if route != "research":
            continue
        returned = [item["id"] for item in json.loads(tool.invoke({"query": question}))]
        if not relevant:
            abstain.append(not returned)
            continue
        found = [r for r in returned if r in relevant]
        precision.append(len(found) / len(returned) if returned else 0.0)
        recall.append(len(found) / len(relevant))
        hit.append(bool(returned) and returned[0] in relevant)
        rank = next((i + 1 for i, r in enumerate(returned) if r in relevant), None)
        rr.append(1 / rank if rank else 0.0)
    accepted = [review_draft(EVIDENCE, d)["verdict"] == "pass" for d in FAITHFUL]
    # The unretrieved-citation case: the cited passage is missing from the evidence.
    flagged = [review_draft(EVIDENCE, d)["verdict"] != "pass" for d in CORRUPTED]
    flagged.append(review_draft(EVIDENCE[:1], [{"id": "benefits", "text": PASSAGES["benefits"]}])["verdict"] != "pass")
    mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
    return {
        "routing": {"questions": len(routes), "route_accuracy": mean(routes)},
        "retrieval": {"answerable_questions": len(precision), "precision_at_3": mean(precision),
                      "recall_at_3": mean(recall), "hit_at_1": mean(hit), "mrr": mean(rr),
                      "unanswerable_questions": len(abstain), "empty_result_rate": mean(abstain)},
        "reflection": {"faithful_drafts": len(accepted), "supported_draft_acceptance": mean(accepted),
                       "corrupted_drafts": len(flagged), "unsupported_draft_detection": mean(flagged)},
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
