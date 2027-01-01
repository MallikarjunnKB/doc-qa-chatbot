# Learning log: Doc Q&A Chatbot

How to use this file: add one block at the end of every lesson (10 minutes). Write in your own words.
Never delete old blocks. The "What broke" sections are your interview stories.

---

## The project in one paragraph

A chatbot that answers questions about a PDF, shows its sources (file, page, section), and says
"I could not find this in the document" when the PDF does not contain the answer.
Each user only ever sees their own documents. Runs privately on my Mac (Ollama + Chroma).
Later the same code switches to the cloud (AWS Bedrock + Pinecone) with one setting.

## The flow (keep this updated)

```
INGEST (once per PDF)    PDF -> Docling chunks -> each chunk stamped with source, page, section,
                         doc_id and owner_id -> embeddings (768 numbers) -> Chroma

ANSWER (LangGraph)       START -> retrieve_node -> route_after_retrieve
                                    found   -> generate_node   -> END
                                    missing -> not_found_node  -> END
   retrieve_node    search Chroma ONLY among this owner's chunks, keep those at or below MAX_DISTANCE
   generate_node    prompt + chunks -> chat model -> answer, found flag, sources
   not_found_node   fixed "not found" answer, model never called

WEB (FastAPI)            browser -> header X-Demo-User -> get_current_user -> route -> core code
   GET  /health
   POST /api/v1/ask
   POST /api/v1/documents          upload a PDF
   GET  /api/v1/documents          list MY documents
   DELETE /api/v1/documents/{id}   delete MY document
```

## How owner_id travels (the isolation chain)

```
UPLOAD:  header -> get_current_user -> route (user_id) -> ingest_pdf(owner_id)
         -> load_and_chunk_pdf -> clean_metadata stamps owner_id on EVERY chunk -> Chroma

ASK:     header -> get_current_user -> route (user_id) -> answer_with_graph(question, owner_id)
         -> graph state["owner_id"] -> retrieve_node -> rag.retrieve(question, owner_id)
         -> Chroma search with filter={"owner_id": owner_id}

LIST / DELETE: the same user_id goes to list_documents(owner_id) / delete_document(doc_id, owner_id)
```
If one link is missing, nothing crashes. Data is silently unprotected or silently invisible.
That is why each link has its own test, and why one end-to-end test uses a real database.

## Roadmap

| # | Lesson | Status |
|---|---|---|
| 1 | Skeleton (folders, venv, config, .env) | Done |
| 2 | Ingestion (Docling, Chroma) | Done |
| 3 | Answering (prompt, cut-off, sources, tests) | Done |
| 4 | LangGraph | Done |
| 5 | FastAPI (health, ask, documents, owners, errors, CORS, tests) | Done |
| 6 | Streaming answers | Next |
| 7 | React chat UI | Planned |
| 8 | Cloud switch (Bedrock, Pinecone) | Planned |
| 9 | Quality (reranker, hybrid search, bigger golden set, safety) | Planned |
| 10 | Ship (deploy, README, demo video) | Planned |

Gaps to build later: no conversation memory ("and on Saturday" has nothing to refer to), duplicate
uploads waste top_k, real login (Project 2).

## Folder structure

```
doc-qa-chatbot/
  LEARNING.md  STATUS.md  .gitignore  (README.md in Lesson 10)
  frontend/                    (Lesson 7)
  backend/
    app/
      config.py                settings
      main.py                  creates the FastAPI app, plugs in routers, CORS
      core/                    the brain, NO web code in it
        embeddings.py  llm.py  vectorstore.py  ingestion.py
        rag.py  graph.py  schemas.py  documents.py
      api/                     the web layer, may import core, core never imports api
        deps.py                get_current_user
        schemas.py             AskRequest, AskResponse, SourceOut, DocumentOut
        routes/                health.py  ask.py  documents.py
    scripts/                   things a human runs: ask.py, calibrate.py, toy graphs
    tests/                     test_api, test_rag, test_documents, test_deps, test_isolation
    data/  reports/  chroma_db/    (ignored by Git)
```

## Decisions I made (and why)

