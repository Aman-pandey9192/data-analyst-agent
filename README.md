# AI Data Analyst Agent

Upload a CSV and ask questions in plain English. Built with Python, Streamlit, DuckDB and Gemini.

- Generates and shows read-only SQL, with retries on errors
- Automatic charts and follow-up questions
- Accuracy on a 510-row synthetic dataset (gemini-3.5-flash-lite):
  20/20 on unseen questions

## Run
pip install -r requirements.txt

Create a .env file with GEMINI_API_KEY and GEMINI_MODEL, then:

streamlit run app.py