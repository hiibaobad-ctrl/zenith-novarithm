"""Plan buyer questions by decision domain before rendering answers.

Only the listing/evidence rules may change an eligibility assessment. Commercial
answers read a frozen prediction and its attached context; they do not read
listing verdicts or treat a listing check as model evidence.
"""
from dataclasses import dataclass
import re

from .dialogue import route_web
from .explanations import commercial_context

COMMERCIAL = frozenset({"ranking", "tier", "compare", "shop", "pricing", "demand", "sales_limit",
                        "commercial_evidence"})
LISTING = frozenset({"explain", "attributes", "duplicate", "listing_uncertainty"})
EVIDENCE = frozenset({"graph", "conflicts", "missing_info", "uncertainty", "reassess"})
MACRO = frozenset({"market_context", "market"})
HUMAN = frozenset({"override_help"})
READ_TOPICS = (COMMERCIAL | LISTING | EVIDENCE | MACRO | HUMAN) - {"market"}

COMMERCIAL_SCOPE = re.compile(
    r"commercial (?:potential|prediction|outlook)|sales (?:potential|forecast|outlook)|"
    r"\b(?:predict\w*|rank\w*|score|tier|model)\b", re.I
)
EVIDENCE_NEED = re.compile(
    r"additional evidence|what (?:more|else)|more reliab\w*|missing (?:information|evidence)|"
    r"what evidence|would need|improve (?:confidence|reliability)|limitations?|uncertain|trust", re.I
)
ENTITY_SCOPES = (
    ("listing eligibility", re.compile(r"listing eligibility|listing compliance|policy compliance|"
                                      r"listing (?:review|verification)|eligib\w*|\bcompliance\b|why (?:was|is|did|do).{0,35}(?:reject|recommend)", re.I)),
    ("evidence review", re.compile(r"contradict\w*|conflict\w*|evidence verification|reassess\w*|open check", re.I)),
    ("external macro", re.compile(r"\bcpi\b|macro\w*|market research|price index", re.I)),
    ("human review", re.compile(r"\boverride\b|operator decision|human decision", re.I)),
)


def domain(topic):
    if topic in COMMERCIAL:
        return "commercial prediction"
    if topic in LISTING:
        return "listing eligibility"
    if topic in MACRO:
        return "external macro"
    if topic in HUMAN:
        return "human review"
    return "evidence review"


@dataclass(frozen=True)
class QuestionPlan:
    action: str
    argument: str = ""
    answers: tuple[str, ...] = ()


def plan_question(question, active=None, previous_topic=None):
    # An attestation is input data. Its excerpt must never be interpreted as another intent.
    if re.match(r"\s*(?:new evidence|evidence)\s*:", question, re.I):
        action, argument = route_web(question, active, previous_topic)
        return QuestionPlan(action, argument)
    if not question.strip() or len(question) > 1500:
        raise ValueError("Enter a question between 1 and 1500 characters.")
    # Explicit session commands retain their existing behavior and argument parsing.
    if re.match(r"^(?:challenge|submit|cap|override|select)\b", question, re.I):
        action, argument = route_web(question, active, previous_topic)
        return QuestionPlan(action, argument)

    scopes = {label for label, pattern in ENTITY_SCOPES if pattern.search(question)}
    commercial = bool(COMMERCIAL_SCOPE.search(question))
    if commercial:
        scopes.add("commercial prediction")
    need = bool(EVIDENCE_NEED.search(question))
    if need and not scopes and previous_topic in READ_TOPICS:
        scopes.add(domain(previous_topic))
        commercial = previous_topic in COMMERCIAL
    if scopes == {"external macro"} and need:
        return QuestionPlan("market_context", answers=("market_context",))
    if scopes == {"human review"} and need:
        return QuestionPlan("override_help", answers=("override_help",))

    if len(scopes) > 1:
        # Scope each read explicitly instead of letting the first keyword determine the whole answer.
        ordered = []
        if "commercial prediction" in scopes:
            ordered.append("commercial_evidence" if need else "ranking")
        if "listing eligibility" in scopes:
            ordered.append("listing_uncertainty" if need else "explain")
        if "evidence review" in scopes:
            ordered.append("conflicts" if re.search(r"conflict|contradict", question, re.I) else "missing_info")
        if "external macro" in scopes:
            ordered.append("market_context")
        if "human review" in scopes:
            ordered.append("override_help")
        explicit_macro_lookup = bool("external macro" in scopes and re.search(
            r"\b(?:retrieve|refresh|fetch|find|look up|search)\b.{0,35}\b(?:cpi|macro|market)", question, re.I
        ))
        return QuestionPlan("market" if explicit_macro_lookup else ordered[0], answers=tuple(ordered))

    if commercial and need:
        return QuestionPlan("commercial_evidence", answers=("commercial_evidence",))
    if scopes == {"listing eligibility"} and need:
        return QuestionPlan("listing_uncertainty", answers=("listing_uncertainty",))
    action, argument = route_web(question, active, previous_topic)
    return QuestionPlan(action, argument, (action,) if action in READ_TOPICS else ())