| Decision | Why |
|---|---|
| Docling instead of PyPDF | understands headings and tables, gives chunks with page and section |
| Ollama + Chroma for development | free, private, no accounts |
| Bedrock + Pinecone for deployment | cloud, free Pinecone tier, one setting switches providers |
| Separate small files for llm, embeddings, vectorstore | only one file changes when the provider changes |
| Pydantic for `Source`/`Answer` | they become the JSON the API sends to React |
| Our code attaches sources, not the model | small models invent page numbers |
| `MAX_DISTANCE=0.5` | a compromise from measured data (see Lesson 3) |
| LangGraph for the flow | new steps (rewrite question, rerank, retry) become nodes |
| `answer_question` kept next to the graph | it is the baseline I compare the graph against |
| `graph.py` imports `rag.py`, never the reverse | the other direction is a circular import |
| `core/` never imports `api/` | the brain does not know it is behind a website |
| Separate web shapes (`api/schemas.py`) from core shapes | the web shape is a public promise to the frontend |
| Plain `def` endpoints, not `async def` | our model and database calls block, FastAPI runs plain functions in a thread pool |
| `doc_id` for every document, file name only for display | two users can upload the same file name |
| Filter by `owner_id` INSIDE the database query | see Lesson 5 |
| Another user's document answers 404, not 403 | 403 would confirm the id exists |
| owner_id is a required argument in core functions | forgetting it is a loud error, not a silent leak |
| Catch only the specific exception (`ConnectionError`, `EmptyDocumentError`) | a bare `except` hides real bugs |

---

## Lesson 1: Project skeleton (Dec 2026)

**What I built**
Folder structure, virtual environment, `requirements.txt`, `.env` and `.env.example`,
`config.py`, `check_setup.py`, `.gitignore`.

**What I understand now**
- RAG = Retrieval (find the right pages) + Generation (the model writes the answer from them).
- A virtual environment is a private toolbox per project, so projects cannot clash.
- `.env` holds real private settings and never goes to GitHub. `.env.example` is the blank
  form that does go to GitHub.
- `config.py` is the single place that reads settings. Other files import `settings` from it.
- `os.getenv("NAME", "default")` always returns text, so numbers need `int(...)` or `float(...)`.

**What broke, and what I changed**
1. `.gitignore` was inside `backend/`, so `cat .gitignore` from the root failed.
   Moved it to the project root so it covers `backend/` and `frontend/`.
2. VS Code did not show `backend/.venv` as an interpreter, because macOS hides folders that
   start with a dot. Fixed with `.vscode/settings.json` (`python.defaultInterpreterPath`).
3. VS Code showed Python 3.15 but the project toolbox used 3.14. Mismatched interpreters cause
   false "import not found" warnings.

**Commands worth remembering**
```
python3 -m venv .venv          create the toolbox
source .venv/bin/activate      open it (every new terminal)
pip install -r requirements.txt
git check-ignore -v backend/.env     proves a file is ignored
```

---

## Lesson 2: Ingestion with Docling and Chroma (Dec 2026)

**What I built**
`embeddings.py`, `vectorstore.py`, `ingestion.py`, `try_search.py`. A PDF becomes chunks,
chunks become vectors, vectors are stored in Chroma with labels (source, page, pages, section).

**What I understand now**
- A chunk is a small piece of the document. Overlap stops an idea being cut in half.
- An embedding turns text into a list of numbers (768 here). Similar meaning gives similar numbers.
- Chroma saves four things per chunk: an id, the vector, the text, and the labels.
- The **distance is not stored**. It is calculated fresh for each question. Lower means closer.
- The same embedding model must be used to store and to search.
- A normal database finds exact matches. A vector database finds nearest neighbours by meaning.
  (Postgres with pgvector can do both.)
- Docling counts pages from 1, PyPDF from 0. I checked against the PDF viewer: Docling is right.

**What broke, and what I changed**
1. `ImportError: docling-parse is required`. The last line of the error said exactly what to
   install. `langchain-docling` only pulls in the slim version. Installed the full `docling`.
2. Assumed `DoclingLoader` returns pages. It returns **chunks** by default (document-native
   chunking), so my own text splitter was unnecessary and I deleted it.
