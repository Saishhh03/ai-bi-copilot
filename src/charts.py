import plotly.express as px


def auto_chart(df):
    if df.empty:
        return None
    num = df.select_dtypes("number").columns.tolist()
    dt = df.select_dtypes("datetime").columns.tolist()
    cat = [c for c in df.columns if c not in num and c not in dt]

    if len(df) == 1:
        return None                      # shown as a metric card instead
    if dt and num:
        return px.line(df, x=dt[0], y=num[0], markers=True)
    if cat and num:
        return px.bar(df, x=cat[0], y=num[0])
    if len(num) >= 2:
        return px.scatter(df, x=num[0], y=num[1])
    return None