"""
Offline data source: reproducible simulated OHLCV data for the five project tickers.
Used automatically by gather_tickers.py when neither yfinance nor Alpha Vantage can be reached,
and on its own with:  python scripts/generate_simulated_data.py
Files are written to data/simulated/, so real downloads in data/raw/ are never overwritten.

The fixed random seed means the same five files are produced every time, so the
later cleaning and analysis projects can always be rerun from scratch.

Model: a one factor market model with fat tailed (Student t) shocks.
    r_stock = beta * r_market + idiosyncratic noise
Realistic data quality problems (gaps, duplicates, bad values, rows out of order)
are injected on purpose, because real API pulls contain them too and the
quality checks need something genuine to find.

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with designing a realistic offline fallback dataset (one factor market model with fat tailed shocks).
Prompts used: "My network blocks Yahoo and Alpha Vantage. How can I generate realistic, reproducible
daily OHLCV data for five correlated tech stocks so my pipeline can still be built and tested?"
I manually verified all AI-generated outputs by checking that High >= Low on clean rows, that
volumes are positive before injection, and that the fixed seed reproduces identical files.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import numpy as np
import pandas as pd

from config import SIM_DIR

SEED = 777


def generate(only=None, out_dir=SIM_DIR):
    """Write the simulated raw CSVs. only: list of tickers to write (default all five).
    Every ticker is always simulated in the same order so the output never depends on `only`."""
    rng = np.random.default_rng(SEED)

    # Business days for two calendar years (holidays are ignored for simplicity)
    dates = pd.bdate_range("2024-01-02", "2025-12-31")
    n = len(dates)

    # Shared market factor with fat tails (t distribution, 4 degrees of freedom)
    def t_shocks(size, scale):
        raw = rng.standard_t(df=4, size=size)
        return raw / np.sqrt(4 / (4 - 2)) * scale   # rescale so std == scale

    market = 0.0004 + t_shocks(n, 0.0095)

    # ticker: (start price, beta, idiosyncratic daily vol, avg volume)
    profile = {
        "AAPL":  (185.0, 1.00, 0.0085, 55_000_000),
        "MSFT":  (370.0, 0.95, 0.0080, 22_000_000),
        "GOOGL": (138.0, 1.05, 0.0110, 28_000_000),
        "AMZN":  (150.0, 1.15, 0.0120, 45_000_000),
        "TSLA":  (245.0, 1.55, 0.0260, 105_000_000),
    }

    for ticker, (p0, beta, idio, vol0) in profile.items():
        ret = beta * market + t_shocks(n, idio)
        close = p0 * np.cumprod(1 + ret)

        # Open is yesterday's close plus a small overnight gap
        prev = np.concatenate([[p0], close[:-1]])
        open_ = prev * (1 + rng.normal(0, 0.004, n))
        span = np.abs(rng.normal(0, 0.008, n)) * close
        high = np.maximum(open_, close) + span * rng.uniform(0.2, 1.0, n)
        low = np.minimum(open_, close) - span * rng.uniform(0.2, 1.0, n)
        volume = (vol0 * np.exp(rng.normal(0, 0.30, n)) * (1 + 15 * np.abs(ret))).astype(int)

        df = pd.DataFrame({
            "Date": dates.strftime("%Y-%m-%d"),
            "Open": open_.round(2), "High": high.round(2),
            "Low": low.round(2), "Close": close.round(2),
            "Adj Close": close.round(2), "Volume": volume,
        }).astype({"Volume": "float"})

        # ---- Inject data quality problems typical of a raw API pull ----
        # 1. Scattered missing cells (about 1.5 percent of price/volume cells)
        for col in ["Open", "High", "Low", "Close", "Adj Close", "Volume"]:
            idx = rng.choice(n, size=int(n * rng.uniform(0.008, 0.022)), replace=False)
            df.loc[idx, col] = np.nan
        # 2. A short gap: two consecutive days with no close
        gap = rng.integers(50, n - 50)
        df.loc[[gap, gap + 1], ["Close", "Adj Close"]] = np.nan
        # 3. Bad values: a zero close and a negative volume
        df.loc[rng.integers(10, n - 10), "Close"] = 0.0
        df.loc[rng.integers(10, n - 10), "Volume"] = -1
        # 4. Duplicate rows (re-sent records from the API)
        dups = df.sample(int(rng.integers(3, 8)), random_state=int(rng.integers(0, 10_000)))
        df = pd.concat([df, dups])
        # 4b. For two tickers, a date re-sent with a slightly different volume (a conflicting record)
        if ticker in ("MSFT", "TSLA"):
            conflict = df.iloc[[int(rng.integers(100, 400))]].copy()
            conflict["Volume"] = conflict["Volume"] * 1.07
            df = pd.concat([df, conflict])
        # 5. Rows slightly out of order
        df = df.sample(frac=1, random_state=SEED).sort_values("Date", kind="stable")
        swap = rng.integers(20, len(df) - 20, size=int(rng.integers(2, 5)))
        order = list(range(len(df)))
        for s in swap:
            order[s], order[s + 1] = order[s + 1], order[s]
        df = df.iloc[order]

        if only is None or ticker in only:
            df.to_csv(out_dir / f"{ticker}_raw.csv", index=False)
            print(f"{ticker}: {len(df)} raw rows written")


if __name__ == "__main__":
    generate()
