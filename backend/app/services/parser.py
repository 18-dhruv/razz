import pandas as pd
import io


def parse_file(contents: bytes, ext: str) -> str:
    """Parse CSV or XLSX file and return a text summary of the data."""
    if ext == ".csv":
        df = pd.read_csv(io.BytesIO(contents))
    elif ext == ".xlsx":
        df = pd.read_excel(io.BytesIO(contents), engine="openpyxl")
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    summary_parts = [
        f"Dataset Overview: {len(df)} rows, {len(df.columns)} columns",
        f"Columns: {', '.join(df.columns.tolist())}",
        "",
        "First 5 rows:",
        df.head().to_string(index=False),
        "",
        "Numeric Summary:",
        df.describe().to_string(),
    ]

    # Add categorical breakdowns if applicable
    for col in df.select_dtypes(include=["object"]).columns:
        if df[col].nunique() < 20:
            summary_parts.append(f"\n{col} distribution:")
            summary_parts.append(df[col].value_counts().to_string())

    # Revenue/sales aggregations if columns exist
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    if numeric_cols:
        summary_parts.append(f"\nTotal sums for numeric columns:")
        for col in numeric_cols:
            summary_parts.append(f"  {col}: {df[col].sum():,.2f}")

    return "\n".join(summary_parts)
