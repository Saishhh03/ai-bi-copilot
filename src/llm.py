import json
import streamlit as st
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"   # check aistudio.google.com for the current model name

SQL_SYSTEM = """You are a senior data analyst writing DuckDB SQL.
The only table is called: data
Columns:
{schema}

Rules:
- Use ONLY the columns listed. Never invent columns.
- The data has one row per order line. When counting orders, use COUNT(DISTINCT order_id) in both numerator and denominator.
- Write ONE SELECT statement. Never modify data.
- Use clear aliases. Round money and percentages to 2 decimals.
- If the question cannot be answered with this data, return {{"sql": null, "reason": "why"}}.
Return JSON only: {{"sql": "...", "explanation": "one line on the logic"}}"""

INSIGHT_SYSTEM = """You are a business analyst. Given a question and a query result, write:
1) A 2-sentence headline answer.
2) 2-3 bullet observations with numbers.
3) One suggested follow-up question.
Use ONLY numbers shown in the result. Do not guess causes."""


@st.cache_resource
def _client():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


def generate_sql(question, schema):
    resp = _client().models.generate_content(
        model=MODEL,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SQL_SYSTEM.format(schema=schema),
            response_mime_type="application/json",
            temperature=0,
        ),
    )
    return json.loads(resp.text)


def generate_insight(question, result_df):
    resp = _client().models.generate_content(
        model=MODEL,
        contents=f"Question: {question}\n\nResult:\n{result_df.head(50).to_csv(index=False)}",
        config=types.GenerateContentConfig(system_instruction=INSIGHT_SYSTEM, temperature=0.2),
    )
    return resp.text