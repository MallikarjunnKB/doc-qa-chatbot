# Status (updated 1 Jan 2027)

**Right now:** Lesson 6 finished. The answer streams word by word over SSE, errors arrive as an event, 47 tests pass.
**Next step:** Lesson 7, Task 1: create the React app in `frontend/` and call /health from the browser.

**Check it works (3 minutes):**
1. `cd backend && source .venv/bin/activate`
2. Open the Ollama app (`curl http://localhost:11434` should say "Ollama is running")
3. `pytest`  (47 tests pass)
4. `fastapi dev app/main.py`, then in a second terminal:
   `curl -N -X POST http://127.0.0.1:8000/api/v1/ask/stream -H "Content-Type: application/json" -d '{"question": "Is smoking allowed on the campus?"}'`
   (expect word-by-word `token` events, then one `done` event)
5. If the database is empty: `python -m app.core.ingestion data/kaveri-hospital-handbook.pdf`
6. Optional: `python -m scripts.measure_stream`, `python -m scripts.calibrate 0.5 --graph` (expect 15 of 15)

**Known problems:**
- X-Demo-User is not security. Remove before any public deploy (real login in Project 2)
- A closed tab may not stop the model immediately, and every open stream holds a worker thread
- Sources include unrelated chunks (needs a reranker, Lesson 9)
- Duplicate uploads waste top_k
- 3B model is brittle: answers change with the chunks it sees
- MAX_DISTANCE=0.5 is a compromise, recheck after changing models
- No conversation memory yet (follow-up questions do not work)

**Where I stopped mid-way:** nothing, clean stop.

**Open questions for my mentor:**
- (none right now)