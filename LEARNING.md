# Learning log: Doc Q&A Chatbot

How to use this file: add one block at the end of every lesson (10 minutes). Write in your own words.
Never delete old blocks. The "What broke" sections are your interview stories.

---

## The project in one paragraph

A chatbot that answers questions about a PDF, shows its sources (file, page, section), and says
"I could not find this in the document" when the PDF does not contain the answer.
Runs privately on my Mac (Ollama + Chroma). Later the same code switches to the cloud
(AWS Bedrock + Pinecone) with one setting.

## The flow (keep this updated)

```
INGEST (once per PDF)    PDF -> Docling chunks -> embeddings (768 numbers each) -> Chroma

ANSWER (LangGraph)       START -> retrieve_node -> route_after_retrieve
                                    found   -> generate_node   -> END
                                    missing -> not_found_node  -> END
   retrieve_node    search Chroma, keep chunks at or below MAX_DISTANCE
   generate_node    prompt + chunks -> chat model -> answer, found flag, sources
   not_found_node   fixed "not found" answer, model never called
```

## Roadmap

| # | Lesson | Status |
|---|---|---|
| 1 | Skeleton (folders, venv, config, .env) | Done |
| 2 | Ingestion (Docling, Chroma) | Done |
| 3 | Answering (prompt, cut-off, sources, tests) | Done |
| 4 | LangGraph | Done |
| 5 | FastAPI (health, ask, upload, errors, API tests) | Next |
| 6 | Streaming answers | Planned |
| 7 | React chat UI | Planned |
| 8 | Cloud switch (Bedrock, Pinecone) | Planned |
| 9 | Quality (reranker, hybrid search, bigger golden set, safety) | Planned |
| 10 | Ship (deploy, README, demo video) | Planned |

Gap to build later: no conversation memory. "and on Saturday" has nothing to refer to.
Fix: a LangGraph node that rewrites a follow-up into a standalone question before searching.

## Files and what each one does

| File | Job |
|---|---|
| `app/config.py` | reads settings from `.env`, one shared `settings` object |
| `app/embeddings.py` | builds the embedding model (text to numbers) |
| `app/llm.py` | builds the chat model |
| `app/vectorstore.py` | opens the Chroma database |
| `app/ingestion.py` | PDF to chunks to Chroma, with `clean_metadata` |
| `app/schemas.py` | `Source` and `Answer` boxes (Pydantic) |
| `app/rag.py` | prompt, `retrieve`, `format_context`, `unique_sources`, `generate_answer`, `answer_question` (the baseline) |
| `app/graph.py` | the LangGraph: state, nodes, router, `answer_with_graph` |
| `ask.py` | ask one question from the terminal |
| `scripts/calibrate.py` | runs the golden questions at one or more cut-offs, `--graph` tests the graph |
| `scripts/hello_graph.py`, `choose_graph.py` | toy graphs I wrote to learn LangGraph |
| `tests/test_rag.py` | automated tests |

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
| LangGraph for the flow | new steps (rewrite question, rerank, retry) become nodes, not edits to one big function |
| `answer_question` kept next to the graph | it is the baseline I compare the graph against |
| `graph.py` imports `rag.py`, never the reverse | the other direction is a circular import, which Python refuses to run |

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

**Questions I still have**
- Why does one extra, unrelated-looking chunk change a complete answer into a short one?
- Would a stronger model on Bedrock fix the smoking and schedule problems on its own?

---

## Lesson 4: LangGraph (Dec 2026)

**What I built**
The same RAG flow as a graph (`app/graph.py`): a state, three nodes, a router that chooses a path,
and `answer_with_graph`. Two toy graphs first (`hello_graph.py`, `choose_graph.py`).
`calibrate.py` got a `--graph` flag so I can test either version with the same 15 questions.

**What I understand now**
- State is a shared notebook (a TypedDict, which is a dictionary with named keys).
- A node is a normal function. It gets the whole state and returns ONLY the slots it changes.
  LangGraph merges that into the notebook.
- An edge is an arrow. `START` and `END` are the entrance and exit.
- `compile()` locks the design. `invoke({...})` runs it with a starting state and returns the final
  state, which still contains slots no node touched (like `question`).
- A conditional edge has three parts: a router function that returns a LABEL, a path map that turns
  the label into a node NAME, and the nodes. The router only reads the state, it does no work.
- Node labels are the strings I gave to `add_node`. Edges must use those labels.
- Patch where a name is used. `from app.rag import retrieve` copies the name into the other
  module. Calling `rag.retrieve(...)` through the module looks it up at call time.
- Fake what a function CALLS, never the function under test.
- A refactor is finished when I can prove nothing changed. My proof is the same 15 questions.

**What broke, and what I changed**
1. `add_node("generate_node", "generate_node")`: I passed a string where the function belongs.
2. The path map held functions, but it must hold node names (strings).
3. `build_graph()` had no `return`, so it gave back `None`. A tiny test (`build_graph() is not None`)
   would have caught it in one second.
4. My test replaced the function it was testing (`monkeypatch.setattr(graph, "retrieve_node", ...)`),
   so it tested my fake, not my code. I also wrote `is` instead of `==`, and compared a list with
   the dictionary a node really returns.
5. A router label that is not in the path map gives `KeyError: 'nothing'`. A misspelled state key
   fails silently and produces a wrong result. That second kind is the dangerous one.
6. Debug prints left inside `graph.py` printed a diagram every time anything imported the file.
7. In `calibrate.py` I wrote `"closed"` instead of `["closed"]`. Looping over text gives one letter
   at a time, so that case passed whatever the answer said.
8. Did not make `answer_question` call the graph, because that would be a circular import.

**Numbers I can quote**
- 15 of 15 pass in both versions, same found flags, same sources.
- The only text difference was one word ("document" vs "context") although temperature is 0.
  So an exact model sentence must never be an assertion. Check for key facts instead.
- The first question of each run is slower because Ollama loads the model into memory.

**Known limits**
- The graph gives users nothing new yet. It is the structure for rewriting questions, reranking,
  retrying and memory.
- Still no conversation memory.

**Questions I still have**
- What exactly changes in a streamed answer when the model call is inside a node?

---

## Lesson 5: FastAPI backend (in progress)

**What I am building**
A web API around the graph: `/health`, `/ask`, upload and list documents, proper errors.

**What I understand now**
- (fill in after Task 1: endpoint, decorator, GET vs POST, the /docs page)

**What broke, and what I changed**
- (fill in as it happens)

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
| Metadata | the labels stored with each chunk (page, section, source) |
| Golden set | fixed questions with known answers, rerun after every change |
| Overfitting | tuning so much to the test questions that new questions do worse |
| Traceback | the trail of an error. Read the last line first |
| Refactor | change code structure without changing what it does |
| State | the shared notebook that travels through a LangGraph |
| Node | a function in the graph. Returns only the slots it changes |
| Edge | an arrow between nodes. A conditional edge chooses between several |
| Router | a function that reads the state and returns a label, it does no work |
| Circular import | two files importing each other, which Python refuses to run |
| Monkeypatch | temporarily replace a function during one test |