def commercial_evidence(trace):
    item = trace["product"]
    prediction = trace["commercial_prediction"]
    history = item.get("shop_history") or {}
    count = history.get("cum_sku")
    band = history.get("hit_rate_band")
    price = item.get("price")
    price_flag = {"1": "present", "0": "absent"}.get(str(item.get("has_price_ref")), "not supplied")
    category = item.get("shop_main_cate") or "not supplied"
    available = [commercial_context(prediction), f"Listing category: {category}.",
                 f"Listing price: {price if price not in (None, '') else 'not supplied'}. Price-reference flag: {price_flag}."]
    probabilities = prediction.get("tier_probabilities") if prediction else None
    if probabilities:
        available.append("Tier probabilities: " + ", ".join(f"{tier} {value:.1%}" for tier, value in probabilities.items()) + ".")
    if count not in (None, ""):
        available.append(f"Matched listing-batch merchant history: {count} prior listed SKU(s).")
    if band not in (None, ""):
        available.append(f"Historical merchant hit-rate band: {band}.")
    if item.get("score_band"):
        available.append(f"Listing-day shop score band: {item['score_band']}.")
    missing = []
    if not probabilities:
        missing.append("tier probabilities")
    if count in (None, ""):
        missing.append("a matched listing-batch merchant-history snapshot")
    missing.extend(("the underlying comparable-price benchmark", "a dated category-demand series for this item context",
                    "observed product sales, item-level feature contributions, and a calibrated item confidence interval"))
    return (
        "Available commercial evidence: " + " ".join(available)
        + "\nUnavailable in this trace: " + "; ".join(missing) + "."
        + "\nWhat would improve the assessment: a timestamped prior-batch merchant history with its sample size, "
          "an authorized same-category and same-market comparable-price distribution, and a dated pre-listing category-demand measure. "
          "Independent historical calibration by category and cold-start cohort would help assess score reliability. "
          "These are evidence requests, not inferred model contributions. The engine score ranks expected tier gain; "
          "listing eligibility, category CPI and buyer overrides do not verify observed product sales."
    )


def commercial_priority(trace):
    """Lead with the highest-value missing input and explain what it would resolve."""
    prediction = trace["commercial_prediction"]
    if not prediction:
        return ("Start with a matching commercial prediction for this listing. Then check pre-listing category demand and comparable "
                "prices to assess whether the predicted tier is credible. Listing eligibility alone cannot establish sales potential.")
    item = trace["product"]
    history = item.get("shop_history") or {}
    if history.get("cum_sku") in (None, ""):
        priority = ("Start with a dated category-demand benchmark and any eligible prior-batch merchant history. "
                    "The listing lacks a matched merchant-history count, so the benchmark helps check whether the score is plausible in a sparse-data case.")
    else:
        priority = ("Start with a dated category-demand benchmark for the same market. "
                    "It would show whether the category was gaining or losing demand before listing, which the available snapshot does not show.")
    return priority + (" Next, compare the listed price with authorized peers. The model's expected-gain score ranks opportunity; "
                       "it does not validate sales.")
