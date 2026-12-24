# Status (updated 24 Dec 2026)

**Right now:** Lesson 4 finished. The RAG flow runs as a LangGraph and matches the baseline.
**Next step:** Lesson 5, Task 1: `GET /health` in `app/main.py` (FastAPI).

**Check it works (2 minutes):**
1. `cd backend && source .venv/bin/activate`
2. Open the Ollama app
3. `pytest`  (11 tests pass)
4. `python ask.py Is smoking allowed on the campus`  (expect: "No. The entire hospital campus is a no-smoking...")
5. `python -m scripts.calibrate 0.5 --graph`  (expect: 15 of 15 pass)
6. `diff reports/baseline_graph.md reports/calibration_0.5.md`  (expect: only times differ)

**Known problems:**
- Sources include unrelated chunks (needs a reranker, Lesson 9)
- 3B model is brittle: answers change with the chunks it sees
- MAX_DISTANCE=0.5 is a compromise, recheck after changing models
- No conversation memory yet (follow-up questions do not work)

**Where I stopped mid-way:** nothing, clean stop.

**Open questions for my mentor:**
- (none right now)