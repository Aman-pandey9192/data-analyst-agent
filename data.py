import duckdb
import pandas as pd


def read_csv(file):
    try:
        return pd.read_csv(file, low_memory=False)
    except UnicodeDecodeError:
        file.seek(0)
        return pd.read_csv(file, low_memory=False, encoding="latin-1")


def to_duckdb(df):
    con = duckdb.connect()
    con.register("upload", df)
    con.execute("CREATE TABLE data AS SELECT * FROM upload")
    con.unregister("upload")
    con.execute("SET enable_external_access = false")  # no file access from SQL
    return con


def profile(df):
    return pd.DataFrame([{
        "column": col,
        "type": str(df[col].dtype),
        "missing": int(df[col].isna().sum()),
        "unique": int(df[col].nunique()),
    } for col in df.columns])