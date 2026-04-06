from __future__ import annotations

import inspect
import json
import os
import re
import sqlite3
from difflib import SequenceMatcher
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*args: Any, **kwargs: Any) -> bool:
        return False


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "clinic.db"
MEMORY_SEED_PATH = BASE_DIR / "memory_seed.json"

DEFAULT_SYSTEM_PROMPT = """
You are an NL2SQL assistant for a SQLite clinic database.
Return a single SQLite SELECT query only.
Do not add markdown fences, explanations, comments, or non-SQL text.
Use only these tables: patients, doctors, appointments, treatments, invoices.
Never query sqlite_master or any system table.
Prefer deterministic aliases and include LIMIT clauses for broad listings when sensible.
""".strip()

SCHEMA_DESCRIPTION = """
Tables and columns:

patients(
  id INTEGER PRIMARY KEY,
  first_name TEXT NOT NULL,
  last_name TEXT NOT NULL,
  email TEXT,
  phone TEXT,
  date_of_birth DATE,
  gender TEXT,
  city TEXT,
  registered_date DATE
)

doctors(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  specialization TEXT,
  department TEXT,
  phone TEXT
)

appointments(
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL,
  doctor_id INTEGER NOT NULL,
  appointment_date DATETIME,
  status TEXT,
  notes TEXT,
  FOREIGN KEY(patient_id) REFERENCES patients(id),
  FOREIGN KEY(doctor_id) REFERENCES doctors(id)
)

treatments(
  id INTEGER PRIMARY KEY,
  appointment_id INTEGER NOT NULL,
  treatment_name TEXT,
  cost REAL,
  duration_minutes INTEGER,
  FOREIGN KEY(appointment_id) REFERENCES appointments(id)
)

invoices(
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL,
  invoice_date DATE,
  total_amount REAL,
  paid_amount REAL,
  status TEXT,
  FOREIGN KEY(patient_id) REFERENCES patients(id)
)
""".strip()


class VannaSetupError(RuntimeError):
    pass


class SQLGenerationError(RuntimeError):
    pass


class ValidationError(RuntimeError):
    pass


@dataclass
class VannaComponents:
    agent: Any | None
    memory: Any | None
    tool_registry: Any | None
    runner: Any | None
    llm_service: Any | None
    memory_examples: list[dict[str, str]]


def _safe_import() -> dict[str, Any]:
    try:
        from vanna import Agent, AgentConfig
        from vanna.core.registry import ToolRegistry
        from vanna.core.user import RequestContext, User, UserResolver
        from vanna.integrations.google import GeminiLlmService
        from vanna.integrations.local.agent_memory import DemoAgentMemory
        from vanna.integrations.sqlite import SqliteRunner
        from vanna.tools import RunSqlTool, VisualizeDataTool
        from vanna.tools.agent_memory import (
            SaveQuestionToolArgsTool,
            SearchSavedCorrectToolUsesTool,
        )
    except ImportError as exc:
        raise VannaSetupError(
            "Vanna 2.0 is not installed. Run `pip install -r requirements.txt` first."
        ) from exc

    return {
        "Agent": Agent,
        "AgentConfig": AgentConfig,
        "ToolRegistry": ToolRegistry,
        "RequestContext": RequestContext,
        "User": User,
        "UserResolver": UserResolver,
        "GeminiLlmService": GeminiLlmService,
        "DemoAgentMemory": DemoAgentMemory,
        "SqliteRunner": SqliteRunner,
        "RunSqlTool": RunSqlTool,
        "VisualizeDataTool": VisualizeDataTool,
        "SaveQuestionToolArgsTool": SaveQuestionToolArgsTool,
        "SearchSavedCorrectToolUsesTool": SearchSavedCorrectToolUsesTool,
    }


def _build_with_supported_kwargs(factory: Any, **kwargs: Any) -> Any:
    signature = inspect.signature(factory)
    supported = {key: value for key, value in kwargs.items() if key in signature.parameters}
    return factory(**supported)


def _register_tool(tool_registry: Any, tool: Any) -> None:
    for method_name in ("register", "register_tool", "add", "add_tool"):
        method = getattr(tool_registry, method_name, None)
        if callable(method):
            method(tool)
            return
    raise VannaSetupError("Unable to register tool with ToolRegistry.")


def _call_optional(obj: Any, method_names: list[str], *args: Any, **kwargs: Any) -> Any:
    for method_name in method_names:
        method = getattr(obj, method_name, None)
        if callable(method):
            return method(*args, **kwargs)
    return None


def _build_gemini_client(api_key: str) -> Any | None:
    try:
        from google import genai
    except ImportError:
        return None
    return genai.Client(api_key=api_key)


