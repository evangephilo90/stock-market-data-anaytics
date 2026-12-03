from datetime import date, timedelta
from io import StringIO

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="Stock Market Data Analytics", page_icon="📈", layout="wide")

# Official NSE Indices constituent CSVs. The app refreshes these lists daily.
INDEX_CONFIG = {
    "NIFTY 50": {
        "url": "https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv",
        "benchmark": "^NSEI",
        "fallback": [
            "HDFCBANK", "ICICIBANK", "RELIANCE", "BHARTIARTL", "LT", "SBIN",
            "INFY", "AXISBANK", "KOTAKBANK", "M&M", "ITC", "TCS", "BAJFINANCE",
            "HINDUNILVR", "MARUTI", "SUNPHARMA", "NTPC", "TITAN", "ETERNAL",
            "TATASTEEL", "BEL", "SHRIRAMFIN", "ULTRACEMCO", "HCLTECH",
            "POWERGRID", "HINDALCO", "JSWSTEEL", "BAJAJFINSV", "ADANIPORTS",
            "BAJAJ-AUTO", "EICHERMOT", "INDIGO", "ONGC", "ASIANPAINT", "GRASIM",
            "COALINDIA", "NESTLEIND", "SBILIFE", "TRENT", "TECHM", "JIOFIN",
            "MAXHEALTH", "APOLLOHOSP", "TMPV", "DRREDDY", "HDFCLIFE", "CIPLA",
            "TATACONSUM", "WIPRO", "ADANIENT"
        ],
    },
    "NIFTY BANK": {
        "url": "https://www.niftyindices.com/IndexConstituent/ind_niftybanklist.csv",
        "benchmark": "^NSEBANK",
        "fallback": [
            "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK",
            "BANKBARODA", "PNB", "CANBK", "INDUSINDBK", "IDFCFIRSTB",
            "FEDERALBNK", "AUBANK", "BANDHANBNK", "YESBANK"
        ],
    },
    "NIFTY FINANCIAL SERVICES (FINNIFTY)": {
        "url": "https://www.niftyindices.com/IndexConstituent/ind_niftyfinancelist.csv",
        "benchmark": "NIFTY_FIN_SERVICE.NS",
        "fallback": [
            "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK",
            "BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "SBILIFE", "HDFCLIFE",
            "JIOFIN", "CHOLAFIN", "MUTHOOTFIN", "PFC", "RECLTD", "ICICIGI",
            "HDFCAMC", "SBICARD", "ICICIPRULI", "LICHSGFIN"
        ],
    },
}

@st.cache_data(ttl=86400, show_spinner=False)
def load_constituents(index_name: str):
    """Load the current constituents from NSE Indices; use a fallback if NSE is unavailable."""
    cfg = INDEX_CONFIG[index_name]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
        "Accept": "text/csv,*/*",
        "Referer": "https://www.niftyindices.com/",
    }
    try:
        response = requests.get(cfg["url"], headers=headers, timeout=15)
        response.raise_for_status()
        frame = pd.read_csv(StringIO(response.content.decode("utf-8-sig")))
        symbol_col = next((c for c in frame.columns if str(c).strip().lower() == "symbol"), None)
        if symbol_col is None:
            raise ValueError("NSE constituent file did not contain a Symbol column.")
        name_col = next((c for c in frame.columns if str(c).strip().lower() in ("company name", "companyname", "name")), None)
        result = frame[[symbol_col] + ([name_col] if name_col else [])].copy()
        result.columns = ["Symbol"] + (["Company"] if name_col else [])
        result["Symbol"] = result["Symbol"].astype(str).str.strip()
        result = result[result["Symbol"].ne("")].drop_duplicates("Symbol")
        if "Company" not in result:
            result["Company"] = result["Symbol"]
        return result.reset_index(drop=True), "Live NSE Indices CSV"
    except Exception as exc:
        fallback = pd.DataFrame({"Symbol": cfg["fallback"]})
        fallback["Company"] = fallback["Symbol"]
        return fallback, f"Built-in fallback list (NSE refresh unavailable: {type(exc).__name__})"

def yahoo_symbol(symbol: str) -> str:
    return symbol if symbol.startswith("^") or symbol.endswith(".NS") else f"{symbol}.NS"

st.title("📈 Stock Market Data Analytics")
st.caption("Explore historical prices, returns, risk, drawdowns and moving averages across NSE index constituents.")

