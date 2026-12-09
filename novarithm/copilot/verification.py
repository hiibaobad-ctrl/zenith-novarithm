"""Verify evidence independently of the policy that consumes it."""
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
import math

from .market import SERIES, series_url


class Reliability(StrEnum):
    STRONG = "strong"
    WEAK = "weak"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Verification:
    authenticity: str
    relevance: str
    temporal_validity: str
    consistency: str
    reliability: Reliability


def verify_market(record, category, as_of):
    record = record or {}
    expected = SERIES.get(category)
    authenticity = ("matched_endpoint" if expected and record.get("url") == series_url(expected)
                    else "unverified_endpoint")
    relevance = ("matched_us_category" if expected and record.get("category") == category
                 and record.get("query") == expected and record.get("market") == "US" else "unmatched")
    temporal = "missing"
    consistency = "missing"
    age = None
    percent = None
    try:
        observed = date.fromisoformat(record["event_date"])
        retrieved = datetime.fromisoformat(record["retrieved_at"])
        age = (as_of.date() - observed).days
        published = record.get("publication_date")
        if (retrieved.tzinfo is None or retrieved > as_of or observed > retrieved.date()
                or (published and not observed <= date.fromisoformat(published) <= retrieved.date())):
            temporal = "future_or_invalid"
        else:
            temporal = "current" if 0 <= age <= 100 else "stale"
        latest, prior = record["excerpt"]
        previous_year = observed.replace(year=observed.year - 1)
        a, b = float(latest[expected]), float(prior[expected])
        if (observed.day == 1 and latest["observation_date"] == observed.isoformat()
                and prior["observation_date"] == previous_year.isoformat()
                and all(math.isfinite(n) and n > 0 for n in (a, b))):
            percent = 100 * (a / b - 1)
            if math.isfinite(percent):
                consistency = ("recomputed" if math.isclose(percent, float(record["yoy_percent"]),
                                                             rel_tol=1e-9, abs_tol=1e-9)
                               else "reported_change_mismatch")
    except (KeyError, ValueError, TypeError, OverflowError):
        pass
    usable = (authenticity == "matched_endpoint" and relevance == "matched_us_category"
              and temporal == "current" and consistency == "recomputed" and not record.get("error"))
    # A recorded observation lacks release-vintage proof and is a macro proxy.
    return Verification(authenticity, relevance, temporal, consistency,
                        Reliability.WEAK if usable else Reliability.UNAVAILABLE), percent if usable else None, age


def verify_attestation(record, code, item_id, as_of):
    reference = record.get("reference", "")
    excerpt = record.get("excerpt", "")
    relevance = ("matched_item_and_check" if item_id and record.get("item_id") == item_id
                 and record.get("check") == code else "unmatched")
    try:
        recorded = datetime.fromisoformat(record.get("recorded_at", ""))
        temporal = "current" if recorded.tzinfo and recorded <= as_of else "future_or_invalid"
    except (TypeError, ValueError):
        temporal = "missing"
    consistent = bool(reference.strip() and excerpt.strip() and record.get("result") in {"pass", "fail"})
    usable = consistent and relevance == "matched_item_and_check" and temporal == "current"
    return Verification("buyer_reported", relevance, temporal,
                        "structured_attestation" if consistent else "incomplete",
                        Reliability.WEAK if usable else Reliability.UNAVAILABLE)
