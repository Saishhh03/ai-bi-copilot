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
        # match "date" as a whole word, so candidate_name or updated_by are left alone
        if re.search(r"(^|_)date($|_)", c):
            # keep whichever reading parses more values: DD/MM/YYYY or pandas' default
            day_first = pd.to_datetime(df[c], format="%d/%m/%Y", errors="coerce")
            default = pd.to_datetime(df[c], errors="coerce")
            df[c] = day_first if day_first.notna().sum() >= default.notna().sum() else default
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