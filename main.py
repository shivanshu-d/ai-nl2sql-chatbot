from __future__ import annotations

import json
import logging
import sqlite3
from functools import lru_cache
from typing import Any

import plotly.express as px
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from vanna_setup import (
    DB_PATH,
    SQLGenerationError,
    VannaSetupError,
    ValidationError,
    execute_select,
    get_nl2sql_service,
    load_seed_examples,
    validate_sql,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("clinic-nl2sql")

app = FastAPI(title="Clinic NL2SQL API", version="1.0.0")


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


class ChatResponse(BaseModel):
    message: str
    sql_query: str
    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    chart: dict[str, Any] | None = None
    chart_type: str | None = None


@lru_cache(maxsize=1)
def get_service():
    return get_nl2sql_service()


@lru_cache(maxsize=128)
def cached_sql(question: str) -> str:
    return get_service().generate_sql(question)


@app.get("/health")
def health() -> dict[str, Any]:
    database_status = "disconnected"
    try:
        connection = sqlite3.connect(DB_PATH)
        connection.execute("SELECT 1")
        database_status = "connected"
    except sqlite3.Error:
        database_status = "error"
    finally:
        try:
            connection.close()
        except Exception:
            pass

    memory_items = 0
    try:
        memory_items = get_service().memory_count()
    except Exception:
        memory_items = len(load_seed_examples())

    return {
        "status": "ok",
        "database": database_status,
        "agent_memory_items": memory_items,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    logger.info("Received question: %s", question)

    try:
        sql = cached_sql(question)
        validated_sql = validate_sql(sql)
        columns, rows = execute_select(validated_sql)
    except VannaSetupError as exc:
        logger.exception("Vanna setup failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except SQLGenerationError as exc:
        logger.exception("SQL generation failed")
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValidationError as exc:
        logger.warning("Blocked unsafe SQL: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except sqlite3.Error as exc:
        logger.exception("Database query failed")
        raise HTTPException(status_code=400, detail=f"Database error: {exc}") from exc
    except Exception as exc:
        logger.exception("Unexpected error")
        raise HTTPException(status_code=500, detail=f"Unexpected error: {exc}") from exc

    message = "Query executed successfully."
    if not rows:
        message = "No data found for this question."

    chart_payload, chart_type = build_chart(columns, rows)

    return ChatResponse(
        message=message,
        sql_query=validated_sql,
        columns=columns,
        rows=rows,
        row_count=len(rows),
        chart=chart_payload,
        chart_type=chart_type,
    )


def build_chart(columns: list[str], rows: list[list[Any]]) -> tuple[dict[str, Any] | None, str | None]:
    if len(columns) < 2 or not rows:
        return None, None

    x_values = [row[0] for row in rows[:20]]
    y_values = [row[1] for row in rows[:20]]
    if not any(isinstance(value, (int, float)) for value in y_values):
        return None, None

    try:
        if all(isinstance(value, str) and "-" in value for value in x_values):
            figure = px.line(x=x_values, y=y_values, labels={"x": columns[0], "y": columns[1]})
            chart_type = "line"
        else:
            figure = px.bar(x=x_values, y=y_values, labels={"x": columns[0], "y": columns[1]})
            chart_type = "bar"
        figure.update_layout(margin=dict(l=20, r=20, t=30, b=20))
        return json.loads(figure.to_json()), chart_type
    except Exception:
        return None, None
