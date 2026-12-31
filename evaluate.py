import time
from itertools import permutations
import duckdb
import pandas as pd
from src.data_loader import load_and_clean, build_schema
from src.engine import run_query


def clean(col, is_month):
    """Put one column into a comparable form."""
    if is_month:  # treat 1, '2017-01' and 2017-01-01 as the same month
        if pd.api.types.is_datetime64_any_dtype(col):
            col = col.dt.month
        elif not pd.api.types.is_numeric_dtype(col):
            col = col.str[5:7].astype(int)
    if pd.api.types.is_numeric_dtype(col):
        return [None if pd.isna(v) else round(float(v), 2) for v in col]
    return [None if pd.isna(v) else str(v) for v in col]


def value_match(res, gold):
    """True if the reference columns appear in the result, ignoring extra columns and row order."""
    if len(res) != len(gold) or res.shape[1] < gold.shape[1]:
        return False
    months = [name == "month" for name in gold.columns]
    want = sorted(map(repr, zip(*[clean(gold[c], m) for c, m in zip(gold.columns, months)])))
    for picked in permutations(range(res.shape[1]), gold.shape[1]):
        try:
            got = [clean(res.iloc[:, i], m) for i, m in zip(picked, months)]
        except (ValueError, AttributeError):
            continue
        if sorted(map(repr, zip(*got))) == want:
            return True
    return False


def run_with_retry(question, schema, con, cols, tries=4):
    """Wait and try again when Gemini is busy (503) or rate limited (429)."""
    for attempt in range(tries):
        try:
            return run_query(question, schema, con, cols)
        except Exception as e:
            busy = str(e).startswith(("429", "503"))
            if not busy or attempt == tries - 1:
                raise
            time.sleep(30 * (attempt + 1))


def main():
    df = load_and_clean("data/sample_sales.csv")
    con = duckdb.connect(config={"enable_external_access": False})
    con.register("data", df)
    schema, cols = build_schema(df), df.columns.tolist()

    tests = pd.read_csv("tests/eval_questions.csv")
    rows = []
    for _, t in tests.iterrows():
        try:
            sql, res, _ = run_with_retry(t.question, schema, con, cols)
            gold = con.execute(t.gold_sql).df()
            strict = res.round(2).values.tolist() == gold.round(2).values.tolist()
            rows.append((t.question, "ran", strict, value_match(res, gold), sql))
        except Exception as e:
            rows.append((t.question, "error", False, False, str(e)))
        time.sleep(5)   # stay inside free-tier rate limits

    out = pd.DataFrame(rows, columns=["question", "status", "correct", "value_match", "sql_or_error"])
    out.to_csv("tests/eval_results.csv", index=False)
    print(f"Execution success: {(out.status == 'ran').mean():.0%}")
    print(f"Strict accuracy:   {out.correct.mean():.0%}")
    print(f"Value match:       {out.value_match.mean():.0%}")


if __name__ == "__main__":
    main()