3. Docling metadata is nested (`dl_meta` > `doc_items` > `prov` > `page_no`), and Chroma only
   accepts simple values. Wrote `clean_metadata` to flatten it to source/page/pages/section.
4. `similarity_search_with_score(question=...)` failed with "missing argument query".
   The parameter is called `query`. Named arguments must match the function's own names.
5. Two `try_search.py` files existed because `touch` ran from the wrong folder.

**Numbers I can quote**
- 39 chunks from an 11-page handbook.
- First search: "What are the visiting hours" returned distances 0.391, 0.449, 0.488, 0.492.

---

## Lesson 3: Answering with RAG (Dec 2026)

**What I built**
`llm.py`, the prompt, `retrieve` with a distance cut-off, `format_context`, `unique_sources`,
`answer_question`, `ask.py`, `scripts/calibrate.py`, and automated tests with pytest.

**What I understand now**
- Grounding: tell the model to use ONLY the context, and give it an exact sentence to use when
  the answer is missing. Our code checks for that sentence to set `found`.
- The cut-off (`MAX_DISTANCE`) is a gate. Chunks at or below the limit pass. If none pass,
  the model is never called, which is faster, cheaper and safer.
- Too wide a gate lets junk reach the model. Too strict a gate rejects good questions.
- A dictionary uses `meta["page"]`. An object uses `source.page`.
- A function without `return` gives back `None`, and a loop with `return` inside stops after
  the first round.
- A test with no `assert` always passes, so it protects nothing. Break the code on purpose to
  check that a test can fail.
- Read a wrong answer in layers: (1) did retrieval find the right chunk, (2) did the model use
  it correctly, (3) are the sources fair.
- dataclass has no checking. Pydantic checks and converts. Use Pydantic for data that goes
  to or from the outside (web, JSON, model replies).

**What broke, and what I changed**
1. **Smoking question answered "Yes. The campus is a no-smoking zone."** Retrieval was
   excellent (distance 0.147). The chunk starts with the question text, and the 3B model
   answered that question instead of reading the answer. The cut-off could not fix it, because it
   was a generation problem. Changing prompt rule 3 from "keep answers short" to "give complete
   answers" fixed it.
2. **Dr. Rao's schedule gave days but no times.** At cut-off 0.45 (3 chunks) the answer was
   complete. At 0.55 (4 chunks) it was not. I removed one chunk at a time: removing any of
   three different chunks fixed it, so no single chunk was to blame. The model is brittle, and
   the "keep answers short" rule made it worse. Same fix as above.
3. **Cut-off 0.3 rejected every good question** (their best distances were 0.37 to 0.40).
   Cut-off 99 let junk through. Chose 0.5 as a compromise and wrote down why.
4. **Sources included unrelated pages.** Code cites every kept chunk, not the chunks the model
   used. A tighter cut-off cannot separate them because their distances are close to the good
   ones. Left as a known limit, to fix later with a reranker.
5. Prompt mistakes I fixed: strings glued together with no space, a stray comma after the
   not-found sentence, long runs of spaces inside triple quotes, and `? :` (JavaScript) instead
   of `a if condition else b`.
6. Tuning the prompt on the same 10 questions risks overfitting, so I added 5 questions I had not
   tuned on.

**Numbers I can quote**
- 15 golden questions: 15 pass at `MAX_DISTANCE=0.5` (10 used for tuning, 5 held out).
- Relevant chunks sit at distance 0.15 to 0.45. Off-topic questions sit at 0.71 to 0.74.
- Cut-off comparison on the first 10 questions: 99 gave 8 of 10, 0.55 gave 8 of 10,
  0.45 gave 9 of 10, 0.3 gave 5 of 10.
- Off-topic questions answer in well under a second because the model is not called.

**Known limits**
- Sources show every kept chunk, not only the ones the model used.
- 15 questions is a small sample.
- A 3B model is brittle. Its answer changes with which chunks it sees.
- Docling turns tables into sentences like "Dr. X, Days = Mon", which leak into answers.

---

## Lesson 4: LangGraph (Dec 2026)