with st.sidebar:
    st.header("Analysis settings")
    selected_index = st.selectbox("Choose index universe", list(INDEX_CONFIG.keys()), index=0)
    constituents, source_note = load_constituents(selected_index)
    st.caption(f"{len(constituents)} symbols loaded · {source_note}")

    choices = {
        f"{row.Company} ({row.Symbol})": row.Symbol
        for row in constituents.itertuples(index=False)
    }
    labels = list(choices.keys())
    default_label = next((x for x in labels if choices[x] == "TCS"), labels[0] if labels else None)
    selected_label = st.selectbox("Choose a constituent stock", labels, index=labels.index(default_label) if default_label in labels else 0)
    selected_symbol = choices[selected_label] if selected_label else ""
    use_custom = st.checkbox("Enter a different NSE/Yahoo ticker")
    if use_custom:
        ticker = st.text_input("Custom ticker", value=f"{selected_symbol}.NS" if selected_symbol else "RELIANCE.NS").strip().upper()
    else:
        ticker = yahoo_symbol(selected_symbol)

    benchmark_default = INDEX_CONFIG[selected_index]["benchmark"]
    benchmark = st.text_input("Benchmark ticker (optional)", value=benchmark_default, help="Nifty 50: ^NSEI · Nifty Bank: ^NSEBANK · FINNIFTY: NIFTY_FIN_SERVICE.NS")
    end_date = st.date_input("End date", value=date.today())
    start_date = st.date_input("Start date", value=end_date - timedelta(days=365))
    interval = st.selectbox("Data interval", ["1d", "1wk", "1mo"], index=0)
    show_benchmark = st.checkbox("Compare with benchmark", value=True)

with st.expander("Index constituent universe", expanded=False):
    st.write(f"**{selected_index}** — {len(constituents)} constituents")
    st.dataframe(constituents.rename(columns={"Symbol": "NSE symbol", "Company": "Company name"}), use_container_width=True, hide_index=True)
    st.download_button(
        "Download constituent list (CSV)",
        constituents.to_csv(index=False).encode("utf-8"),
        file_name=f"{selected_index.lower().replace(' ', '_').replace('(', '').replace(')', '')}_constituents.csv",
        mime="text/csv",
    )
    st.caption("NSE index membership changes during periodic reviews. The app attempts a daily refresh from NSE Indices; the built-in fallback list is used only when the live CSV cannot be reached.")

if start_date >= end_date:
    st.error("Start date must be earlier than end date.")
    st.stop()

@st.cache_data(ttl=900, show_spinner=False)
def fetch_history(symbol: str, start: date, end: date, period: str) -> pd.DataFrame:
    import yfinance as yf
    df = yf.download(
        symbol, start=start, end=end + timedelta(days=1), interval=period,
        auto_adjust=True, progress=False, threads=False,
    )
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [str(c).title() for c in df.columns]
    if "Close" not in df.columns:
        return pd.DataFrame()
    return df.dropna(subset=["Close"]).copy()

@st.cache_data(ttl=900, show_spinner=False)
def fetch_benchmark(symbol: str, start: date, end: date, period: str) -> pd.DataFrame:
    return fetch_history(symbol.strip(), start, end, period) if symbol.strip() else pd.DataFrame()

with st.spinner(f"Downloading {ticker} historical data..."):
    data = fetch_history(ticker, start_date, end_date, interval)

if data.empty:
    st.error(f"No price data was returned for {ticker}. Check the ticker, date range and internet connection. NSE equity tickers usually end in .NS.")
    st.stop()

data = data.sort_index()
data["Daily Return"] = data["Close"].pct_change()
data["Cumulative Return"] = (1 + data["Daily Return"].fillna(0)).cumprod() - 1
data["MA 20"] = data["Close"].rolling(20).mean()
data["MA 50"] = data["Close"].rolling(50).mean()
data["Running Peak"] = data["Close"].cummax()
data["Drawdown"] = data["Close"] / data["Running Peak"] - 1

returns = data["Daily Return"].dropna()
if returns.empty:
    st.warning("Not enough observations to calculate risk statistics.")
    st.stop()

latest_close = float(data["Close"].iloc[-1])
period_return = float(data["Cumulative Return"].iloc[-1])
annualization = {"1d": 252, "1wk": 52, "1mo": 12}[interval]
volatility = float(returns.std(ddof=1) * np.sqrt(annualization)) if len(returns) > 1 else np.nan
max_drawdown = float(data["Drawdown"].min())
sharpe = (float(returns.mean()) * annualization) / volatility if volatility and np.isfinite(volatility) else np.nan

