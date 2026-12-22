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
ANSWER (every question)  question -> embedding -> nearest chunks -> cut-off filter
                         -> none left?  "not found" (model never called)
                         -> else prompt + chunks -> chat model -> answer + sources
```

## Files and what each one does

| File | Job |
|---|---|
| `app/config.py` | reads settings from `.env`, one shared `settings` object |
| `app/embeddings.py` | builds the embedding model (text to numbers) |
| `app/llm.py` | builds the chat model |
| `app/vectorstore.py` | opens the Chroma database |
| `app/ingestion.py` | PDF to chunks to Chroma, with `clean_metadata` |
| `app/schemas.py` | `Source` and `Answer` boxes |
| `app/rag.py` | prompt, `retrieve`, `format_context`, `unique_sources`, `answer_question` |
| `ask.py` | ask one question from the terminal |
| `scripts/calibrate.py` | runs the golden questions at one or more cut-offs, writes reports |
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

## Lesson 4: LangGraph (in progress)

**What I am building**
The same flow as a graph: retrieve, then decide, then either not_found or generate.

**What I understand now**
- (fill in after Task 1: state, nodes, edges, compile, invoke)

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