**What I built**
The same RAG flow as a graph (`graph.py`): a state, three nodes, a router that chooses a path,
and `answer_with_graph`. Two toy graphs first (`hello_graph.py`, `choose_graph.py`).
`calibrate.py` got a `--graph` flag so I can test either version with the same 15 questions.

**What I understand now**
- State is a shared notebook (a TypedDict, which is a dictionary with named keys).
- A node is a normal function. It gets the whole state and returns ONLY the slots it changes.
- An edge is an arrow. `START` and `END` are the entrance and exit.
- `compile()` locks the design. `invoke({...})` runs it with a starting state and returns the final
  state, which still contains slots no node touched.
- A conditional edge has three parts: a router function that returns a LABEL, a path map that turns
  the label into a node NAME, and the nodes. The router only reads the state, it does no work.
- Patch where a name is used. Fake what a function CALLS, never the function under test.
- A refactor is finished when I can prove nothing changed. My proof is the same 15 questions.

**What broke, and what I changed**
1. `add_node("generate_node", "generate_node")`: I passed a string where the function belongs.
2. The path map held functions, but it must hold node names (strings).
3. `build_graph()` had no `return`, so it gave back `None`.
4. My test replaced the function it was testing, so it tested my fake, not my code.
5. A router label that is not in the path map gives `KeyError`. A misspelled state key fails
   silently and gives a wrong result. That second kind is the dangerous one.
6. Debug prints left in `graph.py` printed a diagram every time anything imported the file.
7. In `calibrate.py` I wrote `"closed"` instead of `["closed"]`. Looping over text gives one letter
   at a time, so that case passed whatever the answer said.
8. Did not make `answer_question` call the graph, because that would be a circular import.

**Numbers I can quote**
- 15 of 15 pass in both versions, same found flags, same sources.
- One word differed ("document" vs "context") although temperature is 0. An exact model sentence
  must never be an assertion. Check for key facts instead.

---

## Lesson 5: FastAPI backend (Dec 2026)

**What I built**
A web API around the graph: `/health`, `POST /api/v1/ask`, and upload, list and delete for documents.
Input validation, clean errors, per-user isolation with `owner_id`, CORS for the React app, and
37 automated tests. I also reorganised the folders into `core/`, `api/` and `scripts/`.

**What I understand now**
- An endpoint is a method plus a path. `GET` reads, `POST` sends data in the body, `DELETE` removes.
- A decorator (`@router.get(...)`) turns a normal function into an endpoint. A router groups related
  endpoints, `main.py` plugs the routers in.
- Pydantic checks input on the way in (422 if wrong) and shapes output on the way out.
- Status codes: 2xx success, 4xx the request is wrong (413 too large, 415 wrong type, 422 failed
  validation, 404 not found), 5xx the server has a problem (500 crash, 503 a service I depend on is down).
- Log the real error on the server with `logger.exception`. Send the user a short message. The user
  must never see a traceback, a file path or "Ollama".
- To find an exception's class: reproduce the failure, catch it with `except Exception as error`,
  print `type(error).__name__`, then catch only that class. Mine was `ConnectionError`.
- Never trust an upload. Check size, check the content (`%PDF-` is only a first check), never use the
  user's file name as a path, save under a name I choose in a temporary folder.
- A dependency (`Depends(get_current_user)`) runs before the route and hands it a value.
  `get_current_user` is a STAND-IN: it reads the `X-Demo-User` header, or says "demo".
  Real login replaces that one function later.
- Authentication = who are you. Authorization = what may you touch. I built the second half properly.
- Filter by owner INSIDE the database query, not afterwards in Python:
  1. the search returns the top 4 chunks of everyone, so filtering afterwards can leave Bob with nothing
     even though his own document answers the question,
  2. other users' text never leaves the database, so a bug in my loop cannot leak it,
  3. the database skips what it does not need to return.
- A test that fakes the neighbours of a function cannot see the wires between functions. 21 tests passed
  while `owner_id` was never stored. Tests that record what they were handed, plus one end-to-end test
  with a real database, close that gap.
- CORS: a browser blocks a page from reading answers from another origin unless the API says that
  origin is allowed. List exact origins, never `*` for an API with user data.

