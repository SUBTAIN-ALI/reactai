# Run and test

## 1. Install dependencies (recommended: use the project venv)

```bash
cd /Users/apple/Projects/AI/budget_trip_planner
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Set OpenAI API key (use a .env file)

Create a `.env` file in the project root:

```bash
# .env
OPENAI_API_KEY=your-openai-api-key
```

Optional:
```
OPENAI_MODEL=gpt-4o-mini
```

The app loads `.env` automatically via `config.py`. Do not commit `.env` (add it to `.gitignore`).

## 3. Start the server

```bash
uvicorn main:app --reload
```

Server runs at **http://127.0.0.1:8000**.

- Docs: http://127.0.0.1:8000/docs  
- Health: http://127.0.0.1:8000/

## 4. Test with a prompt

Send your prompt in the `user_input` field. Use either **curl** below or the interactive docs at **http://127.0.0.1:8000/docs** (click POST /run-task → Try it out, then edit the JSON body and Execute).

**Health / list tasks**
```bash
curl http://127.0.0.1:8000/
```

**Task: travel_feasibility** (uses tools)
```bash
curl -X POST http://127.0.0.1:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"task_name": "travel_feasibility", "user_input": "I have $1200 and want to visit Tokyo for a week"}'
```

**Task: resume_analysis** (no tools)
```bash
curl -X POST http://127.0.0.1:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"task_name": "resume_analysis", "user_input": "I know Python, SQL and have 5 years of experience"}'
```

**Invalid task (expect 400)**
```bash
curl -X POST http://127.0.0.1:8000/run-task \
  -H "Content-Type: application/json" \
  -d '{"task_name": "unknown_task", "user_input": "hello"}'
```

## 5. Test Task 2: ReAct agent

The ReAct agent (`POST /run-react`) runs a standalone Reason + Act loop: it may call tools (flight, hotel, food cost) over multiple steps and returns the full reasoning trace (Thought, Action, Observation, Final Answer).

**ReAct agent**
```bash
curl -X POST http://127.0.0.1:8000/run-react \
  -H "Content-Type: application/json" \
  -d '{"user_input": "I have $1200 and want to visit Tokyo for a week"}'
```

Response shape: `{"output": "full reasoning trace including Thought, Action, Observation, Final Answer"}`.

You can also use **http://127.0.0.1:8000/docs** → POST /run-react → Try it out, then set `user_input` and Execute.
