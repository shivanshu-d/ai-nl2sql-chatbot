# Clinic NL2SQL Assignment

This project is a working Natural Language to SQL backend for a clinic management dataset using Vanna 2.0, FastAPI, SQLite, Plotly, and Google Gemini.

## Stack

- Python 3.10+
- Vanna 2.0
- FastAPI
- SQLite
- Plotly
- Google Gemini (`gemini-2.5-flash` by default)

## Project Files

- `setup_database.py`: creates `clinic.db` and inserts realistic sample data
- `vanna_setup.py`: initializes Vanna 2.0, Gemini, SQLite runner, memory, and SQL helpers
- `seed_memory.py`: stores and loads question-SQL examples
- `main.py`: FastAPI app with `/health` and `/chat`
- `requirements.txt`: Python dependencies
- `RESULTS.md`: documented outputs for the assignment questions

## Setup

1. Create and activate a virtual environment in VS Code if you want isolation.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

4. Build the database:

```bash
python setup_database.py
```

5. Seed the Vanna memory examples:

```bash
python seed_memory.py
```

6. Start the API:

```bash
uvicorn main:app --port 8000 --reload
```

## How It Works

1. `setup_database.py` creates a clinic dataset with patients, doctors, appointments, treatments, and invoices.
2. `seed_memory.py` stores 15 strong NL-to-SQL examples and loads them into the Vanna setup flow.
3. `main.py` accepts a natural-language question, asks the NL2SQL service for SQL, validates that the SQL is safe, executes it on SQLite, and returns rows plus an optional Plotly chart.
4. `vanna_setup.py` wires Gemini + Vanna 2.0 components and falls back cleanly to a direct Gemini SQL prompt if agent method signatures differ across minor Vanna versions.

## API

### `GET /health`

Response:

```json
{
  "status": "ok",
  "database": "connected",
  "agent_memory_items": 15
}
```

### `POST /chat`

Request:

```json
{
  "question": "Top 5 patients by spending"
}
```

Response:

```json
{
  "message": "Query executed successfully.",
  "sql_query": "SELECT p.first_name, p.last_name, ROUND(SUM(i.total_amount), 2) AS total_spending FROM patients p JOIN invoices i ON i.patient_id = p.id GROUP BY p.id, p.first_name, p.last_name ORDER BY total_spending DESC LIMIT 5",
  "columns": ["first_name", "last_name", "total_spending"],
  "rows": [["Priya", "Patel", 12834.55]],
  "row_count": 5,
  "chart": {
    "data": [],
    "layout": {}
  },
  "chart_type": "bar"
}
```

## Validation Rules

- Only `SELECT` statements are allowed
- The API blocks `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `EXEC`, `GRANT`, `REVOKE`, `PRAGMA`, and related dangerous patterns
- System tables such as `sqlite_master` are blocked
- Multiple statements are rejected

## Notes

- `DemoAgentMemory` is not persistent by itself, so the seed examples are also saved to `memory_seed.json` and reloaded at startup.
- The API includes basic caching for repeated questions.
- The chart output is automatic when the result shape fits a bar or line chart.

## Run Commands

```bash
pip install -r requirements.txt
python setup_database.py
python seed_memory.py
uvicorn main:app --port 8000
```
