"""Run the golden questions and write a Markdown report.

Run from the backend folder:   python -m scripts.calibrate
Needs the Ollama app running and a PDF already ingested into Chroma.
"""

import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.config import settings
from app.rag import answer_question
from app.vectorstore import get_vectorstore

REPORT_PATH = Path("reports/calibration.md")


@dataclass
class Case:
    """One golden question."""

    question: str
    in_document: bool        # True if the handbook really answers it
    keywords: list[str]      # words a correct answer should contain ([] = check by eye)


CASES = [
    # --- questions the handbook DOES answer ---
    Case("How much is a specialist consultation?", True, ["600"]),
    Case("When is Dr. Ramesh Rao available?", True, ["9:00", "1:00"]),
    Case("Is smoking allowed on the campus?", True, ["not allowed"]),
    Case("What does an ICU bed cost per day?", True, ["12,000"]),
    Case("How early must I submit the pre-authorisation form for a planned surgery?", True, ["48"]),
    # --- questions the handbook does NOT answer ---
    Case("How to bake a cake?", False, []),
    Case("What is the capital of France?", False, []),
    Case("Does the hospital have a helipad?", False, []),
    Case("Who is the CEO of the hospital?", False, []),
    Case("Does Dr. Ramesh Rao treat diabetes?", False, []),
]


def raw_hits(question: str):
    """Search WITHOUT the MAX_DISTANCE filter, so we always see the real distances."""
    store = get_vectorstore()
    return store.similarity_search_with_score(query=question, k=settings.top_k)


def run_case(case: Case) -> dict:
    """Ask one question and collect everything we want to report."""
    hits = raw_hits(case.question)
    best = min((score for _doc, score in hits), default=None)

    started = time.perf_counter()
    answer = answer_question(case.question)
    seconds = time.perf_counter() - started

    keywords_ok = all(word.lower() in answer.text.lower() for word in case.keywords)
    if case.in_document:
        passed = answer.found and keywords_ok
    else:
        passed = not answer.found

    return {
        "case": case,
        "hits": hits,
        "best": best,
        "answer": answer,
        "seconds": seconds,
        "passed": passed,
    }


def short(text: str, limit: int = 120) -> str:
    """One-line preview of a chunk (no line breaks, no table-breaking pipes)."""
    flat = " ".join(text.split()).replace("|", "/")
    return flat if len(flat) <= limit else flat[:limit] + "..."


def cutoff_advice(results: list[dict]) -> list[str]:
    """Compare the two groups of best-distances and suggest a MAX_DISTANCE."""
    in_scores = [r["best"] for r in results if r["case"].in_document and r["best"] is not None]
    out_scores = [r["best"] for r in results if not r["case"].in_document and r["best"] is not None]
    worst_in = max(in_scores)    # the weakest match among questions we CAN answer
    best_out = min(out_scores)   # the strongest match among questions we CANNOT answer

    lines = [
        f"- Largest best-distance among answerable questions: **{worst_in:.3f}**",
        f"- Smallest best-distance among unanswerable questions: **{best_out:.3f}**",
    ]
    if worst_in < best_out:
        middle = round((worst_in + best_out) / 2, 3)
        lines.append(f"- There is a gap. A cut-off in the middle would be `MAX_DISTANCE={middle}`.")
    else:
        lines.append(
            "- **The two groups overlap**, so no single cut-off separates them. "
            "A distance filter alone is not enough (see the detail blocks)."
        )
    return lines


def build_report(results: list[dict]) -> str:
    lines = ["# Calibration report", ""]
    lines += [
        f"- Generated: {datetime.now():%Y-%m-%d %H:%M}",
        f"- Chat model: `{settings.chat_model}`",
        f"- Embedding model: `{settings.embed_model}`",
        f"- TOP_K: {settings.top_k}, MAX_DISTANCE: {settings.max_distance}",
        "",
        "## Summary",
        "",
        "| # | Expected | Question | Best distance | found | Verdict | Seconds |",
        "|---|---|---|---|---|---|---|",
    ]
    for number, r in enumerate(results, start=1):
        case = r["case"]
        expected = "answer" if case.in_document else "not found"
        verdict = "PASS" if r["passed"] else "FAIL"
        best = f"{r['best']:.3f}" if r["best"] is not None else "-"
        lines.append(
            f"| {number} | {expected} | {case.question} | {best} "
            f"| {r['answer'].found} | {verdict} | {r['seconds']:.1f} |"
        )

    passed = sum(1 for r in results if r["passed"])
    lines += ["", f"**{passed} of {len(results)} passed.**", "", "## Cut-off analysis", ""]
    lines += cutoff_advice(results)
    lines += ["", "## Details", ""]

    for number, r in enumerate(results, start=1):
        case, answer = r["case"], r["answer"]
        lines += [
            f"### {number}. {case.question}",
            "",
            f"- Expected: {'an answer' if case.in_document else 'not found'}",
            f"- Keywords wanted: {case.keywords or 'none (check by eye)'}",
            f"- Verdict: **{'PASS' if r['passed'] else 'FAIL'}** | found: {answer.found} "
            f"| time: {r['seconds']:.1f}s",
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
        for doc, score in r["hits"]:
            lines.append(
                f"- distance {score:.3f} | page {doc.metadata['page']} | "
                f"{doc.metadata['section']} | {short(doc.page_content)}"
            )
        lines += ["", "---", ""]

    return "\n".join(lines)


def main() -> None:
    results = []
    for number, case in enumerate(CASES, start=1):
        print(f"[{number}/{len(CASES)}] {case.question}")
        results.append(run_case(case))

    REPORT_PATH.parent.mkdir(exist_ok=True)
    REPORT_PATH.write_text(build_report(results), encoding="utf-8")
    print(f"\nReport written to {REPORT_PATH}")


if __name__ == "__main__":
    main()