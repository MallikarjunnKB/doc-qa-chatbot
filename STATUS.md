# Status (updated 30 Dec 2026)

**Right now:** Lesson 5 finished. A FastAPI backend with per-user isolation, clean errors, CORS and 37 tests.
**Next step:** Lesson 6, Task 1: streaming the answer word by word.

**Check it works (3 minutes):**
1. `cd backend && source .venv/bin/activate`
2. Open the Ollama app (`curl http://localhost:11434` should say "Ollama is running")
3. `pytest`  (37 tests pass)
4. `fastapi dev app/main.py`, then open http://127.0.0.1:8000/docs
5. Upload a PDF, ask the smoking question, and confirm Bob (header X-Demo-User: bob) sees nothing of Alice's
6. Optional: `python -m app.core.ingestion data/kaveri-hospital-handbook.pdf` (owner demo), then
   `python -m scripts.calibrate 0.5 --graph`  (expect 15 of 15, compare with reports/baseline_graph.md)

**Known problems:**
- X-Demo-User is not security. Remove before any public deploy (real login in Project 2)
- Sources include unrelated chunks (needs a reranker, Lesson 9)
- Duplicate uploads waste top_k
- 3B model is brittle: answers change with the chunks it sees
- MAX_DISTANCE=0.5 is a compromise, recheck after changing models
- No conversation memory yet (follow-up questions do not work)

**Where I stopped mid-way:** nothing, clean stop.

**Open questions for my mentor:**
- (none right now)