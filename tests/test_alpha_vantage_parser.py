"""
Offline tests for the Alpha Vantage JSON parser. The mock payload copies the documented
TIME_SERIES_DAILY layout, so the parser can be tested without a network connection or API key.
Run from the project root:  python -m pytest -v tests/

AI Assistance Declaration: I used Claude (Anthropic, Claude Opus 5.5) on November 19, 2026 to assist
with writing test cases for the JSON structure and the error messages Alpha Vantage returns.
Prompts used: "Write pytest cases for a function that parses an Alpha Vantage TIME_SERIES_DAILY JSON
response, including the rate limit Note, the Information message and an invalid symbol error."
I manually verified all AI-generated outputs by comparing the mock payload with the Alpha Vantage
documentation and running the tests.
All final work, including calculations and scripting, was done by me. I take full responsibility for
the accuracy, originality, and completeness of this submission.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fetch_alpha_vantage import AlphaVantageError, parse_daily_json  # noqa: E402

MOCK = {
    "Meta Data": {
        "1. Information": "Daily Prices (open, high, low, close) and Volumes",
        "2. Symbol": "AAPL",
        "3. Last Refreshed": "2025-12-31",
        "4. Output Size": "Compact",
        "5. Time Zone": "US/Eastern",
    },
    "Time Series (Daily)": {  # newest first, values as strings, exactly like the real API
        "2025-12-31": {"1. open": "168.10", "2. high": "169.40", "3. low": "167.20",
                       "4. close": "168.62", "5. volume": "51234567"},
        "2025-12-30": {"1. open": "166.90", "2. high": "168.30", "3. low": "166.10",
                       "4. close": "167.95", "5. volume": "48765432"},
    },
}


def test_parses_columns_and_types():
    df = parse_daily_json(MOCK)
    assert list(df.columns) == ["Date", "Open", "High", "Low", "Close", "Volume"]
    assert df["Close"].dtype == "float64" and df["Volume"].dtype == "int64"


def test_sorted_oldest_first():
    df = parse_daily_json(MOCK)
    assert list(df["Date"]) == ["2025-12-30", "2025-12-31"]
    assert df["Close"].iloc[-1] == pytest.approx(168.62)


@pytest.mark.parametrize("payload", [
    {"Error Message": "Invalid API call. Please retry or visit the documentation for TIME_SERIES_DAILY."},
    {"Note": "Thank you for using Alpha Vantage! Our standard API call frequency is 5 calls per minute."},
    {"Information": "Our standard API rate limit is 25 requests per day."},
    {"Something else": {}},
])
def test_error_payloads_raise(payload):
    with pytest.raises(AlphaVantageError):
        parse_daily_json(payload)
