cd backend
python3 -m venv .venv (only first time while creating a project)
source .venv/bin/activate (run every time)

pip install -r requirements.txt 

python3 -m app.ingestion data/kaveri-hospital-handbook.pdf  
python3 -m app.llm.py
python3 try_search.py what was the opd timings of ramesh rao

pytest -v

python3 ask.py "What are the visiting hours"


# 1. The normal flow, becomes the new baseline
python -m scripts.calibrate 0.5
cp reports/calibration_0.5.md reports/baseline_normal.md

# 2. The graph flow
python -m scripts.calibrate 0.5 --graph
cp reports/calibration_0.5.md reports/graph_0.5.md

# 3. Compare
diff reports/baseline_normal.md reports/graph_0.5.md

#fastapi
fastapi dev app/main.py
uvicorn app.main:app --reload

to find out what kind of exception it is :
try:
    the_thing_that_fails()
except Exception as error:
    print("CLASS:", type(error).__name__)     # just the name, e.g. ConnectionError
    print("MESSAGE:", error)