**What broke, and what I changed**
1. A test posted to `/app/v1/app` instead of `/api/v1/ask`, got 404 instead of 422. Be exact about the
   status code you expect: 404 means the URL does not exist, 422 means validation ran.
2. A bare `except:` in `/ask` turned every bug into "service unavailable", and the `try` was too wide.
   Now only the call that can fail is inside `try`, and only `ConnectionError` is caught.
3. `python: command not found`. The virtual environment was not active and I was in the wrong folder.
4. The DELETE path said `/document/{id}` while the others said `/documents`.
5. A test patched `remove_document` (the route itself) instead of `delete_document` (what it calls),
   so it passed without testing my code.
6. The 503 message said "Ollama unreachable", which leaked an internal detail. Split into a log message
   for me and a user message for them.
7. `owner_id` was a parameter of `clean_metadata` but never put in the returned labels, and
   `answer_with_graph` never put it in the graph state. No crash, no failing test, silent bug.
8. `except ValueError` for empty PDFs would have caught any other ValueError too. Replaced it with my own
   `EmptyDocumentError`, plus a test that an unrelated ValueError still gives 500.
9. A leftover `TODO` test with no `assert` passed without checking anything.
10. Changing a function signature broke old tests that faked it with the old shape. That was useful:
    the failing tests were my to-do list.

**Numbers I can quote**
- 37 tests pass, none need Ollama or a real database except the isolation test, which uses a temporary one.
- Manual isolation proof with two users: Alice sees her document, Bob sees an empty list, Bob's question
  finds no chunks and answers "not found" instantly without calling the model, Bob's delete of her
  document gets 404.

**Known limits**
- `X-Demo-User` can be typed by anyone, so it is NOT security. Remove before any public deploy.
- Everyone without the header is the user `demo`, so anonymous visitors would share one data space.
- No upload quota per user, no rate limit, no limit on the length of the user id.
- Uploading the same PDF twice stores duplicate chunks and wastes `top_k`.
- Upload runs synchronously, so a big PDF ties up a worker.
- `unique_sources` keys on (file, page), so two different documents with the same name merge citations.
- `%PDF-` only stops lazy fakes. Docling still parses the file in the same process.
- Prompt injection is not handled yet.
- `list_documents` reads the labels of every chunk of that owner each time.

**Questions I still have**
- How does the browser actually show text arriving word by word? (Lesson 6)

---


## Lesson 6: Streaming answers (Jan 2027)


**What I built**

stream_answer() in core/graph.py: a generator that yields token events while the model writes, then exactly one done event with the full answer, the found flag and the sources.
api/sse.py: turns those events into Server-Sent Events text.
POST /api/v1/ask/stream: sends the answer word by word. Errors become an error event.
scripts/measure_stream.py: time to first token versus total time.
10 new tests (47 in total), none of them need Ollama.

**What I understand now**

A generator gives values one at a time with yield, so the caller can use each one as soon as it is ready.
graph.stream(..., stream_mode=["messages", "updates"], version="v2") yields parts while the graph runs. messages gives (token chunk, metadata) and the metadata says which node asked the model (langgraph_node). updates gives what each node returned when it finished.
SSE is plain text over a normal HTTP response that stays open. A message is event: name, then data: {json}, then a blank line. The JSON is one line, so a newline inside a token cannot end the message early.
The core yields plain Python dictionaries and knows nothing about SSE. The web layer formats them. The same core could feed a WebSocket or a Slack bot.
The done event is the source of truth:
when the cut-off stops the search there are ZERO tokens, so done.answer is the only place the text exists,
the sources and the found flag are only known once the model has finished,
if the client missed a token, it can replace its text with the complete answer.
Validation (422) still happens before the stream starts, because FastAPI checks the body first.
Once the first byte is sent the status is already 200. After that, failures must travel through the stream as an error event. Raising HTTPException inside the generator just breaks the connection (curl error 18). A client must treat a stream that ends without done as a failure.
At the outer edge of a stream a catch-all is right, but never silently: log the full traceback and send a generic message. The specific ConnectionError gets a friendly message.
Headers Cache-Control: no-cache and X-Accel-Buffering: no stop proxies from holding the stream back.
SSE rather than WebSockets: one question in, one stream out, and plain HTTP works with CORS, auth headers, proxies and curl. WebSockets only when I need a real two-way channel (voice, a human interrupting an agent).
The browser's built-in EventSource only supports GET, so the React app will read the stream with fetch and a stream reader, and send the question and X-Demo-User header with POST.

