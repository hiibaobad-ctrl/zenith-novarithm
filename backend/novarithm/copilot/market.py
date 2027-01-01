"""Public category evidence from the St. Louis Fed CPI download."""
from datetime import date, datetime, timezone
import csv
from http.client import HTTPException
import io
import math
from urllib.request import urlopen

SERIES = {
    "Women Apparel": "CUUR0000SAA2",
    "Men": "CUUR0000SAA1",
    "Shoes": "CUUR0000SEAE",
    "Jewelry & Watches": "CUUR0000SEAG",
}


def series_url(series):
    return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd=2023-01-01"


def retrieve(category, opener=urlopen):
    series = SERIES.get(category)
    if not series:
        return {"error": "No mapped US CPI category"}
    url = series_url(series)
    record = {"query": series, "url": url, "category": category, "market": "US",
              "publication_date": None, "source": "BLS via FRED",
              "temporal_rationale": "US category-level prices independent of this item; live buying exercise only."}
    try:
        with opener(url, timeout=8) as response:
            if response.geturl() != url:
                raise ValueError("Unexpected response URL")
            payload = response.read(1_000_001)
        if len(payload) > 1_000_000:
            raise ValueError("Unexpected response size")
        rows = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")))
        if rows.fieldnames != ["observation_date", series]:
            raise ValueError("Unexpected CPI series")
        observations = {
            date.fromisoformat(row["observation_date"]): row
            for row in rows if row[series] not in (".", "")
        }
        latest = max((month for month in observations
                      if month.replace(year=month.year - 1) in observations), default=None)
        if latest is None:
            raise ValueError("No year-over-year observation pair")
        prior = latest.replace(year=latest.year - 1)
        values = [float(observations[month][series]) for month in (latest, prior)]
        if not all(math.isfinite(value) and value > 0 for value in values):
            raise ValueError("Invalid index values")
        record.update(event_date=latest.isoformat(), latest_available_date=max(observations).isoformat(), excerpt=[observations[latest], observations[prior]],
                      yoy_percent=100 * (values[0] / values[1] - 1))
    except (OSError, HTTPException, csv.Error, ValueError, KeyError, TypeError, OverflowError) as error:
        record["error"] = f"FRED retrieval or parsing failed ({type(error).__name__})"
    record["retrieved_at"] = datetime.now(timezone.utc).isoformat()
    return record
