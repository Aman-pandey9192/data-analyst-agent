import pandas as pd
import streamlit as st

from data import to_duckdb


def text_columns(df):
    return [c for c in df.columns if pd.api.types.is_string_dtype(df[c].dropna())
            and df[c].notna().any()]


def auto_fix(df):
    """Safe fixes, applied without asking."""
    df, log = df.copy(), []
    for col in text_columns(df):
        stripped = df[col].str.strip()
        changed = int((stripped.notna() & (stripped != df[col])).sum())
        if changed:
            df[col] = stripped
            log.append(f"Trimmed extra spaces in {changed} values of '{col}'")
        values = df[col].dropna()
        # convert only if EVERY value converts cleanly
        if values.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
            dates = pd.to_datetime(df[col], format="%Y-%m-%d", errors="coerce")
            if dates.notna().sum() == len(values):
                df[col] = dates
                log.append(f"Converted '{col}' from text to date")
        elif not values.str.match(r"0\d").any():  # keep codes like 00123
            numbers = pd.to_numeric(df[col].str.replace(",", ""), errors="coerce")
            if numbers.notna().sum() == len(values):
                df[col] = numbers
                log.append(f"Converted '{col}' from text to number")
    return df, log


def find_issues(df):
    """Fixes that can change results, so the user must approve them."""
    issues = {}
    for col in text_columns(df):
        values = df[col].dropna()
        extra = values.nunique() - values.str.lower().nunique()
        if extra:
            issues[("case", col)] = f"Merge {extra} spellings in '{col}' that differ only in capitals"
    duplicates = int(df.duplicated().sum())
    if duplicates:
        issues[("duplicates", "")] = f"Remove {duplicates} exact duplicate rows"
    for col in df.columns:
        missing = int(df[col].isna().sum())
        if not missing:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            issues[("fill", col)] = f"Fill {missing} missing values in '{col}' with the median"
        elif col in text_columns(df):
            issues[("fill", col)] = f"Fill {missing} missing values in '{col}' with 'Unknown'"
    return issues


def apply_fixes(df, chosen):
    df, log = df.copy(), []
    order = {"case": 0, "duplicates": 1, "fill": 2}
    for kind, col in sorted(chosen, key=lambda item: order[item[0]]):
        if kind == "case":
            # use the most common spelling of each value
            counts = df[col].value_counts()
            best = {}
            for value in counts.index:
                best.setdefault(value.lower(), value)
            df[col] = df[col].map(lambda v: best[v.lower()], na_action="ignore")
            log.append(f"Merged capital-letter variants in '{col}'")
        elif kind == "duplicates":
            before = len(df)
            df = df.drop_duplicates()
            log.append(f"Removed {before - len(df)} duplicate rows")
        else:
            missing = int(df[col].isna().sum())
            if pd.api.types.is_numeric_dtype(df[col]):
                value = df[col].median()
                df[col] = df[col].astype(float).fillna(value)
            else:
                value = "Unknown"
                df[col] = df[col].fillna(value)
            log.append(f"Filled {missing} missing values in '{col}' with {value}")
    return df, log


def use(df):
    st.session_state.df = df
    st.session_state.con = to_duckdb(df)


def cleaning_panel():
    state = st.session_state
    if state.get("clean_file") != state.file_id:
        state.base, state.auto_log = auto_fix(state.df)
        state.log = []
        state.clean_file = state.file_id
        use(state.base)

    with st.expander("Clean data", expanded=True):
        for line in state.auto_log:
            st.write("✅ " + line)
        issues = find_issues(state.base)
        chosen = [key for key, label in issues.items()
                  if st.checkbox(label, key=f"{state.file_id}-{key}")]
        left, right = st.columns(2)
        if left.button("Apply selected fixes", disabled=not chosen):
            cleaned, state.log = apply_fixes(state.base, chosen)
            use(cleaned)
        if right.button("Undo my fixes", disabled=not state.log):
            use(state.base)
            state.log = []
            st.rerun()
        for line in state.log:
            st.success(line)
        st.download_button("Download cleaned CSV", state.df.to_csv(index=False),
                           "cleaned.csv", "text/csv", on_click="ignore")