def load_seed_examples() -> list[dict[str, str]]:
    if not MEMORY_SEED_PATH.exists():
        return []
    return json.loads(MEMORY_SEED_PATH.read_text(encoding="utf-8"))


def save_seed_examples(examples: list[dict[str, str]]) -> None:
    MEMORY_SEED_PATH.write_text(json.dumps(examples, indent=2), encoding="utf-8")


def build_vanna_components() -> VannaComponents:
    load_dotenv()
    imports = _safe_import()

    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not DB_PATH.exists():
        raise VannaSetupError(f"Database not found at {DB_PATH}. Run setup_database.py first.")

    examples = load_seed_examples()
    memory = imports["DemoAgentMemory"]()
    seed_demo_memory(memory, examples)

    if not api_key:
        return VannaComponents(
            agent=None,
            memory=memory,
            tool_registry=None,
            runner=None,
            llm_service=None,
            memory_examples=examples,
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    llm_service = _build_with_supported_kwargs(
        imports["GeminiLlmService"],
        api_key=api_key,
        model=model_name,
        model_name=model_name,
    )

    runner = _build_with_supported_kwargs(
        imports["SqliteRunner"],
        database=str(DB_PATH),
        db_path=str(DB_PATH),
        path=str(DB_PATH),
        connection_string=f"sqlite:///{DB_PATH}",
    )

    tool_registry = imports["ToolRegistry"]()

    run_sql_tool = _build_with_supported_kwargs(imports["RunSqlTool"], sql_runner=runner, runner=runner)
    visualize_tool = _build_with_supported_kwargs(
        imports["VisualizeDataTool"], sql_runner=runner, runner=runner
    )
    save_question_tool = _build_with_supported_kwargs(
        imports["SaveQuestionToolArgsTool"], memory=memory, agent_memory=memory
    )
    search_saved_tool = _build_with_supported_kwargs(
        imports["SearchSavedCorrectToolUsesTool"], memory=memory, agent_memory=memory
    )

    for tool in (run_sql_tool, visualize_tool, save_question_tool, search_saved_tool):
        _register_tool(tool_registry, tool)

    UserResolver = imports["UserResolver"]
    User = imports["User"]
    RequestContext = imports["RequestContext"]

    class DefaultUserResolver(UserResolver):
        def resolve_user(self, request_context: Any | None = None) -> Any:
            return _build_with_supported_kwargs(User, id="default-user", email="default@local.test")

        def resolve_request_context(self, *args: Any, **kwargs: Any) -> Any:
            return _build_with_supported_kwargs(
                RequestContext,
                user=self.resolve_user(),
                metadata={},
            )

    config = _build_with_supported_kwargs(
        imports["AgentConfig"],
        name="clinic-nl2sql-agent",
        system_prompt=DEFAULT_SYSTEM_PROMPT,
        instructions=DEFAULT_SYSTEM_PROMPT,
    )

    agent = _build_with_supported_kwargs(
        imports["Agent"],
        config=config,
        llm_service=llm_service,
        tool_registry=tool_registry,
        memory=memory,
        user_resolver=DefaultUserResolver(),
    )

    return VannaComponents(
        agent=agent,
        memory=memory,
        tool_registry=tool_registry,
        runner=runner,
        llm_service=llm_service,
        memory_examples=examples,
    )


def seed_demo_memory(memory: Any, examples: list[dict[str, str]]) -> int:
    seeded = 0
    for example in examples:
        saved = (
            _call_optional(memory, ["save_question_sql"], example["question"], example["sql"])
            or _call_optional(memory, ["add_question_sql"], example["question"], example["sql"])
            or _call_optional(memory, ["add"], example)
            or _call_optional(memory, ["save"], example)
        )
        if saved is not None or hasattr(memory, "__dict__"):
            seeded += 1
    if hasattr(memory, "seed_examples"):
        memory.seed_examples = examples
    return seeded


class NL2SQLService:
    def __init__(self, components: VannaComponents):
        load_dotenv()
        self.components = components
        self.seed_examples = components.memory_examples
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        self.gemini_client = _build_gemini_client(api_key) if api_key else None

    def memory_count(self) -> int:
        return len(self.seed_examples)

    def generate_sql(self, question: str) -> str:
        matched_sql = self._find_exact_match(question)
        if matched_sql:
            return matched_sql

        for generator in (self._generate_with_vanna_agent, self._generate_with_gemini):
            sql = generator(question)
            if sql:
                return clean_sql(sql)

        raise SQLGenerationError("Unable to generate SQL for the supplied question.")

    def _find_exact_match(self, question: str) -> str | None:
        normalized = normalize_question(question)
        for example in self.seed_examples:
            if normalize_question(example["question"]) == normalized:
                return example["sql"]
        best_match_sql = None
        best_score = 0.0
        for example in self.seed_examples:
            score = SequenceMatcher(
                None,
                normalized,
                normalize_question(example["question"]),
            ).ratio()
            if score > best_score:
                best_score = score
                best_match_sql = example["sql"]
        if best_score >= 0.72:
            return best_match_sql
        return None

    def _generate_with_vanna_agent(self, question: str) -> str | None:
        agent = self.components.agent
        if agent is None:
            return None

        candidate_payloads = [
            {"message": question},
            {"question": question},
            {"input": question},
        ]

        for method_name in ("send_message", "chat", "run", "invoke"):
            method = getattr(agent, method_name, None)
            if not callable(method):
                continue
            for payload in candidate_payloads:
                try:
                    response = method(**payload)
                except TypeError:
                    try:
                        response = method(question)
                    except Exception:
                        continue
                except Exception:
                    continue
                sql = extract_sql_from_response(response)
                if sql:
                    return sql
        return None

    def _generate_with_gemini(self, question: str) -> str | None:
        if self.gemini_client is None:
            return None

        prompt = build_sql_prompt(question, self.seed_examples)
        try:
            response = self.gemini_client.models.generate_content(
                model=self.gemini_model,
                contents=prompt,
            )
        except Exception as exc:
            raise SQLGenerationError(f"Gemini request failed: {exc}") from exc

        text = getattr(response, "text", None)
        if not text and getattr(response, "candidates", None):
            parts = []
            for candidate in response.candidates:
                content = getattr(candidate, "content", None)
                for part in getattr(content, "parts", []) or []:
                    value = getattr(part, "text", None)
                    if value:
                        parts.append(value)
            text = "\n".join(parts)
        return clean_sql(text) if text else None


def build_sql_prompt(question: str, examples: list[dict[str, str]]) -> str:
    rendered_examples = "\n\n".join(
        f"Question: {example['question']}\nSQL: {example['sql']}" for example in examples[:15]
    )
    return (
        f"{DEFAULT_SYSTEM_PROMPT}\n\n"
        f"{SCHEMA_DESCRIPTION}\n\n"
        f"Examples:\n{rendered_examples}\n\n"
        f"Question: {question}\n"
        "SQL:"
    )


def normalize_question(question: str) -> str:
    normalized = question.strip().lower()
    normalized = re.sub(r"[^a-z0-9\s]", "", normalized)
    return re.sub(r"\s+", " ", normalized)


def extract_sql_from_response(response: Any) -> str | None:
    if response is None:
        return None
    if isinstance(response, str):
        return clean_sql(response)
    if isinstance(response, dict):
        for key in ("sql", "sql_query", "query", "text", "message"):
            value = response.get(key)
            if isinstance(value, str):
                sql = clean_sql(value)
                if sql:
                    return sql
        for value in response.values():
            sql = extract_sql_from_response(value)
            if sql:
                return sql
    if isinstance(response, list):
        for item in response:
            sql = extract_sql_from_response(item)
            if sql:
                return sql
    if hasattr(response, "__dict__"):
        return extract_sql_from_response(vars(response))
    return None


def clean_sql(raw_text: str | None) -> str | None:
    if not raw_text:
        return None
    text = raw_text.strip()
    if "```" in text:
        matches = re.findall(r"```(?:sql)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
        if matches:
            text = matches[0].strip()
    match = re.search(r"(?is)\bselect\b.+", text)
    if not match:
        return None
    sql = match.group(0).strip()
    sql = sql.split(";")[0].strip()
    return sql


def validate_sql(sql: str) -> str:
    normalized = sql.strip()
    lowered = normalized.lower()
    if not lowered.startswith("select"):
        raise ValidationError("Only SELECT queries are allowed.")
    blocked_patterns = [
        " insert ",
        " update ",
        " delete ",
        " drop ",
        " alter ",
        " exec ",
        " execute ",
        " attach ",
        " detach ",
        " pragma ",
        " grant ",
        " revoke ",
        " shutdown ",
        " sqlite_master",
        " xp_",
        " sp_",
    ]
    padded = f" {lowered} "
    for pattern in blocked_patterns:
        if pattern in padded:
            raise ValidationError(f"Unsafe SQL detected due to blocked token: {pattern.strip()}")
    if ";" in normalized:
        raise ValidationError("Multiple SQL statements are not allowed.")
    return normalized


def execute_select(sql: str) -> tuple[list[str], list[list[Any]]]:
    connection = sqlite3.connect(DB_PATH)
    try:
        cursor = connection.execute(sql)
        columns = [column[0] for column in cursor.description or []]
        rows = [list(row) for row in cursor.fetchall()]
        return columns, rows
    finally:
        connection.close()


def get_nl2sql_service() -> NL2SQLService:
    return NL2SQLService(build_vanna_components())
