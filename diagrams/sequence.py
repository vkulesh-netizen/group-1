"""Render the UML sequence diagram (diagrams/rendered/sequence.png) with matplotlib.

Run:  python diagrams/sequence.py
The same interaction is kept as PlantUML source in diagrams/interaction.puml.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

P = ["Research\nAnalyst", "Streamlit\napp.py", "Coordinator /\nDelegator", "Research\nWorker (LLM)",
     "RAG tool", "ChromaDB", "Coverage\nWorker", "Reflective\nWorker", "Feedback log\n(JSON)"]
X = {name: 1.2 + i * 1.55 for i, name in enumerate(P)}
k = {n.split("\n")[0].split(" ")[0]: n for n in P}  # short keys
A, S, C, R, T, D, V, Q, L = (X[n] for n in P)

msgs = []  # (y, x1, x2, label, kind) kind: call | ret | self
frames = []  # (y_top, y_bot, x1, x2, op, guard, [ (y, guard) separators ])
y = 0
def m(x1, x2, label, kind="call"):
    global y
    y += 0.52
    msgs.append((y, x1, x2, label, kind))
    if kind == "self":
        y += 0.18


def frame_top():
    """Open a combined fragment: reserve room for its header before the next message."""
    global y
    top = y + 0.25
    y += 0.3
    return top

m(A, S, "question")
m(S, S, "PII check", "self")
m(S, C, "invoke({question})")
m(C, C, "coordinate(): scope rule", "self")
alt_top = frame_top()
y += 0.3
par_top = frame_top()
m(C, R, "Send(initial_research)")
m(R, T, "retrieve_sleep_evidence(query)")
m(T, D, "query(binary vector, top 3)")
m(D, T, "passages + distances", "ret")
m(T, R, "JSON evidence + citation IDs", "ret")
m(R, R, "draft 1–3 cited sentences (Groq)", "self")
m(R, C, "evidence, draft, messages", "ret")
par_sep = y + 0.25
y += 0.45
m(C, V, "Send(coverage)")
m(V, C, "coverage_topics (hints)", "ret")
par_bot = y + 0.25
y += 0.15
m(C, Q, "reflect(evidence, draft)   [join]")
m(Q, C, "review: verdict, claims, gaps + instructions", "ret")
m(C, C, "route_after_review()", "self")
opt_top = frame_top()
m(C, R, "revise: feedback = instructions (once)")
m(R, T, "retrieve_sleep_evidence(new query)")
m(T, R, "evidence", "ret")
m(R, C, "revised draft (evidence merged)", "ret")
m(C, Q, "reflect(revised draft)")
m(Q, C, "final review", "ret")
opt_bot = y + 0.25
y += 0.15
m(C, C, "publish | report_limits", "self")
alt_sep = y + 0.25
y += 0.4
m(C, C, "scope_reply (outside scope)", "self")
alt_bot = y + 0.25
y += 0.15
m(C, L, "record(): write run-*.json")
m(C, S, "final state", "ret")
m(S, A, "verdict, answer, sources, limits, trace", "ret")
rate_top = frame_top()
m(A, S, "helpful / needs improvement")
m(S, L, "save_analyst_rating()")
rate_bot = y + 0.25
H = y + 0.6

fig, ax = plt.subplots(figsize=(12.5, H * 0.5 + 1.1))
ax.set_xlim(0.2, X[P[-1]] + 1.0); ax.set_ylim(H + 0.2, -1.1); ax.axis("off")
for name in P:
    x = X[name]
    ax.add_patch(FancyBboxPatch((x - 0.62, -1.0), 1.24, 0.72, boxstyle="round,pad=0.02",
                                fc="#E8EEF8" if name not in (P[0],) else "#FFF4D6", ec="#555"))
    ax.text(x, -0.64, name, ha="center", va="center", fontsize=9.5)
    ax.plot([x, x], [-0.28, H], ls=(0, (4, 3)), color="#999", lw=0.8)

def frame(top, bot, x1, x2, op, guard, seps=()):
    ax.add_patch(Rectangle((x1, top), x2 - x1, bot - top, fill=False, ec="#333", lw=1.0))
    ax.add_patch(Rectangle((x1, top), 0.45, 0.26, fc="#EEE", ec="#333", lw=1.0))
    ax.text(x1 + 0.22, top + 0.13, op, ha="center", va="center", fontsize=8.5, weight="bold")
    ax.text(x1 + 0.52, top + 0.13, guard, va="center", fontsize=8.5, style="italic")
    for yy, g in seps:
        ax.plot([x1, x2], [yy, yy], ls="--", color="#333", lw=0.8)
        ax.text(x1 + 0.08, yy + 0.14, g, va="center", fontsize=8.5, style="italic")

frame(alt_top, alt_bot, C - 1.0, Q + 0.9, "alt", "[in-scope sleep question]", [(alt_sep, "[else: outside scope]")])
frame(par_top, par_bot, C - 0.8, Q + 0.75, "par", "[draft]", [(par_sep, "[inspect catalog]")])
frame(opt_top, opt_bot, C - 0.8, Q + 0.75, "opt", "[verdict ≠ pass and revision_count < 1]")
frame(rate_top, rate_bot, A - 0.7, L + 0.75, "opt", "[analyst rates the answer]")

for yy, x1, x2, label, kind in msgs:
    if kind == "self":
        ax.annotate("", xy=(x1 + 0.02, yy + 0.16), xytext=(x1 + 0.02, yy - 0.04),
                    arrowprops=dict(arrowstyle="-|>", color="#222", lw=0.9,
                                    connectionstyle="bar,fraction=-0.9", shrinkA=0, shrinkB=0))
        ax.text(x1 + 0.38, yy + 0.03, label, fontsize=9, va="center")
        continue
    ret = kind == "ret"
    ax.annotate("", xy=(x2, yy), xytext=(x1, yy),
                arrowprops=dict(arrowstyle="->" if ret else "-|>", color="#222", lw=0.9,
                                ls="--" if ret else "-", shrinkA=0, shrinkB=0))
    ax.text((x1 + x2) / 2, yy - 0.08, label, ha="center", va="bottom", fontsize=9)

ax.set_title("UML sequence diagram: Sleep Health Research (reflection, adaptation and logging)", fontsize=12, pad=8)
out = Path(__file__).with_name("rendered") / "sequence.png"
fig.savefig(out, dpi=170, bbox_inches="tight"); print(out)