**What broke, and what I changed**

raise HTTPException(503) inside the generator gave curl: (18) transfer closed with outstanding read data. The error event had arrived, but the connection ended badly. Removed the raise, the error event is the report.
Removing the node-name filter in stream_answer changed nothing today, because only one node calls the model. I keep it as a guard for the future: a rewrite-question or relevance-check node will call a model too, and its tokens must never reach the user.
A malformed event (token without text) gives KeyError, an unknown type gives ValueError. Both fail loudly, which is better than sending garbage.
The measurement looked too good (0.05s). My warm-up used the same question as the first benchmark question, and Ollama caches a prompt it has just seen. Use a different warm-up question and report a range.

**Numbers I can quote (llama3.2 3B, Ollama, MacBook Air)**

First token: about 0.5 to 0.8 s for a new question, as low as 0.05 s when Ollama has the prompt cached.
Full answer: 0.8 to 1.6 s for 16 to 44 tokens.
Off-topic question: 0.02 s, because the model is never called.
47 tests pass.

**Known limits**

If the user closes the tab, the model may keep generating for a moment (wasted compute once it is on Bedrock).
Every open stream holds one worker thread for its whole length, so many slow streams could block others.
No output length cap yet (num_predict).
An error in the middle of an answer leaves partial text on screen. The client must handle it.
The /docs page cannot show a stream. Use curl -N.
Idea for later: check that the model is reachable before starting the stream so a real 503 is possible.

**Questions I still have**

How does the React side read a POST stream and keep the UI smooth while tokens arrive?
---

## Template for the next lesson

```markdown
## Lesson N: Title (date)

**What I built**

**What I understand now (own words)**

**What broke, and what I changed**
1.

**Numbers I can quote**

**Known limits**

**Questions I still have**
```

---

## Glossary (add words as you meet them)

| Word | Plain meaning |
|---|---|
| RAG | find the right chunks, then let the model answer from them |
| Chunk | a small piece of the document |
| Embedding | a piece of text turned into numbers that capture its meaning |
| Vector store | a database that finds the nearest embeddings fast |
| Distance | how far apart a question and a chunk are. Lower means more similar |
| Cut-off | the maximum distance a chunk may have to reach the model |
| Grounding | forcing the model to answer from provided text only |
| Metadata | the labels stored with each chunk (page, section, source, owner) |
| Golden set | fixed questions with known answers, rerun after every change |
| Overfitting | tuning so much to the test questions that new questions do worse |
| Traceback | the trail of an error. Read the last line first |
| Refactor | change code structure without changing what it does |
| State | the shared notebook that travels through a LangGraph |
| Node / Edge / Router | a function in the graph / an arrow / a function that picks the arrow |
| Circular import | two files importing each other, which Python refuses to run |
| Monkeypatch | temporarily replace a function during one test |
| Endpoint | a method plus a path that a program can call over the web |
| Status code | a number saying how a request went (200 ok, 404 not found, 422 bad input, 503 unavailable) |
| Dependency | a function FastAPI runs before a route, whose result is handed to the route |
| owner_id | the stamp on every chunk saying whose document it is |
| Authentication | proving who you are |
| Authorization | what you are allowed to touch |
| CORS | the rule that decides which websites may read answers from my API |
| Spy / fake | a pretend part used in a test that records what it was given |
| Generator / yield | a function that hands back values one at a time instead of all at the end |
| Token | a small piece of text the model writes at a time (a word or part of a word) |
| Time to first token |	how long until the first piece of the answer appears |
| SSE | Server-Sent Events: text messages over one open HTTP response |
| stream_mode | which kind of updates graph.stream() should give (messages, updates) |
| Preflight | the browser's OPTIONS request that asks "may I send this?" before a cross-origin call |
| Prompt cache | the model server remembering work on a prompt it has just seen |