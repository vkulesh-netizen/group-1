"""Render the layered architecture and UML component diagrams with explicit positions.

Run:  python diagrams/layered.py   ->  rendered/architecture.png, rendered/components.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path(__file__).with_name("rendered")
FONT = 9.5


def canvas(w, h, title):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    ax.text(w / 2, h - 0.25, title, ha="center", va="center", fontsize=12.5, weight="bold")
    return fig, ax


def band(ax, x, y, w, h, label, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12", fc=fc, ec=ec, lw=1.2))
    ax.text(x + 0.12, y + h - 0.17, label, fontsize=9, color=ec, weight="bold", va="center")


def box(ax, cx, cy, w, h, text, fc="white", ls="-", shape="round", icon=False, bold_first=True):
    if shape == "cyl":
        ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc=fc, ec="#444", lw=1))
        for yy in (cy + h / 2, cy - h / 2):
            ax.add_patch(matplotlib.patches.Ellipse((cx, yy), w, 0.16, fc=fc, ec="#444", lw=1))
    elif shape == "note":
        ax.add_patch(Rectangle((cx - w / 2, cy - h / 2), w, h, fc=fc, ec="#444", lw=1, ls=ls))
    else:
        ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.08",
                                    fc=fc, ec="#444", lw=1, ls=ls))
    if icon:  # UML component icon (top-right)
        ix, iy = cx + w / 2 - 0.3, cy + h / 2 - 0.25
        ax.add_patch(Rectangle((ix, iy - 0.05), 0.18, 0.2, fc="white", ec="#444", lw=0.8))
        for dy in (0.0, 0.08):
            ax.add_patch(Rectangle((ix - 0.05, iy - 0.02 + dy), 0.09, 0.045, fc="white", ec="#444", lw=0.8))
    lines = text.split("\n")
    n = len(lines)
    for i, line in enumerate(lines):
        yy = cy + (n - 1) * 0.11 - i * 0.22
        ax.text(cx, yy, line, ha="center", va="center", fontsize=FONT if i == 0 else FONT - 1,
                weight="bold" if (i == 0 and bold_first) else "normal")
    return (cx, cy, w, h)


def edge_point(b, toward):
    cx, cy, w, h = b
    tx, ty = toward
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = (w / 2) / abs(dx) if dx else float("inf")
    sy = (h / 2) / abs(dy) if dy else float("inf")
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s


def arrow(ax, a, b, label="", ls="-", color="#333", rad=0.0, lx=0.0, ly=0.0, style="-|>", lw=1.1, fs=8.3):
    p1 = edge_point(a, (b[0], b[1])); p2 = edge_point(b, (a[0], a[1]))
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=11, color=color, lw=lw, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=2, shrinkB=2))
    if label:
        mx, my = (p1[0] + p2[0]) / 2 + lx, (p1[1] + p2[1]) / 2 + ly
        ax.text(mx, my, label, fontsize=fs, color=color, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


def poly(ax, pts, label="", ls="-", color="#333", lpos=None, style="-|>", fs=8.3):
    """Orthogonal polyline with an arrowhead on the last segment."""
    xs, ys = zip(*pts)
    ax.plot(xs[:-1], ys[:-1], ls=ls, color=color, lw=1.1)
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle=style, mutation_scale=11, color=color,
                                 lw=1.1, ls=ls, shrinkA=0, shrinkB=1))
    if label:
        x, y = lpos
        ax.text(x, y, label, fontsize=fs, color=color, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.9))


def architecture():
    W, H = 11.9, 8.6
    fig, ax = canvas(W, H, "Sleep Health Research: overall architecture (two-level hierarchy, four layers)")
    band(ax, 0.2, 6.85, 11.0, 1.15, "PRESENTATION", "#EEF3FB", "#4A6A9E")
    band(ax, 0.2, 4.95, 11.0, 1.75, "ORCHESTRATION · LEVEL 1 PLANNER (LangGraph, pipeline.py)", "#EAF6EE", "#3E7A54")
    band(ax, 0.2, 2.95, 11.0, 1.85, "AGENT LAYER · LEVEL 2 WORKERS", "#FBF0E8", "#A0602E")
    band(ax, 0.2, 0.2, 11.0, 2.6, "TOOL & DATA LAYER", "#F2F2F2", "#666666")

    analyst = box(ax, 1.3, 7.35, 1.7, 0.6, "Research Analyst", fc="#FFF4D6")
    ui = box(ax, 5.6, 7.35, 3.6, 0.75, "Streamlit UI · app.py\nPII check · verdict · sources · limits\nreview trace · optional rating")
    coord = box(ax, 2.2, 5.7, 3.0, 0.75, "Coordinator\ncoordinate(): scope rule\n→ typed plan (workers list)")
    deleg = box(ax, 5.6, 5.7, 3.0, 0.75, "Delegator\ndelegate(): Send() in parallel\nroute_after_review()")
    outn = box(ax, 9.3, 5.7, 2.6, 0.75, "Output nodes\npublish · report_limits\nscope_reply · record()")
    research = box(ax, 2.0, 3.75, 3.1, 0.95, "Research Worker\nresearch_agent.py · LangChain agent\nGroq openai/gpt-oss-20b, T = 0\nwrites 1–3 cited sentences")
    reflect = box(ax, 5.6, 3.75, 3.0, 0.95, "Reflective Worker\nreflect_agent.py · no LLM\ncitation + ≥ 60% support\nper claim; gap → instruction")
    coverage = box(ax, 9.3, 3.75, 2.6, 0.95, "Coverage Worker\npipeline.coverage()\ncatalog topic hints\nno LLM")
    rag = box(ax, 1.7, 2.05, 2.6, 0.6, "retrieve_sleep_evidence\nLangChain tool · tools.py")
    groq = box(ax, 4.5, 2.05, 1.9, 0.6, "Groq API\nexternal LLM", ls="--")
    catalog = box(ax, 7.0, 2.05, 2.0, 0.6, "catalog_topics()\nCDC catalog tags")
    logger = box(ax, 9.7, 2.05, 2.3, 0.6, "feedback_log.py\nrun log · rating sidecar")
    chroma = box(ax, 1.7, 0.85, 2.6, 0.55, "ChromaDB cdc_sleep_v1\n4 curated CDC passages", fc="#EEF3FB", shape="cyl")
    cdc = box(ax, 4.5, 0.85, 1.9, 0.55, "CDC “About Sleep”\nsource (curated)", shape="note")
    offline = box(ax, 7.0, 0.85, 2.2, 0.55, "offline_reflection.py\nLoop 2 · run by team")
    logs = box(ax, 9.7, 0.85, 2.3, 0.55, "logs/run-*.json\n*.rating.json", fc="#EEF3FB", shape="cyl")

    arrow(ax, analyst, ui, "question\nrating", ly=0.0, fs=7.8)
    arrow(ax, ui, coord, "invoke({question})", lx=0.75, ly=0.1)
    arrow(ax, coord, deleg)
    arrow(ax, deleg, outn, "next")
    poly(ax, [(9.3, 6.075), (9.3, 7.35), (7.4, 7.35)], "final state", lpos=(9.3, 6.6))
    arrow(ax, deleg, research, "Send(initial_research)", lx=0.55, ly=-0.12)
    arrow(ax, deleg, coverage, "Send(coverage)", lx=0.1, ly=0.12)
    arrow(ax, research, reflect, "join", lw=1.8)
    arrow(ax, coverage, reflect, "join", lw=1.8)
    poly(ax, [(6.2, 4.225), (6.2, 5.325)], "review", color="#B03A2E", lpos=(6.55, 4.6))
    poly(ax, [(4.8, 5.325), (4.8, 4.9), (2.6, 4.9), (2.6, 4.225)], "Loop 1: revise once\nwith instructions",
         color="#B03A2E", ls="--", lpos=(1.6, 5.08))
    arrow(ax, research, rag, "tool call", lx=0.4, ly=-0.25)
    arrow(ax, research, groq, "chat + tools", ls="--", lx=0.35, ly=-0.25)
    arrow(ax, rag, chroma, "top 3", lx=0.3)
    arrow(ax, cdc, chroma, "curated", ls=":")
    arrow(ax, coverage, catalog, "tags", lx=0.25, ly=-0.25)
    poly(ax, [(10.6, 5.7), (11.45, 5.7), (11.45, 2.05), (10.85, 2.05)], "record()", lpos=(11.45, 4.6))
    poly(ax, [(7.4, 7.55), (11.6, 7.55), (11.6, 2.2), (10.85, 2.2)], "save rating", ls="--", lpos=(11.6, 6.9))
    arrow(ax, logger, logs, "writes", lx=0.35)
    arrow(ax, offline, logs, "reads")
    fig.savefig(OUT / "architecture.png", dpi=170, bbox_inches="tight")


def components():
    W, H = 11.9, 7.7
    fig, ax = canvas(W, H, "UML component diagram")
    ax.text(W / 2, H - 0.52, "○ = provided interface · dashed «use» arrows name the required interface",
            ha="center", fontsize=9, style="italic")
    band(ax, 0.2, 6.15, 11.0, 0.95, "Presentation · external", "#EEF3FB", "#4A6A9E")
    band(ax, 0.2, 4.6, 11.0, 1.4, "Orchestration (Level 1)", "#EAF6EE", "#3E7A54")
    band(ax, 0.2, 2.95, 11.0, 1.5, "Agent layer (Level 2)", "#FBF0E8", "#A0602E")
    band(ax, 0.2, 0.2, 11.0, 2.6, "Tool & data layer", "#F2F2F2", "#666666")
    c = dict(fc="#FDFDF3", icon=True)
    groq = box(ax, 1.5, 6.55, 1.9, 0.6, "Groq LLM API\n«external» ○ IChat", ls="--")
    app = box(ax, 5.2, 6.55, 3.0, 0.6, "Streamlit UI\n«component» app.py", **c)
    pipe = box(ax, 4.4, 5.25, 3.8, 0.75, "Coordinator / Delegator\n«component» pipeline.py (LangGraph)\n○ IWorkflow: invoke({question})", **c)
    state = box(ax, 8.9, 5.25, 2.6, 0.6, "ResearchState\n«data» shared_state.py", shape="note")
    res = box(ax, 2.05, 3.6, 3.2, 0.8, "Research Worker\n«component» research_agent.py\n○ IResearch: run_research_agent()", **c)
    cov = box(ax, 5.35, 3.6, 2.8, 0.8, "Coverage Worker\n«component» pipeline.coverage()\n○ ICoverage: coverage_topics", **c)
    ref = box(ax, 8.85, 3.6, 3.2, 0.8, "Reflective Worker\n«component» reflect_agent.py\n○ IReflection: review_draft()", **c)
    tools = box(ax, 2.6, 2.0, 4.1, 0.85, "Evidence tools\n«component» tools.py\n○ IRetrieval: retrieve_sleep_evidence(query)\n○ ICatalog: catalog_topics(question)", **c)
    logger = box(ax, 8.0, 2.0, 3.8, 0.85, "Feedback log\n«component» feedback_log.py\n○ IFeedbackLog: write_log(),\nsave_analyst_rating()", **c)
    chroma = box(ax, 2.6, 0.75, 3.2, 0.55, "ChromaDB cdc_sleep_v1\n«datastore» ○ IVectorSearch", fc="#EEF3FB", shape="cyl")
    logs = box(ax, 6.5, 0.75, 2.2, 0.55, "JSON logs\n«datastore» logs/", fc="#EEF3FB", shape="cyl")
    off = box(ax, 9.6, 0.75, 2.9, 0.55, "Offline review\n«component» offline_reflection.py", **c)
    u = dict(ls="--", style="->")
    arrow(ax, app, pipe, "«use» IWorkflow", lx=0.35, **u)
    arrow(ax, pipe, state, "reads / writes", style="->")
    arrow(ax, pipe, res, "«use» IResearch", lx=-0.5, **u)
    arrow(ax, pipe, cov, "«use» ICoverage", lx=0.55, **u)
    arrow(ax, pipe, ref, "«use» IReflection", lx=0.6, ly=0.05, **u)
    arrow(ax, res, groq, "«use» IChat", lx=-0.45, **u)
    arrow(ax, res, tools, "«use» IRetrieval", lx=-0.55, ly=0.15, **u)
    arrow(ax, cov, tools, "«use» ICatalog", lx=0.45, ly=0.15, **u)
    arrow(ax, tools, chroma, "«use» IVectorSearch", lx=0.6, **u)
    poly(ax, [(6.0, 4.875), (6.0, 4.5), (7.0, 4.5), (7.0, 2.425)], "«use» IFeedbackLog\n(record)", ls="--",
         style="->", lpos=(7.0, 3.0))
    poly(ax, [(6.7, 6.55), (11.6, 6.55), (11.6, 2.0), (9.9, 2.0)], "«use» IFeedbackLog (rating)", ls="--",
         style="->", lpos=(11.6, 4.6))
    arrow(ax, logger, logs, "writes", style="->", lx=-0.3)
    arrow(ax, off, logs, "reads", style="->")
    fig.savefig(OUT / "components.png", dpi=170, bbox_inches="tight")


if __name__ == "__main__":
    architecture()
    components()
    print("ok")
