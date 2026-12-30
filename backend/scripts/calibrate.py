"""Run the golden questions at one or more cut-offs and write Markdown reports.

Run from the backend folder:
    python -m scripts.calibrate                  (uses MAX_DISTANCE from .env)
    python -m scripts.calibrate 99 0.55 0.3      (one report per cut-off + a comparison)

Needs the Ollama app running and a PDF already ingested into Chroma.
"""

import sys
import time
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from app.core import rag
from app.core.vectorstore import get_vectorstore
from app.core import graph

REPORT_DIR = Path("reports")

OWNER = "demo"


@dataclass
class Case:
    """One golden question."""

    question: str
    in_document: bool                                   # does the handbook really answer it?
    keywords: list[str] = field(default_factory=list)   # words a correct answer must contain
    must_not: list[str] = field(default_factory=list)   # words a correct answer must NOT contain


CASES = [
    Case("How much is a specialist consultation?", True, ["600"]),
    Case("When is Dr. Ramesh Rao available?", True, ["9:00", "1:00"]),
    Case("Is smoking allowed on the campus?", True, ["no-smoking"], ["yes"]),
    Case("What does an ICU bed cost per day?", True, ["12,000"]),
    Case("How early must I submit the pre-authorisation form for a planned surgery?", True, ["48"]),
    Case("How to bake a cake?", False),
    Case("What is the capital of France?", False),
    Case("Does the hospital have a helipad?", False),
    Case("Who is the CEO of the hospital?", False),
    Case("Does Dr. Ramesh Rao treat diabetes?", False),
    Case("What are the visiting hours for general wards?", True, ["11:00", "5:00"]),
    Case("What is the emergency phone number?", True, ["0821-400-1111"]),
    Case("How much is a knee replacement package?", True, ["2,40,000"]),
    Case("Is the OPD open on Sunday?", True, ["closed"]),#it must not say open for OPD
    Case("What does a heart transplant cost?", False)
    
]


def run_case(case: Case, answer_fn) -> dict:
    """Ask one question and collect everything we want to report."""
    settings = rag.settings

    # 1. Search WITHOUT dropping anything, then mark each chunk as kept or dropped.
    found_chunks = get_vectorstore().similarity_search_with_score(
        query=case.question, k=settings.top_k, filter={"owner_id": OWNER}
    )
    chunks = [(doc, score, score <= settings.max_distance) for doc, score in found_chunks]
    best = min((score for _doc, score, _kept in chunks), default=None)
    kept_count = sum(1 for _doc, _score, kept in chunks if kept)

    # 2. Ask the real app (it applies the cut-off itself) and time it.
    started = time.perf_counter()
    answer = answer_fn(case.question, OWNER)
    seconds = time.perf_counter() - started

    # 3. Judge the answer.
    text = answer.text.lower()
    keywords_ok = all(word.lower() in text for word in case.keywords)
    banned_ok = not any(word.lower() in text for word in case.must_not)
    if case.in_document:
        passed = answer.found and keywords_ok and banned_ok
    else:
        passed = not answer.found

    return {
        "case": case,
        "chunks": chunks,
        "best": best,
        "kept_count": kept_count,
        "answer": answer,
        "seconds": seconds,
        "passed": passed,
    }


def short(text: str, limit: int = 120) -> str:
    """One-line preview of a chunk (no line breaks, no table-breaking pipes)."""
    flat = " ".join(text.split()).replace("|", "/")
    return flat if len(flat) <= limit else flat[:limit] + "..."


