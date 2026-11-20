"""
Part 2 (fallback method): download daily OHLCV data with yfinance.
Can be imported (download_ticker) or run directly:  python scripts/fetch_yfinance.py AAPL

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with debugging the yfinance download and flattening its column layout.
Prompts used: "yf.download returns columns as a MultiIndex like ('Close', 'AAPL'). How do I flatten
this into Date, Open, High, Low, Close, Adj Close, Volume, and how do I detect a failed download?"
I manually verified all AI-generated outputs by testing the function and checking the columns and
row counts it returned.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import sys

import pandas as pd

from config import END_DATE, OHLCV_COLUMNS, START_DATE


def download_ticker(ticker, start=START_DATE, end=END_DATE):
    """Return a DataFrame in the standard OHLCV layout. Raises RuntimeError if nothing comes back."""
    import yfinance as yf  # imported here so the other scripts still run if yfinance is missing

    # end is exclusive in yfinance, so add one day to include END_DATE
    end_inclusive = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    df = yf.download(ticker, start=start, end=end_inclusive, auto_adjust=False,
                     progress=False, threads=False)
    if df is None or df.empty:
        raise RuntimeError(f"yfinance returned no rows for {ticker}")

    # Newer yfinance versions return a (field, ticker) MultiIndex even for one ticker
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df = df.reset_index().rename(columns={"index": "Date"})
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    return df[[c for c in OHLCV_COLUMNS if c in df.columns]]


if __name__ == "__main__":
    symbol = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    data = download_ticker(symbol)
    print(data.head())
    print(f"{len(data)} rows downloaded for {symbol}")
