import re
import duckdb

BANNED = ["insert", "update", "delete", "drop", "alter", "create", "attach",
          "copy", "pragma", "export", "install", "load", "truncate"]


# quoted text, quoted names and comments, matched in the order they appear
QUOTED = re.compile(r"""('(?:[^']|'')*')|("(?:[^"]|"")*")|--[^\n]*|/\*.*?\*/""", re.DOTALL)


def _without_text(sql):
    """Blank out quoted values and comments so words inside them aren't treated as commands."""
    return QUOTED.sub(lambda m: "''" if m.group(1) else (m.group(2) or " "), sql)


def validate_sql(sql, columns):
    s = sql.strip().rstrip(";").strip()
    low = _without_text(s).lower()

    if ";" in low:
        raise ValueError("Only one SQL statement is allowed.")
    if not (low.startswith("select") or low.startswith("with")):
        raise ValueError("Only SELECT queries are allowed.")
    for word in BANNED:
        if re.search(rf"\b{word}\b", low):
            raise ValueError(f"Blocked keyword found: {word}")
    if re.search(r"\bread_\w+|\bglob\b", low):
        raise ValueError("File access functions are blocked.")
    if not re.search(r"\bfrom\s+data\b", low):
        raise ValueError("Query must read from the table 'data'.")
    # let DuckDB's own parser confirm this is exactly one SELECT
    statements = duckdb.extract_statements(s)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only one SELECT statement is allowed.")
    if "limit" not in low:
        s += "\nLIMIT 1000"
    return s
