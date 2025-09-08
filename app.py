import streamlit as st
import sqlite3
import pandas as pd
import google.generativeai as genai
import os
from dotenv import load_dotenv

# ---------------- Gemini Config ----------------
# Load variables from .env if present (non-fatal if missing or invalid encoding)
try:
    load_dotenv(override=False, encoding="utf-8")
except Exception:
    # Ignore decode/parsing errors; we'll rely on env/secrets instead
    pass

# Prefer environment variable first
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or ""

# Try to read from Streamlit secrets if env not set and secrets are available
if not GEMINI_API_KEY:
    try:
        # Accessing st.secrets can raise when no secrets file is present
        secret_key = st.secrets["GEMINI_API_KEY"]
        GEMINI_API_KEY = secret_key
    except Exception:
        secret_key = ""

if not GEMINI_API_KEY:
    st.warning("GEMINI_API_KEY not set. Add it to .env, your environment, or Streamlit secrets.")
else:
    genai.configure(api_key=GEMINI_API_KEY)

# ---------------- Helpers ----------------
def create_db_from_csv(uploaded_file, db_name="uploaded_db.db", table_name="uploaded_table"):
    """Reads uploaded CSV, creates SQLite DB, and returns path + table name + columns"""
    df = pd.read_csv(uploaded_file)
    conn = sqlite3.connect(db_name)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()
    return db_name, table_name, list(df.columns)

def get_table_and_columns(db_path: str, table_hint="Naresh_it_employee1"):
    """Get table name and columns from DB"""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    tables = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()]
    table_name = table_hint if table_hint in tables else (tables[0] if tables else None)
    columns = []
    if table_name:
        columns = [r[1] for r in cur.execute(f"PRAGMA table_info({table_name})").fetchall()]
    conn.close()
    return table_name, columns

def clean_sql_output(text: str):
    """Cleans model output to keep only SQL"""
    if not text:
        return ""
    cleaned = text.strip()
    cleaned = cleaned.replace("```sql", "").replace("```", "").replace("sqlite>", "").strip()
    if ";" in cleaned:
        cleaned = cleaned.split(";")[0]
    return cleaned

def get_gemini_sql(question, prompt):
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content([prompt[0], question])
    sql_query = clean_sql_output(response.text)
    return sql_query

def explain_sql_query(query):
    explain_prompt = f"Explain this SQL query step-by-step in simple terms:\n{query}"
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(explain_prompt)
    return response.text.strip()

def read_sql_query(sql, db):
    try:
        conn = sqlite3.connect(db)
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        col_names = [desc[0] for desc in cur.description]
        conn.close()
        return rows, col_names
    except sqlite3.Error as e:
        return [("SQL Error", str(e))], ["Error"]

# ---------------- Streamlit UI ----------------
st.set_page_config(page_title="LLM SQL Assistant", layout="wide")
st.title("📊 Gemini SQL Assistant")
st.write("Ask questions in English. Query your **sample employees DB** or upload your own CSV!")

# Default DB
db_path = "Naresh_it_employee1.db"
current_table, current_columns = get_table_and_columns(db_path)

# Upload CSV
uploaded_file = st.file_uploader("Upload a CSV to use your own data", type=["csv"])
if uploaded_file:
    db_path, current_table, current_columns = create_db_from_csv(uploaded_file)

columns_str = ", ".join(current_columns) if current_columns else "(no columns found)"

prompt = [f"""
You are an expert SQLite assistant. Return ONLY a valid SQL statement. 
No prose, no markdown, no backticks, no semicolons.

Database: {db_path}
Table: {current_table}
Columns: {columns_str}
"""]

# ---------------- User Input ----------------
question = st.text_input("Enter your question:")

with st.expander("💡 Try These Examples"):
    st.markdown("""
    - List all employees  
    - Show all employees in the IT department  
    - Who earns more than 70,000?  
    - Count the total number of employees  
    - Provide the average salary of all employees  
    - List employees hired after 2021-01-01  
    - Show the highest paid employee  
    - Group employees by department and show average salary  
    - How many employees work in the HR department?  
    - Find employees with the role 'Data Analyst'  
    """)

# ---------------- Run ----------------
if st.button("Run"):
    if question.strip() == "":
        st.warning("Please enter a question.")
    elif not GEMINI_API_KEY:
        st.error("GEMINI_API_KEY missing. Set it in .env, env, or Streamlit secrets and refresh.")
    else:
        sql_query = get_gemini_sql(question, prompt)
        st.subheader("🔎 Generated SQL Query:")
        st.code(sql_query, language="sql")

        result, columns = read_sql_query(sql_query, db_path)

        if result and "SQL Error" in result[0]:
            st.error(f"Error: {result[0][1]}")
        else:
            st.subheader("📋 Query Result:")
            df = pd.DataFrame(result, columns=columns)
            st.dataframe(df, use_container_width=True)

            with st.expander("🤖 Gemini Explains the SQL"):
                explanation = explain_sql_query(sql_query)
                st.write(explanation)
