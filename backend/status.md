# Status (updated 22 Dec 2026)

**Right now:** Lesson 3 finished. RAG answers with sources and a distance cut-off (0.5).
**Next step:** Lesson 4, Task 1: the hello graph (`scripts/hello_graph.py`).

**Check it works (2 minutes):**
1. `cd backend && source .venv/bin/activate`
2. Open the Ollama app
3. `pytest`  (7 tests pass)
4. `python ask.py Is smoking allowed on the campus`  (expect: "No. The entire hospital campus is a no-smoking...")
5. `python -m scripts.calibrate 0.5`  (expect: 15 of 15 pass, compare with reports/baseline_v2.md)

**Known problems:**
- Sources include unrelated chunks (needs a reranker, Lesson 9)
- 3B model is brittle: answers change with the chunks it sees
- MAX_DISTANCE=0.5 is a compromise, recheck after changing models

**Where I stopped mid-way:** nothing, clean stop.

**Open questions for my mentor:**
- (none right now)