st.caption(f"**{ticker}** · {data.index.min().date()} to {data.index.max().date()} · Adjusted prices")
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Latest close", f"{latest_close:,.2f}")
m2.metric("Period return", f"{period_return:.2%}")
m3.metric("Annualized volatility", f"{volatility:.2%}" if np.isfinite(volatility) else "N/A")
m4.metric("Maximum drawdown", f"{max_drawdown:.2%}")
m5.metric("Annualized Sharpe*", f"{sharpe:.2f}" if np.isfinite(sharpe) else "N/A")

tab1, tab2, tab3, tab4 = st.tabs(["Price & trend", "Returns", "Risk analysis", "Data"])

with tab1:
    st.subheader("Adjusted closing price and moving averages")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=data.index, y=data["Close"], name="Adjusted close", line=dict(width=2)))
    fig.add_trace(go.Scatter(x=data.index, y=data["MA 20"], name="20-period MA", line=dict(dash="dot")))
    fig.add_trace(go.Scatter(x=data.index, y=data["MA 50"], name="50-period MA", line=dict(dash="dash")))
    fig.update_layout(height=480, hovermode="x unified", yaxis_title="Price", xaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

    if show_benchmark and benchmark.strip():
        bench = fetch_benchmark(benchmark.strip().upper(), start_date, end_date, interval)
        if not bench.empty:
            combined = pd.concat(
                [data["Close"].rename(ticker), bench["Close"].rename(benchmark.strip().upper())],
                axis=1,
            ).dropna()
            if not combined.empty:
                normalized = combined / combined.iloc[0] * 100
                fig2 = px.line(normalized, title="Growth of 100 (rebased price comparison)")
                fig2.update_layout(height=380, yaxis_title="Index (start = 100)")
                st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Benchmark data was unavailable; the stock analysis is still displayed.")

with tab2:
    st.subheader("Return analysis")
    c1, c2 = st.columns(2)
    with c1:
        fig = px.histogram(returns, nbins=40, title="Distribution of periodic returns")
        fig.update_layout(xaxis_title="Return", yaxis_title="Frequency")
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.line(data, y="Cumulative Return", title="Cumulative return")
        fig.update_layout(yaxis_tickformat=".0%", yaxis_title="Cumulative return")
        st.plotly_chart(fig, use_container_width=True)
    monthly = data["Close"].resample("ME").last().pct_change().dropna()
    if not monthly.empty:
        monthly_df = monthly.rename("Monthly Return").to_frame()
        monthly_df["Year"] = monthly_df.index.year
        monthly_df["Month"] = monthly_df.index.strftime("%b")
        pivot = monthly_df.pivot(index="Year", columns="Month", values="Monthly Return")
        month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        pivot = pivot.reindex(columns=month_order)
        fig = px.imshow(pivot, aspect="auto", color_continuous_midpoint=0, title="Monthly return heatmap")
        fig.update_layout(coloraxis_colorbar_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)

with tab3:
    st.subheader("Risk analysis")
    fig = px.area(data, y="Drawdown", title="Drawdown from previous peak")
    fig.update_layout(yaxis_tickformat=".0%", yaxis_title="Drawdown")
    st.plotly_chart(fig, use_container_width=True)
    rolling_vol = returns.rolling(30).std() * np.sqrt(annualization)
    fig = px.line(rolling_vol, title="30-period rolling annualized volatility")
    fig.update_layout(yaxis_tickformat=".0%", yaxis_title="Annualized volatility")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(
        "**Metric notes**\n"
        "- **Period return:** change in adjusted closing price over the selected period.\n"
        "- **Annualized volatility:** standard deviation of periodic returns scaled by the square root of periods per year.\n"
        "- **Maximum drawdown:** largest peak-to-trough decline in the selected price series.\n"
        "- **Sharpe ratio:** annualized average periodic return divided by annualized volatility; simplified zero risk-free rate."
    )

with tab4:
    st.subheader("Historical data")
    display_cols = [c for c in ["Open", "High", "Low", "Close", "Volume", "Daily Return", "Cumulative Return", "MA 20", "MA 50", "Drawdown"] if c in data.columns]
    st.dataframe(data[display_cols].sort_index(ascending=False), use_container_width=True)
    st.download_button("Download analysed data as CSV", data.to_csv().encode("utf-8"), file_name=f"{ticker.replace('.', '_')}_analysis.csv", mime="text/csv")

st.divider()
st.caption("*Simplified historical statistic, not a forecast. Data is retrieved from Yahoo Finance via yfinance and may be delayed, incomplete, or revised.")
st.warning("Educational project only. This dashboard is not investment advice or a recommendation to buy or sell any security.")
