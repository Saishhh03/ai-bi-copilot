from src.llm import generate_sql
from src.validator import validate_sql


def run_query(question, schema, con, columns, retries=1):
    out = generate_sql(question, schema)
    if not out.get("sql"):
        raise ValueError(out.get("reason", "This question can't be answered from the data."))
    sql = out["sql"]

    for attempt in range(retries + 1):
        try:
            safe_sql = validate_sql(sql, columns)
            result = con.execute(safe_sql).df()
            return safe_sql, result, out.get("explanation", "")
        except Exception as e:
            if attempt == retries:
                raise
            out = generate_sql(
                f"{question}\n\nYour previous SQL failed.\nSQL: {sql}\nError: {e}\nReturn a corrected query.",
                schema,
            )
            sql = out.get("sql") or sql