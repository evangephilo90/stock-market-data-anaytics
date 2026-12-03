# Stock Market Data Analytics

An interactive Python dashboard for analysing NSE stocks in the **NIFTY 50**, **NIFTY BANK**, and **NIFTY FINANCIAL SERVICES (FINNIFTY)** universes.

## Features
- Choose an index universe and select any constituent stock.
- Daily attempt to refresh constituents from official NSE Indices CSV files.
- Built-in fallback lists if NSE's site is temporarily unavailable.
- Export constituent lists and analysed historical data to CSV.
- Historical adjusted prices, 20/50-period moving averages, returns, monthly heatmap.
- Annualized volatility, maximum drawdown, simplified Sharpe ratio.
- Compare a selected stock with its index benchmark.

## Index constituent sources
The app uses NSE Indices constituent CSV endpoints:
- NIFTY 50: https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv
- NIFTY BANK: https://www.niftyindices.com/IndexConstituent/ind_niftybanklist.csv
- NIFTY FINANCIAL SERVICES: https://www.niftyindices.com/IndexConstituent/ind_niftyfinancelist.csv

Index members change after periodic reviews. The app attempts to retrieve the current list each day and uses built-in fallback symbols if NSE is unavailable. Check the source CSVs if you need to verify membership on a particular date. The fallback lists are not a substitute for the official live constituent files.

## Run locally (Windows / Git Bash)
```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
Open http://localhost:8501.

If you are not using a virtual environment, run:
```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## GitHub upload
```bash
git init
git add .
git commit -m "Add NSE index constituent analytics"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/stock-market-data-analytics.git
git push -u origin main
```

## Methodology and limitations
- Yahoo Finance ticker suffix `.NS` is added to NSE symbols for historical price retrieval.
- Adjusted prices are downloaded using `auto_adjust=True`.
- Daily/weekly/monthly annualization factors are 252/52/12.
- Sharpe ratio uses a zero risk-free rate and is a simplified educational calculation.
- Yahoo Finance availability is not guaranteed for every symbol or date range.
- NSE may block automated CSV requests on some networks or hosting platforms; the app then displays its built-in fallback universe.

Educational project only; not investment advice.
