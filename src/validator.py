import re

BANNED = ["insert", "update", "delete", "drop", "alter", "create", "attach",
          "copy", "pragma", "export", "install", "load", "truncate"]


def validate_sql(sql, columns):
    s = sql.strip().rstrip(";").strip()
    low = s.lower()

    if ";" in s:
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
    if "limit" not in low:
        s += " LIMIT 1000"
    return s