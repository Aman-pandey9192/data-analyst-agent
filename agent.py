import re

import duckdb

from llm import ask


def data_facts(con):
    """Real numbers about the data, so advice is not guesswork."""
    total = con.execute("SELECT COUNT(*) FROM data").fetchone()[0]
    unique = con.execute("SELECT COUNT(*) FROM (SELECT DISTINCT * FROM data)").fetchone()[0]
    lines = [f"Rows: {total}, duplicate rows: {total - unique}"]
    for name, kind, *_ in con.execute("DESCRIBE data").fetchall():
        col = '"' + name.replace('"', '""') + '"'
        missing, distinct = con.execute(
            f"SELECT COUNT(*) - COUNT({col}), COUNT(DISTINCT {col}) FROM data").fetchone()
        line = f"- {name} ({kind}): {missing} missing, {distinct} unique"
        if kind == "VARCHAR" and distinct <= 20:
            values = con.execute(f"SELECT DISTINCT {col} FROM data").fetchall()
            line += f", values: {[v[0] for v in values]}"
        lines.append(line)
    return "\n".join(lines)


def build_prompt(facts, sample, question, history, error):
    return f"""You are a data analyst assistant. The user's data is a DuckDB table called data.
{facts}
Sample rows:
{sample}
Recent conversation:
{history}
Last error to fix: {error}
User: {question}

Choose ONE way to reply:
1. If the answer needs numbers or rows from the table: reply with one SELECT query only.
   DuckDB has no INITCAP function, so do not use it.
   Text may have inconsistent case or spaces. When grouping or filtering
   text columns, use LOWER(TRIM(column)).
2. For everything else (discussing the data, suggesting improvements, general
   knowledge, coding, writing, casual chat): reply starting with CHAT: then answer
   helpfully, as briefly or as fully as the request needs.
Never invent figures about the user's data. Only use those shown above;
for any other figure, write a query."""


def is_safe(sql):
    statements = duckdb.extract_statements(sql)
    return len(statements) == 1 and statements[0].type == duckdb.StatementType.SELECT


def answer(con, question, history):
    reply_data = {"sql": "", "result": None, "message": "", "error": ""}
    error = "none"
    facts = data_facts(con)
    sample = con.execute("SELECT * FROM data LIMIT 3").df().to_string(index=False)
    for _ in range(3):  # first try + 2 retries
        try:
            reply = ask(build_prompt(facts, sample, question, history, error)).strip()
            if not re.match(r"(```sql\s*)?(select|with)\b", reply, re.IGNORECASE):
                reply_data["message"] = reply.removeprefix("CHAT:").strip()
                return reply_data
            sql = reply.replace("```sql", "").replace("```", "").strip()
            reply_data["sql"] = sql
            if not is_safe(sql):
                raise ValueError("Only a single SELECT query is allowed")
            if not re.search(r'\b(from|join)\s+"?data\b', sql, re.IGNORECASE):
                raise ValueError("The query must read from the data table")
            reply_data["result"] = con.execute(sql).df().head(1000)
            return reply_data
        except Exception as e:
            error = f"{reply_data['sql']}\n{e}"
            if "RESOURCE_EXHAUSTED" in str(e):
                error = "Gemini free limit reached. Try later or change the model in .env."
                break
    reply_data["error"] = error
    return reply_data