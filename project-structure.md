doc-qa-chatbot/
├── README.md              (written in Lesson 10)
├── STATUS.md              ← moved here from backend/
├── LEARNING.md            ← moved here from backend/
├── .gitignore
├── frontend/              (Lesson 7, a React app)
└── backend/
    ├── app/
    │   ├── main.py        creates the FastAPI app, joins the routers
    │   ├── config.py      settings (stays here, everything uses it)
    │   ├── core/          the RAG brain, with no web code in it
    │   │   ├── embeddings.py  llm.py  vectorstore.py
    │   │   ├── ingestion.py   rag.py  graph.py  schemas.py
    │   └── api/           the web layer
    │       ├── deps.py    get_current_user, shared helpers
    │       ├── schemas.py AskRequest, AskResponse ...
    │       └── routes/    health.py  ask.py  documents.py
    ├── scripts/           things humans run: ask.py, calibrate.py, check_setup.py ...
    ├── tests/             (later split into core/ and api/)
    ├── data/  reports/  chroma_db/    (all ignored by Git)
    ├── .env  .env.example  requirements.txt  requirements-dev.txt  pytest.ini