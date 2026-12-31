# ai-bi-copilot
# AI-Powered BI & Analytics Copilot

> Upload a dataset, ask questions in plain English, and get the generated SQL, a result table, a chart and a written business insight.

**Live demo:** https://ai-bi-copilot-saishree.streamlit.app
**Author:** Saishree Chinthakindi · [LinkedIn](https://www.linkedin.com/in/saishree-ch) · [GitHub](https://github.com/Saishhh03)

![App screenshot](docs/images/app-overview.png)

---

## Table of contents

1. [Problem statement](#1-problem-statement)
2. [Features](#2-features)
3. [Architecture](#3-architecture)
4. [Tech stack](#4-tech-stack)
5. [Project structure](#5-project-structure)
6. [How it works](#6-how-it-works)
7. [Safety and validation](#7-safety-and-validation)
8. [Evaluation](#8-evaluation)
9. [Run locally](#9-run-locally)
10. [Deployment](#10-deployment)
11. [Limitations](#11-limitations)
12. [Future work](#12-future-work)

---

## 1. Problem statement

Business users often have questions their data can answer ("Which region had the lowest sales?") but cannot write SQL, so they wait for an analyst. Analysts, in turn, spend time on repetitive, simple queries.

This project lets a non-technical user upload a CSV or Excel file and ask questions in natural language. The app converts each question into **validated SQL**, runs it, and returns the **result, a chart and a plain-English insight**, in seconds. The generated SQL is always shown, so the user (or an analyst) can check how the answer was produced.

**Target user:** a business user or junior analyst working with a single tabular dataset.

---

## 2. Features

| Feature | Description |
|---|---|
| File upload | CSV and Excel (`.csv`, `.xlsx`), plus a built-in sample dataset |
| Automatic cleaning | Standardises column names to `snake_case`, removes duplicate rows, parses date columns (including DD/MM/YYYY) |
| Data profile | Row/column counts, data types, null percentages, unique-value counts, data preview |
| Natural language to SQL | Gemini generates a DuckDB SQL query from the question, using the dataset schema |
| SQL transparency | The generated SQL and a one-line explanation are displayed for every answer |
| SQL safety validation | Rule-based checks block anything other than a single read-only `SELECT` |
| Self-correction | If a query fails, the error is sent back to the model once to produce a corrected query |
| Auto-visualisation | Picks a line, bar or scatter chart (or a metric card) from the shape of the result |
| AI insights | Headline answer, key observations with numbers, and a suggested follow-up question |
| Query history | Recent questions shown in the sidebar |
| Export | Download any result as CSV |
| Evaluation harness | 25-question benchmark with hand-written reference SQL, scored on strict match and value match |

### Screenshots

**Data profile.** Row and column counts, data types, null percentages and a data preview.

![Data profile tab](docs/images/data-profile.png)

![Data preview](docs/images/data-profile-preview.png)

**Example 1: Which region had the highest sales?**

![Example 1](docs/images/example1-overview.png)

**Example 2: What are the top three products sold by volume?** The app shows the generated SQL, the result table, an automatic chart and a written insight.

![Example 2: overview](docs/images/example2-overview.png)

![Example 2: result table](docs/images/example2-results.png)

![Example 2: chart](docs/images/example2-chart.png)

![Example 2: insights](docs/images/example2-insights.png)
---

## 3. Architecture

```mermaid
flowchart TD
    A["User uploads CSV / Excel"] --> B["Clean and profile with pandas"]
    B --> C[("DuckDB in-memory table: data")]
    B --> D["Build schema text: columns, types, sample values"]
    Q["User asks a question"] --> E["Prompt: schema + rules + question"]
    D --> E
    E --> F["Gemini API generates SQL as JSON"]
    F --> G{"Rule-based SQL validator"}
    G -- "unsafe or invalid" --> H["Reject or retry once with error message"]
    H --> F
    G -- "safe" --> I["Execute in DuckDB"]
    C --> I
    I --> J["Result DataFrame"]
    J --> K["Plotly auto-chart"]
    J --> L["Gemini writes insight from result"]
    K --> M["Streamlit UI"]
    L --> M
    J --> M
```

Key design choice: the AI never touches the full dataset. It only receives the **schema, a few sample values per column and the first 50 rows of a query result**, which keeps prompts small and reduces the chance of invented numbers.

---

## 4. Tech stack

| Component | Technology | Role |
|---|---|---|
| Data processing | Python, Pandas, NumPy | Load, clean and profile data |
| Database | DuckDB | In-memory SQL engine that queries the DataFrame directly |
| Querying | SQL (DuckDB dialect) | AI-generated, validated, then executed |
| AI integration | Google Gemini API (`google-genai`) | Question → SQL, and result → insight |
| Application | Streamlit | Web interface |
| Visualisation | Plotly Express | Interactive charts |
| Validation | Python rule-based checks (`re`) | Blocks unsafe SQL before execution |
| Hosting | Streamlit Community Cloud | Free public deployment |
| Version control | Git and GitHub | Source control |

**Python version:** 3.12

---

## 5. Project structure

```
ai-bi-copilot/
├── app.py                  # Streamlit UI: upload, profile, ask, results
├── evaluate.py             # Runs the benchmark and scores the model
├── requirements.txt        # Python dependencies
├── src/
│   ├── __init__.py
│   ├── data_loader.py      # Load, clean, profile, build schema text
│   ├── llm.py              # Gemini calls: SQL generation and insights
│   ├── validator.py        # Rule-based SQL safety checks
│   ├── engine.py           # Orchestrates generate → validate → execute → retry
│   └── charts.py           # Chooses and builds the chart
├── data/
│   └── sample_sales.csv    # Sample dataset (Superstore)
├── tests/
│   ├── eval_questions.csv  # 25 questions with reference SQL
│   └── eval_results.csv    # Output of the latest evaluation run
├── docs/
│   └── images/             # Screenshots and diagrams used in this README
└── .streamlit/
    └── secrets.toml        # API key (local only, never committed)
```

---

## 6. How it works

1. **Upload and clean.** `data_loader.py` reads the file, converts column names to `snake_case` (for example `Order Date` becomes `order_date`), drops duplicate rows, and converts columns with `date` as a word in the name (such as `order_date`) to datetime. It reads them as DD/MM/YYYY, DD-MM-YYYY or in pandas' default format, whichever parses the most values.
2. **Register in DuckDB.** The DataFrame is exposed to DuckDB as a table called `data`.
3. **Build the schema.** For every column, the app records its name, type and up to three example values. Example values matter: they tell the model that `region` contains `West` and not `W`.
4. **Generate SQL.** `llm.py` sends the schema, rules and question to Gemini and requests a JSON response of the form `{"sql": "...", "explanation": "..."}` at temperature 0 for consistent output. If the question cannot be answered from the available columns, the model returns `null` with a reason, which is shown to the user instead of a guessed answer.
5. **Validate.** `validator.py` checks the SQL against the safety rules in the next section.
6. **Execute and retry.** `engine.py` runs the query in DuckDB. On failure, it sends the failed SQL and error message back to the model once and tries the corrected query.
7. **Visualise.** `charts.py` selects the chart type from the result:

   | Result shape | Output |
   |---|---|
   | One row, one value | Metric card |
   | Date, year or month column + number | Line chart |
   | Category + number | Bar chart |
   | Two numeric columns | Scatter plot |
   | Anything else | Table only |

8. **Explain.** Gemini receives the question and the first 50 rows of the result and writes a headline answer, 2 to 3 observations with numbers and a follow-up question. The prompt instructs it to use only the numbers shown and not to guess causes.

---

## 7. Safety and validation

AI-generated SQL is treated as untrusted input. Before any query runs, `validate_sql` enforces the rules below. Keyword checks ignore text inside quotes and comments, and DuckDB's parser confirms the query is a single `SELECT`.

| Rule | Purpose |
|---|---|
| Only one statement (no `;` inside) | Prevents chained commands |
| Must start with `SELECT` or `WITH` | Read-only queries only |
| Blocked keywords: `insert`, `update`, `delete`, `drop`, `alter`, `create`, `attach`, `copy`, `pragma`, `export`, `install`, `load`, `truncate` | Prevents data changes and system commands |
| Blocks `read_*` functions and `glob` | Prevents reading files from the server |
| Must read from the table `data` | Requires queries to use the uploaded dataset |
| Adds `LIMIT 1000` if no limit is present | Prevents huge result sets |

Other protections:
- DuckDB runs with `enable_external_access` set to `False`, so generated SQL cannot read files or reach the network, even if it passes the keyword rules.
- The model is told to use **only listed columns** and to return `null` when a question cannot be answered, so unanswerable questions produce an explanation rather than made-up results.
- The API key is stored in Streamlit secrets and never appears in the repository (`.streamlit/secrets.toml` is in `.gitignore`).
- DuckDB runs in memory against a copy of the uploaded data, so the original file is never modified.

---

## 8. Evaluation

To measure reliability instead of assuming it, the project includes a benchmark of **25 business questions** with hand-written reference SQL (`tests/eval_questions.csv`), covering four difficulty levels:

| Level | Examples |
|---|---|
| Easy | Totals, distinct counts, single `GROUP BY` |
| Medium | Top N, date extraction, ratios, `HAVING` |
| Hard | Window functions, CTEs, subqueries, `CASE WHEN`, date arithmetic |

**Method** (`python evaluate.py`): for each question, the app generates SQL, executes it, then runs the reference SQL and compares the two result tables after rounding to 2 decimals. Three metrics are reported:

- **Execution success:** the generated query ran without error.
- **Strict accuracy:** identical values, row order and column order.
- **Value match:** the reference values are present, allowing extra columns, any row order and different month formats. It does not check ranking order.

### Results

| Run | Execution success | Strict accuracy | Correct values |
|---|---|---|---|
| v1: original prompt | 100% (25/25) | 72% (18/25) | 24/25 (manual review) |
| v2: added order-counting rule | 100% (25/25) | 80% (20/25) | 25/25 (automated value match) |

The latest run is saved to `tests/eval_results.csv`.

### Failure analysis

v1 had one wrong answer: the share of Standard Class orders divided order lines by unique orders and returned 119.04% (correct: 59.83%). A prompt rule about counting orders fixed it.

The remaining strict misses in v2 were presentation differences: extra columns (4) and month format (1).

These are single runs on 25 questions, and model output varies between runs. The rule was added after seeing a benchmark failure, so this is not an independent test.

**A lesson on data checks:** an early version read DD/MM/YYYY dates as month first. The benchmark did not catch it, because the reference SQL ran on the same wrongly parsed data.

---

## 9. Run locally

**Prerequisites:** Python 3.12, a free [Gemini API key](https://aistudio.google.com), and Git.

```bash
# 1. Clone the repository
git clone https://github.com/Saishhh03/ai-bi-copilot.git
cd ai-bi-copilot

# 2. Create and activate a virtual environment
python3.12 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
mkdir -p .streamlit
echo 'GEMINI_API_KEY = "paste-your-key-here"' > .streamlit/secrets.toml

# 5. Start the app
streamlit run app.py
```

The app opens at `http://localhost:8501`. Tick **Use sample data** in the sidebar and try:

- *What are the total sales by region?*
- *Which 5 products had the highest total sales?*
- *What is the year-over-year sales growth percentage?*

**Run the evaluation**

```bash
python evaluate.py
```

**Configuration:** the Gemini model name is set by `MODEL` in `src/llm.py`. Model names are retired over time, so update it to a current model listed in Google AI Studio if you see a "model not found" error.

---

## 10. Deployment

The app is deployed on **Streamlit Community Cloud**:

1. Push the repository to GitHub (make sure `.streamlit/secrets.toml` is not committed).
2. On [share.streamlit.io](https://share.streamlit.io), choose **Create app** and select the repository, branch `main` and main file `app.py`.
3. In **Advanced settings**, select Python 3.12 and paste the secret:
   ```toml
   GEMINI_API_KEY = "your-key"
   ```
4. Click **Deploy**.

---

## 11. Limitations

- **Single table only.** Joins across multiple uploaded files are not supported yet.
- **Ambiguous questions.** Terms like "best" or "recent" depend on business definitions the model may not know.
- **Accuracy is not 100%.** The model can pick a wrong column or aggregation. That is why the SQL is always displayed and why the benchmark exists.
- **Regex-based validation.** The keyword rules are intentionally strict and may occasionally block a harmless query, for example one that uses a blocked word as a column alias. A full SQL parser would be more precise.
- **Rate limits.** The free Gemini tier limits requests per minute and per day, so heavy use may produce temporary errors.
- **Data privacy.** The dataset schema, sample values and up to 50 result rows are sent to the Gemini API. Do not upload confidential or personal data, and check the provider's data terms for the free tier.
- **No conversation memory.** Each question is answered independently, so follow-ups such as "now break that down by month" are not understood.
- **Dataset size.** Files are loaded fully into memory, so very large files may be slow or fail on the free hosting tier.

---

## 12. Future work

- Multi-table support with joins
- Conversational follow-ups with memory
- Replace regex validation with a SQL parser such as `sqlglot`
- Data-quality alerts on upload (duplicates, outliers, suspicious values)
- A user-editable business glossary and data dictionary
- Connect to Postgres or BigQuery instead of uploaded files
- Cache repeated questions to reduce API usage
- Export an auto-generated summary report (PDF or slides)

---

## Author

**Saishree Chinthakindi**
Built as a portfolio project to demonstrate SQL, Python, data profiling, visualisation, evaluation and responsible use of generative AI in analytics.