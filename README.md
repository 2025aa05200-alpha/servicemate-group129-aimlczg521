**ServiceMate**

Car rental desk chatbot for group 129, variant V22. It runs a local model (Qwen 1.5B by default, Phi-3 mini as the other option). No API key.

**Setup**

Python 3.12. We used the conda env python312-seml.

From this folder:

pip install -r requirements-cpu.txt
pip install -r requirements.txt
copy .env.example .env

requirements-cpu.txt is the CPU build of torch. If you have a CUDA machine, install requirements-gpu.txt instead of requirements-cpu.txt, then requirements.txt.

Leave SERVICEMATE_LLM=local in .env. The model weights download the first time a reply actually needs the model (a few GB) into the Hugging Face cache.

**Run the desk**

streamlit run app.py

Open the local URL it prints. Pick a customer, type a message, hit Send. Reset session clears that chat and any booking that was waiting for a yes. Saved preferences and old rentals stay.

Hours and "what do you remember about me?" are answered from the database and do not load the model. A booking, a quote, or a cancel does load it. On CPU that can take a minute or two, longer the first time while the weights load.

There is also a How to page in the sidebar with the same notes.

**Command line**

One message, prints JSON:

python -m servicemate turn --customer CUST1001 --session s1 --date 2026-12-11 --text "What are your hours?"

Back and forth in the terminal:

python -m servicemate chat --customer CUST1001 --session s1 --date 2026-12-11

Type quit to leave.

The database is created the first time you run anything. To wipe test bookings and put the four sample customers back:

python -m servicemate seed --reset

Sample accounts are CUST1001 to CUST1004. CUST1002 has an expired licence, so a booking on that account is refused. Say yes only after the desk asks you to confirm. A second yes does not make a second booking.

Run the fixed test set (this loads the model unless you pass --llm fake):

python -m servicemate eval

Unit tests, these do not download a model:

pytest

**Folders**

**servicemate**
The agent. Chat handling, tools, database, memory, prompts loading, local model, and the command line live here.

**prompts**
The system prompt files (v1, v2, react, few-shot examples). Which one is used is set in .env.

**eval**
The fixed test cases (cases.py) and the gold labels for the extraction check (extract_gold.py). Eval writes a summary under eval/output when you run it.

**tests**
pytest files.

**pages**
The extra Streamlit page, How to run.

**data**
SQLite file servicemate.db. Not in git. Created when you run.

**logs**
JSON lines for model calls and tool calls. Not in git. Default file is logs/servicemate.jsonl.

**scripts**  
A small helper that restarts Jupyter on the lab machine. You do not need it to run ServiceMate.
