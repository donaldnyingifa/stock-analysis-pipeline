"""
Part 5: inspect the five raw CSVs for data quality problems. Nothing is changed here; the job is
to find and report issues so the cleaning step (Project 2) knows what to fix.
Run from the project root:  python scripts/data_quality_check.py

Writes outputs/data_quality_report.csv and outputs/figures/missing_values_week1.png

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with suggesting sanity checks for daily stock data integrity.
Prompts used: "I have daily OHLCV CSVs for AAPL, MSFT, GOOGL, AMZN and TSLA. Beyond counting NaNs and
missing dates, what sanity checks should I run to verify the integrity of this data before analysis?"
I manually verified all AI-generated outputs by implementing each check, confirming it flagged the
problems I could see by opening the files, and confirming it reported zero on a clean test case.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import END_DATE, FIG_DIR, OUTPUTS_DIR, RAW_DIR, START_DATE, TICKERS

PRICE_COLS = ["Open", "High", "Low", "Close", "Adj Close"]

# NYSE full day closures in the study period (no trading should be recorded on these dates)
NYSE_HOLIDAYS = pd.to_datetime([
    "2024-01-01", "2024-01-15", "2024-02-19", "2024-03-29", "2024-05-27", "2024-06-19", "2024-07-04",
    "2024-09-02", "2024-11-28", "2024-12-25", "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17",
    "2025-04-18", "2025-05-26", "2025-06-19", "2025-07-04", "2025-09-01", "2025-11-27", "2025-12-25",
])


def check(df, ticker):
    """Return a dict of integrity checks for one raw file."""
    dates = pd.to_datetime(df["Date"], errors="coerce")
    unique_dates = pd.DatetimeIndex(dates.dropna().unique())
    # expected trading days = every weekday in the period minus exchange holidays
    expected = pd.bdate_range(START_DATE, END_DATE).difference(NYSE_HOLIDAYS)
    prices = df[PRICE_COLS]
    hi_bad = (df["High"] < df[["Open", "Close", "Low"]].max(axis=1)).sum()
    lo_bad = (df["Low"] > df[["Open", "Close", "High"]].min(axis=1)).sum()
    close_sorted = df.assign(_d=dates).drop_duplicates("_d").sort_values("_d")["Close"]
    returns = close_sorted.where(close_sorted > 0).pct_change(fill_method=None)

    return {
        "Ticker": ticker,
        "Rows": len(df),
        "First date": dates.min().date(),
        "Last date": dates.max().date(),
        "Unparseable dates": int(dates.isna().sum()),
        "Exact duplicate rows": int(df.duplicated().sum()),
        "Repeated dates": int(dates.duplicated().sum()),
        "Rows out of order": int((dates.diff().dt.days < 0).sum()),
        "Missing trading days": int(len(expected.difference(unique_dates))),
        "Rows on market holidays": int(unique_dates.isin(NYSE_HOLIDAYS).sum()),
        "NaN cells": int(df.isna().sum().sum()),
        "Rows with any NaN": int(df.isna().any(axis=1).sum()),
        "Non positive prices": int((prices <= 0).sum().sum()),
        "Negative volume": int((df["Volume"] < 0).sum()),
        "Zero volume": int((df["Volume"] == 0).sum()),
        "High/Low violations": int(hi_bad + lo_bad),
        "Close differs from Adj Close": int(((df["Close"] - df["Adj Close"]).abs() > 0.01).sum()),
        "Daily moves over 15%": int((returns.abs() > 0.15).sum()),
    }


def main():
    raw = {t: pd.read_csv(RAW_DIR / f"{t}_raw.csv") for t in TICKERS}
    report = pd.DataFrame([check(raw[t], t) for t in TICKERS]).set_index("Ticker")
    report.to_csv(OUTPUTS_DIR / "data_quality_report.csv")

    pd.set_option("display.width", 140)
    print("DATA QUALITY REPORT (raw files, nothing modified)\n")
    print(report.T.to_string())

    # Missing values per column for every ticker
    nan_table = pd.DataFrame({t: raw[t].isna().sum() for t in TICKERS})
    print("\nNaN cells per column:\n" + nan_table.to_string())
    ax = nan_table.drop(index="Date").plot(kind="bar", figsize=(10, 4.5), width=0.8)
    ax.set_title("Missing values per column in the raw Week 1 files")
    ax.set_ylabel("NaN cells"); ax.tick_params(axis="x", rotation=0)
    plt.tight_layout(); plt.savefig(FIG_DIR / "missing_values_week1.png", dpi=150)

    issues = int(report[["Exact duplicate rows", "Repeated dates", "Rows out of order", "NaN cells",
                         "Non positive prices", "Negative volume", "High/Low violations"]].sum().sum())
    print(f"\n{issues} issues flagged across {len(TICKERS)} files. "
          "Report saved to outputs/data_quality_report.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
