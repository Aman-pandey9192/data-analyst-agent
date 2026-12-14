# AI Data Analyst Agent

Upload a CSV, ask questions in plain English, clean the data, generate dashboards and download a PDF report.

![Dashboard](screenshots/dashboard.png)

## Features
- Plain-English questions turned into read-only SQL, shown with every answer
- Retries failed queries using the error message
- Automatic charts and follow-up questions
- Data cleaning with approval and undo
- Dashboards generated from a description
- Downloadable PDF report
- General chat for advice on the data

## Screenshots
### Chat
![Chat](screenshots/chat.png)

### Data cleaning
![Cleaning](screenshots/cleaning.png)

### PDF report
![Report](screenshots/report.png)

## Tech stack
Python, Streamlit, DuckDB, pandas, Gemini API, ReportLab

## Accuracy
Tested with `gemini-3.5-flash-lite` on a 510-row synthetic dataset:
- Practice set: 8/10, then 10/10 after improving the prompt
- 20 unseen questions: 20/20

## Run locally
```
pip install -r requirements.txt
```
Create a `.env` file:
```
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-3.5-flash-lite
```
Then:
```
streamlit run app.py
```

## Limitations
- One CSV at a time
- Tested on one synthetic dataset
- Column values and results are sent to Google Gemini, so don't upload private data