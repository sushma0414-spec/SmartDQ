# SmartDQ

SmartDQ is a Streamlit dashboard for checking CSV data with Pandas and interactive Plotly charts.

## Run locally

With Python 3.12, run these commands from the project folder. Skip the first command if you already have a virtual environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually http://localhost:8501. Press Ctrl+C in the terminal to stop the server.

## Inspect a dataset

The dashboard starts with sample sales orders. Upload a UTF-8 CSV with a header row in the sidebar. Choose comma, semicolon, tab or pipe as the delimiter.

- **Overview** shows the quality score, dimensions, missing cells and repeated rows. Hover over bars for details or select a column to explore its distribution.
- **Column profile** shows inferred types, populated and missing counts, missing percentages, distinct nonmissing values and numeric statistics. Download the column summary as a CSV.
- **Flagged rows** filters the dataset to records with missing cells or exact repeats. The index starts at zero.
- **Data preview** displays the first 100 rows. Checks use the entire parsed dataset.

## Quality score

The score is the average of two percentages, rounded to one decimal place.

- Completeness = 100 × populated cells / total cells
- Uniqueness = 100 × distinct rows / total rows

For example, 90% completeness and 80% uniqueness produce a score of 85.0 out of 100.

Empty fields, whitespace-only fields and the exact tokens `NULL`, `null` and `NaN` count as missing. Pandas skips blank lines and infers types, so numeric identifiers can lose leading zeros. Duplicate checks compare all parsed columns, treating missing values in the same positions as equal. Only repeats after the first occurrence count toward the duplicate total.

A perfect score means all cells are populated and every row is distinct. Accuracy and business rules require separate checks. The app processes the file in server memory, so available memory limits practical file size.
