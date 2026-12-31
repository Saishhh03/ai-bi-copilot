import time
import duckdb
import pandas as pd
from src.data_loader import load_and_clean, build_schema
from src.engine import run_query

df = load_and_clean("data/sample_sales.csv")
con = duckdb.connect(config={"enable_external_access": False})
con.register("data", df)
schema, cols = build_schema(df), df.columns.tolist()

tests = pd.read_csv("tests/eval_questions.csv")
rows = []
for _, t in tests.iterrows():
    try:
        sql, res, _ = run_query(t.question, schema, con, cols)
        gold = con.execute(t.gold_sql).df()
        correct = res.round(2).values.tolist() == gold.round(2).values.tolist()
        rows.append((t.question, "ran", correct, sql))
    except Exception as e:
        rows.append((t.question, "error", False, str(e)))
    time.sleep(2)   # stay inside free-tier rate limits

out = pd.DataFrame(rows, columns=["question", "status", "correct", "sql_or_error"])
out.to_csv("tests/eval_results.csv", index=False)
print(f"Execution success: {(out.status == 'ran').mean():.0%}")
print(f"Result accuracy:   {out.correct.mean():.0%}")