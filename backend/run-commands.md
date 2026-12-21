cd backend
python3 -m venv .venv (only first time while creating a project)
source .venv/bin/activate (run every time)

pip install -r requirements.txt 

python3 -m app.ingestion data/kaveri-hospital-handbook.pdf  
python3 -m app.llm.py
python3 try_search.py what was the opd timings of ramesh rao

pytest -v

python3 ask.py "What are the visiting hours"