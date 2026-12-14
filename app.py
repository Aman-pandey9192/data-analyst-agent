import pandas as pd
import streamlit as st

from dashboard import dashboard_panel
from cleaning import cleaning_panel
from agent import answer
from data import profile, read_csv, to_duckdb
from report import report_panel

st.set_page_config(page_title="AI Data Analyst", layout="wide")
st.title("AI Data Analyst")
st.caption("Don't upload private data. Column values and results are sent to Google Gemini.")


file = st.file_uploader("Upload a CSV file", type="csv")
if not file:
    st.info("Upload a CSV to see its summary and chat with it.")
    a, b, c = st.columns(3)
    a.markdown("**1. Upload**\n\nAdd any CSV file.")
    b.markdown("**2. Explore**\n\nCheck columns, missing values and duplicates.")
    c.markdown("**3. Ask**\n\nQuery your data or discuss how to improve it.")
    st.stop()

# load once, not on every click
if st.session_state.get("file_id") != file.file_id:
    df = read_csv(file)
    st.session_state.df = df
    st.session_state.con = to_duckdb(df)
    st.session_state.file_id = file.file_id
    st.session_state.chat = []  # new file = new chat

cleaning_panel()
df = st.session_state.df

a, b, c = st.columns(3)
a.metric("Rows", f"{len(df):,}")
b.metric("Columns", len(df.columns))
c.metric("Duplicate rows", f"{df.duplicated().sum():,}")

st.subheader("Columns")
st.dataframe(profile(df), hide_index=True)
st.subheader("Preview")
st.dataframe(df.head(20))

dashboard_panel()
st.subheader("Chat with your data")


def draw_chart(result):
    """Chart results shaped like: label column + number column."""
    if result is None or len(result.columns) != 2 or not 2 <= len(result) <= 100:
        return
    x, y = result.columns
    if not pd.api.types.is_numeric_dtype(result[y]):
        return
    data = result.set_axis(["label", "value"], axis=1)
    over_time = any(word in x.lower() for word in ("date", "month", "year"))
    chart = st.line_chart if over_time else st.bar_chart
    chart(data, x="label", y="value", x_label=x, y_label=y)


def show(item):
    with st.chat_message("user"):
        st.write(item["question"])
    with st.chat_message("assistant"):
        if item["error"]:
            st.error(item["error"])
        elif item["message"]:
            st.markdown(item["message"])
            st.caption("AI answer, not calculated from your data")
        else:
            st.dataframe(item["result"], hide_index=True)
            draw_chart(item["result"])
        if item["sql"]:
            st.code(item["sql"], language="sql")


def remember(item):
    """Short text of one exchange, sent back to the LLM for follow-ups."""
    reply = item["message"] or item["sql"]
    if item["result"] is not None:
        reply += "\nResult (first rows):\n" + item["result"].head(10).to_string(index=False)
    return f"User: {item['question']}\nAssistant: {reply}"


for item in st.session_state.chat:
    show(item)

question = st.chat_input("Ask a question or discuss your data")
if question:
    history = "\n\n".join(remember(i) for i in st.session_state.chat[-3:])
    with st.spinner("Thinking..."):
        item = answer(st.session_state.con, question, history)
    item["question"] = question
    st.session_state.chat.append(item)
    show(item)

report_panel()