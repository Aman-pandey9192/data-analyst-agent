from datetime import date
from html import escape
from io import BytesIO

import pandas as pd
import streamlit as st
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate, Table,
                                TableStyle)

from dashboard import run_query
from data import profile

STYLES = getSampleStyleSheet()
GRID = TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE")])
PALETTE = [colors.HexColor(c) for c in
           ("#4c8bf5", "#f5a623", "#34a853", "#ea4335", "#9b59b6", "#00acc1")]


def text(value, style="BodyText"):
    return Paragraph(escape(str(value)), STYLES[style])


def table(df):
    df = df.iloc[:20, :7]  # keep it readable on one page width
    rows = [[text(c) for c in df.columns]]
    rows += [[text(str(v)[:100]) for v in row] for row in df.itertuples(index=False)]
    return Table(rows, style=GRID, repeatRows=1)


def table_all(df):
    """The column summary: every column, not only the first 20."""
    rows = [[text(c) for c in df.columns]]
    rows += [[text(v) for v in row] for row in df.itertuples(index=False)]
    return Table(rows, style=GRID, repeatRows=1)


def picture(df, kind):
    """Draw one dashboard chart as a bar, line or pie chart."""
    df = df.iloc[:, :2].dropna().head(12 if kind == "pie" else 40)
    if df.empty:
        return text("No data for this chart.")
    labels = [str(v).replace(" 00:00:00", "")[:18] for v in df.iloc[:, 0]]
    values = [float(v) for v in df.iloc[:, 1]]
    drawing = Drawing(450, 200)

    if kind == "pie":
        pie = Pie()
        pie.x, pie.y, pie.width, pie.height = 150, 25, 150, 150
        pie.data = values
        pie.labels = [f"{n} ({v:,.6g})" for n, v in zip(labels, values)]
        pie.sideLabels = True
        for i in range(len(values)):
            pie.slices[i].fillColor = PALETTE[i % len(PALETTE)]
        drawing.add(pie)
        return drawing

    chart = HorizontalLineChart() if kind == "line" else VerticalBarChart()
    chart.x, chart.y, chart.width, chart.height = 40, 55, 400, 135
    chart.data = [values]
    chart.categoryAxis.categoryNames = labels
    chart.categoryAxis.labels.angle = 45
    chart.categoryAxis.labels.boxAnchor = "ne"
    chart.categoryAxis.labels.fontSize = 7
    chart.valueAxis.valueMin = min(0, min(values))
    if kind == "line":
        chart.lines[0].strokeColor = PALETTE[0]
        chart.lines[0].strokeWidth = 2
    else:
        chart.bars[0].fillColor = PALETTE[0]
    drawing.add(chart)
    return drawing


def kpi_cards(state):
    names, numbers = [], []
    for kpi in state.plan["kpis"]:
        value = run_query(state.con, kpi["sql"]).iloc[0, 0]
        if isinstance(value, float):
            value = f"{value:,.2f}"
        names.append(text(kpi["title"]))
        numbers.append(text(value, "Heading2"))
    return Table([names, numbers], style=GRID)


def build_report(state):
    df = state.df
    story = [text("Data report", "Title"),
             text(f"{date.today():%d %B %Y}. {len(df):,} rows, {len(df.columns)} columns."),
             text("Columns", "Heading2"), table_all(profile(df))]

    changes = state.auto_log + state.log
    if changes:
        story.append(text("Cleaning steps", "Heading2"))
        story += [text("- " + line) for line in changes]

    if state.plan:
        story.append(text(state.plan.get("title", "Dashboard"), "Heading2"))
        try:
            if state.plan["kpis"]:
                story.append(kpi_cards(state))
            for chart in state.plan["charts"]:
                data = run_query(state.con, chart["sql"])
                story.append(KeepTogether([text(chart["title"], "Heading3"),
                                           picture(data, chart.get("type"))]))
        except Exception as error:
            story.append(text(f"Dashboard could not be added: {error}"))

    answered = [item for item in state.chat if not item["error"]]
    if answered:
        story.append(text("Questions and answers", "Heading2"))
        for item in answered:
            story.append(text(item["question"], "Heading3"))
            if item["result"] is not None and not item["result"].empty:
                story.append(table(item["result"]))
            else:
                message = item["message"] or "No matching rows."
                story += [text(line) for line in message.replace("**", "").splitlines()
                          if line.strip()]

    buffer = BytesIO()
    SimpleDocTemplate(buffer, title="Data report").build(story)
    return buffer.getvalue()


def report_panel():
    if not st.session_state.plan:
        st.caption("Generate a dashboard first to include it in the report.")
    st.download_button("Download PDF report", build_report(st.session_state),
                       "report.pdf", "application/pdf", on_click="ignore")