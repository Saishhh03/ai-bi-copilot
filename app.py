import duckdb
import streamlit as st

from src.data_loader import load_and_clean, profile, build_schema
from src.engine import run_query
from src.llm import generate_insight
from src.charts import auto_chart

st.set_page_config(page_title="AI BI Copilot", page_icon="📊", layout="wide")
st.title("📊 AI-Powered BI & Analytics Copilot")
st.caption("Upload a dataset, ask questions in plain English, get SQL, charts and insights.")

# ---------- Sidebar ----------
file = st.sidebar.file_uploader("Upload CSV or Excel", type=["csv", "xlsx"])
use_sample = st.sidebar.checkbox("Use sample data (Superstore)")

# Clear the old answer when the dataset changes
source = (file.name, file.size) if file else ("sample" if use_sample else None)
if source != st.session_state.get("source"):
    st.session_state["source"] = source
    st.session_state.pop("last", None)
    st.session_state.pop("last_q", None)

df = None
if file:
    df = load_and_clean(file)
elif use_sample:
    df = load_and_clean("data/sample_sales.csv")

if df is None:
    st.info("👈 Upload a file or tick 'Use sample data' to begin.")
    st.stop()

# Block file and network access from AI-generated SQL
con = duckdb.connect(config={"enable_external_access": False})
con.register("data", df)
schema = build_schema(df)
columns = df.columns.tolist()

st.sidebar.subheader("Query history")
for h in st.session_state.get("history", [])[-5:][::-1]:
    st.sidebar.write("•", h)

tab_ask, tab_profile = st.tabs(["💬 Ask", "🔎 Data profile"])

# ---------- Data profile ----------
with tab_profile:
    st.write(f"**{len(df):,} rows × {len(df.columns)} columns**")
    st.dataframe(profile(df))
    st.subheader("Preview")
    st.dataframe(df.head(20))

# ---------- Ask ----------
with tab_ask:
    question = st.text_input("Ask a question about your data",
                             placeholder="e.g. Which 5 products had the highest profit?")

    if question and question != st.session_state.get("last_q"):
        with st.spinner("Thinking..."):
            try:
                sql, result, why = run_query(question, schema, con, columns)
                insight = generate_insight(question, result)
                st.session_state["last"] = dict(sql=sql, result=result, why=why, insight=insight)
                st.session_state.setdefault("history", []).append(question)
            except Exception as e:
                st.session_state["last"] = dict(error=str(e))
            st.session_state["last_q"] = question

    last = st.session_state.get("last")
    if last:
        if "error" in last:
            st.error(f"Sorry, I couldn't answer that: {last['error']}")
        else:
            st.subheader("Generated SQL")
            st.code(last["sql"], language="sql")
            st.caption(last["why"])

            result = last["result"]
            st.subheader("Result")
            if result.shape == (1, 1):
                st.metric(result.columns[0], result.iloc[0, 0])
            else:
                st.dataframe(result)
            fig = auto_chart(result)
            if fig:
                st.plotly_chart(fig)

            st.subheader("Insight")
            st.markdown(last["insight"])
            st.download_button("Download result as CSV", result.to_csv(index=False), "result.csv")