"""SmartDQ • Interactive CSV quality checks."""

from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st


def read_csv(data, separator=","):
    frame = pd.read_csv(data, sep=separator, encoding="utf-8-sig",
                        keep_default_na=False, na_values=["", "NULL", "null", "NaN"])
    return frame.replace(r"^\s*$", pd.NA, regex=True)


def profile(frame):
    missing = frame.isna().sum()
    repeats = frame.duplicated(keep="first")
    summary = pd.DataFrame({
        "Column": frame.columns,
        "Type": frame.dtypes.astype(str).values,
        "Present": frame.count().values,
        "Missing": missing.values,
        "Missing %": missing.values * 100 / len(frame),
        "Distinct": frame.nunique().values,
    })
    completeness = 1 - missing.sum() / frame.size
    uniqueness = 1 - repeats.mean()
    return summary, repeats, 50 * (completeness + uniqueness)


def sample_data():
    rows = [
        (1001, "West", "Online", 125), (1002, "East", "Retail", 84),
        (1003, "South", None, 210), (1004, None, "Online", 156),
        (1005, "West", "Retail", None), (1006, "East", "Online", 72),
        (1007, "West", None, 98), (1008, "North", "Retail", 132),
        (1009, "East", None, 185), (1010, "North", "Online", None),
        (1011, "South", "Online", 110), (1002, "East", "Retail", 84),
    ]
    return pd.DataFrame(rows, columns=["Order ID", "Region", "Channel", "Sales"])


def show_distribution(frame):
    column = st.selectbox("Explore a column", frame.columns,
                          index=min(1, len(frame.columns) - 1))
    values = frame[column].dropna()
    if values.empty:
        st.info("This column has no populated values.")
        return
    if pd.api.types.is_numeric_dtype(values) and not pd.api.types.is_bool_dtype(values):
        chart = px.histogram(x=values, nbins=30, labels={"x": column},
                             color_discrete_sequence=["#087F78"])
        chart.update_layout(bargap=0.06, yaxis_title="Rows")
    else:
        counts = values.astype(str).value_counts().head(15).sort_values()
        chart = px.bar(x=counts.values, y=counts.index, orientation="h",
                       labels={"x": "Rows", "y": column},
                       color_discrete_sequence=["#087F78"])
        chart.update_yaxes(type="category")
    chart.update_layout(height=340, margin=dict(t=15, b=10))
    st.plotly_chart(chart, width="stretch")
    st.caption("Excludes missing cells. Categories show up to 15 most frequent values.")


def main():
    st.set_page_config(page_title="SmartDQ", page_icon="📊", layout="wide")
    with st.sidebar:
        st.header("Data source")
        upload = st.file_uploader("Upload a CSV", type="csv")
        separators = {"Comma": ",", "Semicolon": ";", "Tab": "\t", "Pipe": "|"}
        delimiter = st.selectbox("Delimiter", separators)
        st.caption("Use a UTF-8 file with column names in the first row.")
        st.divider()
        st.subheader("How scoring works")
        st.write("The score averages the percentage of populated cells and "
                 "the percentage of rows left after removing exact repeats.")
        st.caption("Blank cells, whitespace, NULL, null and NaN count as missing.")

    st.title("SmartDQ")
    if upload is None:
        st.caption("Sample data · Sales orders  /  Upload a CSV in the sidebar to analyze your data.")
        frame = sample_data()
    else:
        st.text(upload.name)
        try:
            frame = read_csv(BytesIO(upload.getvalue()), separators[delimiter])
        except (ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):
            st.error("Could not read this CSV. Check the delimiter, UTF-8 encoding, "
                     "quotes and number of fields in each row.")
            return
        if frame.empty:
            st.warning("The file has headers but no data rows.")
            return
        if len(frame.columns) == 1:
            st.info("One column detected. Check the delimiter if you expected more.")

    summary, repeats, score = profile(frame)
    metrics = st.columns(5)
    for card, label, value in zip(
        metrics,
        ["Quality score", "Rows", "Columns", "Missing cells", "Duplicate rows"],
        [f"{score:.1f} / 100", f"{len(frame):,}", f"{len(frame.columns):,}",
         f"{summary['Missing'].sum():,}", f"{repeats.sum():,}"],
    ):
        card.metric(label, value, border=True)

    overview, details, issues, preview = st.tabs(
        ["Overview", "Column profile", "Flagged rows", "Data preview"]
    )
    with overview:
        left, right = st.columns(2, gap="large")
        with left:
            st.subheader("Missing values")
            top = summary.nlargest(15, "Missing").sort_values("Missing")
            chart = px.bar(top, x="Missing %", y="Column", orientation="h",
                           hover_data={"Missing": True, "Missing %": ":.2f"},
                           text_auto=".1f", color_discrete_sequence=["#D97732"])
            chart.update_traces(texttemplate="%{x:.1f}%", textposition="outside",
                                cliponaxis=False)
            chart.update_xaxes(range=[0, 100], ticksuffix="%", title=None)
            chart.update_yaxes(type="category", title=None)
            chart.update_layout(height=390, margin=dict(t=25, r=65, b=10))
            st.plotly_chart(chart, width="stretch")
            st.caption("Percentage of rows missing a value in each column. "
                       "Shows up to 15 columns with the most gaps.")
        with right:
            st.subheader("Value distribution")
            show_distribution(frame)
    with details:
        st.dataframe(summary, hide_index=True, width="stretch",
                     column_config={"Missing %": st.column_config.NumberColumn(format="%.2f%%")})
        numeric = frame.select_dtypes(include="number")
        if not numeric.empty:
            st.subheader("Numeric statistics")
            st.dataframe(numeric.describe().T, width="stretch")
        st.download_button("Download column profile", summary.to_csv(index=False),
                           "smartdq-profile.csv", "text/csv")
    with issues:
        mode = st.radio("Show rows with", ["Missing values", "Exact duplicates"],
                        horizontal=True)
        if mode == "Missing values":
            mask = frame.isna().any(axis=1)
        else:
            mask = repeats
            st.caption("Only occurrences after the first are shown.")
        if mask.any():
            st.caption(f"{mask.sum():,} flagged rows · Index starts at 0 in the original data.")
            st.dataframe(frame.loc[mask], width="stretch")
        else:
            st.success("No matching rows found.")
    with preview:
        st.caption("First 100 rows")
        st.dataframe(frame.head(100), width="stretch")


if __name__ == "__main__":
    main()
