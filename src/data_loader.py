import re
import pandas as pd


def _read(file):
    name = getattr(file, "name", str(file)).lower()
    if name.endswith(".csv"):
        try:
            return pd.read_csv(file)
        except UnicodeDecodeError:
            if hasattr(file, "seek"):
                file.seek(0)
            return pd.read_csv(file, encoding="latin-1")
    return pd.read_excel(file)


def load_and_clean(file):
    df = _read(file)
    df.columns = [re.sub(r"\W+", "_", str(c).strip().lower()).strip("_") for c in df.columns]
    df = df.drop_duplicates()
    for c in df.columns:
        if "date" in c:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def profile(df):
    return pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "null_%": (df.isna().mean() * 100).round(1),
        "unique_values": df.nunique(),
    })


def build_schema(df):
    lines = []
    for col, dtype in df.dtypes.items():
        sample = df[col].dropna().unique()[:3].tolist()
        lines.append(f"- {col} ({dtype}), e.g. {sample}")
    return "\n".join(lines)