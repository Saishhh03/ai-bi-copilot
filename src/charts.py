import re
import plotly.express as px


def auto_chart(df):
    if df.empty or len(df) == 1:
        return None                      # one row is shown as a metric card or table
    num = df.select_dtypes("number").columns.tolist()
    dt = df.select_dtypes("datetime").columns.tolist()
    cat = [c for c in df.columns if c not in num and c not in dt]

    # year and month often arrive as plain numbers, so match them by name
    period = [c for c in num if re.search(r"(^|_)(year|yr|month)($|_)", c.lower())]
    values = [c for c in num if c not in period]

    if dt and values:
        return px.line(df, x=dt[0], y=values[0], markers=True)
    if period and values:
        fig = px.line(df.sort_values(period), x=period[-1], y=values[0],
                      color=cat[0] if cat else (period[0] if len(period) > 1 else None),
                      markers=True)
        fig.update_xaxes(dtick=1)
        return fig
    if cat and num:
        return px.bar(df, x=cat[0], y=num[0])
    if len(num) >= 2:
        return px.scatter(df, x=num[0], y=num[1])
    return None