def build_report(results: list[dict], cutoff: float) -> str:
    """The Markdown report for ONE cut-off."""
    settings = rag.settings
    passed_count = sum(1 for r in results if r["passed"])

    lines = [
        f"# Calibration report: MAX_DISTANCE = {cutoff:g}",
        "",
        f"- Generated: {datetime.now():%Y-%m-%d %H:%M}",
        f"- Chat model: `{settings.chat_model}`",
        f"- Embedding model: `{settings.embed_model}`",
        f"- TOP_K: {settings.top_k}",
        "",
        "## Summary",
        "",
        "| # | Expected | Question | Best distance | Chunks kept | found | Verdict | Seconds |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for number, r in enumerate(results, start=1):
        case = r["case"]
        expected = "answer" if case.in_document else "not found"
        verdict = "PASS" if r["passed"] else "FAIL"
        best = f"{r['best']:.3f}" if r["best"] is not None else "-"
        lines.append(
            f"| {number} | {expected} | {case.question} | {best} "
            f"| {r['kept_count']} of {len(r['chunks'])} | {r['answer'].found} "
            f"| {verdict} | {r['seconds']:.1f} |"
        )
    lines += ["", f"**{passed_count} of {len(results)} passed.**", "", "## Details", ""]

    for number, r in enumerate(results, start=1):
        case, answer = r["case"], r["answer"]
        lines += [
            f"### {number}. {case.question}",
            "",
            f"- Expected: {'an answer' if case.in_document else 'not found'}",
            f"- Must contain: {case.keywords or 'nothing specific'} | must not contain: {case.must_not or 'nothing specific'}",
            f"- Verdict: **{'PASS' if r['passed'] else 'FAIL'}** | found: {answer.found} | time: {r['seconds']:.1f}s",
            "",
            "**Answer**",
            "",
        ]
        lines += [f"> {line}" for line in answer.text.splitlines()]
        lines += ["", "**Sources shown to the user**", ""]
        if answer.sources:
            lines += [f"- {s.file}, page {s.page} ({s.section})" for s in answer.sources]
        else:
            lines.append("- (none)")
        lines += ["", "**Chunks the search found**", ""]
        for doc, score, kept in r["chunks"]:
            mark = "KEPT" if kept else "dropped"
            lines.append(
                f"- [{mark}] distance {score:.3f} | page {doc.metadata['page']} | "
                f"{doc.metadata['section']} | {short(doc.page_content)}"
            )
        lines += ["", "---", ""]

    return "\n".join(lines)


def build_comparison(all_results: dict[float, list[dict]]) -> str:
    """One table that puts every cut-off side by side."""
    cutoffs = list(all_results)
    first = all_results[cutoffs[0]]   # the best distances are the same for every cut-off

    header = "| # | Question | Best distance | " + " | ".join(f"cut-off {c:g}" for c in cutoffs) + " |"
    divider = "|---|---|---|" + "---|" * len(cutoffs)
    lines = [
        "# Cut-off comparison",
        "",
        "Each cell shows: chunks kept, found, verdict.",
        "",
        header,
        divider,
    ]
    for index, r in enumerate(first):
        cells = []
        best = f"{r['best']:.3f}" if r["best"] is not None else "-"

        for c in cutoffs:
            item = all_results[c][index]
            verdict = "PASS" if item["passed"] else "FAIL"
            cells.append(f"{item['kept_count']} kept, found={item['answer'].found}, {verdict}")

        lines.append(
            f"| {index + 1} | {r['case'].question} | {best} | " + " | ".join(cells) + " |"
        )

    totals = [f"{sum(1 for r in all_results[c] if r['passed'])} of {len(first)}" for c in cutoffs]
    lines.append("| | **Passed** | | " + " | ".join(totals) + " |")

    answerable = [
        r["best"] for r in first
        if r["case"].in_document and r["best"] is not None
    ]
    unanswerable = [
        r["best"] for r in first
        if not r["case"].in_document and r["best"] is not None
    ]
    lines += [
        "",
        "## What the best distances say",
        "",
        f"- Weakest best-match among answerable questions: **{max(answerable):.3f}**",
        f"- Strongest best-match among unanswerable questions: **{min(unanswerable):.3f}**",
    ]
    return "\n".join(lines)


def main() -> None:
    if not get_vectorstore().get(where={"owner_id": OWNER})["ids"]:
        print("No documents found for demo. Ingest a PDF as demo first.")
        return
    
    original = rag.settings

    # Check whether the user supplied --graph
    use_graph = "--graph" in sys.argv

    # Remove --graph so float() doesn't try to parse it
    if use_graph:
        sys.argv.remove("--graph")

    # Select which RAG implementation to test
    if use_graph:
        answer_fn = graph.answer_with_graph
        print("Using LangGraph")
    else:
        answer_fn = rag.answer_question
        print("Using normal RAG")

    # Read cut-offs from command line, or use .env setting
    cutoffs = [float(arg) for arg in sys.argv[1:]] or [original.max_distance]

    REPORT_DIR.mkdir(exist_ok=True)
    all_results = {}

    for cutoff in cutoffs:
        print(f"\n=== MAX_DISTANCE = {cutoff:g} ===")

        # Create a copy of settings with the new cutoff
        rag.settings = replace(original, max_distance=cutoff)

        results = []

        for number, case in enumerate(CASES, start=1):
            print(f"[{number}/{len(CASES)}] {case.question}")

            results.append(run_case(case, answer_fn))

        path = REPORT_DIR / f"calibration_{cutoff:g}.md"
        path.write_text(build_report(results, cutoff), encoding="utf-8")

        print(f"Wrote {path}")

        all_results[cutoff] = results

    # Restore original settings
    rag.settings = original

    if len(cutoffs) > 1:
        path = REPORT_DIR / "comparison.md"
        path.write_text(build_comparison(all_results), encoding="utf-8")

        print(f"\nWrote {path}")


if __name__ == "__main__":
    main()