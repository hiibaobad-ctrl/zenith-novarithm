"""Render the recorded rules trace without changing its decision."""

def commercial_context(prediction):
    if prediction is None:
        return "Commercial prediction: unavailable for this listing."
    score = prediction["ranking_score"]
    tier = prediction.get("predicted_tier", "unavailable")
    decision = {"放行": "ALLOW", "驳回": "REJECT"}.get(prediction.get("engine_decision"), "unavailable")
    return (f"Expected-gain score: {score:.4f}. The score orders expected tier gain on a 0–1 scale; "
            f"it is not a sales probability. Predicted tier: {tier}. Engine decision: {decision}.")


def explain(trace):
    conclusion = trace["conclusion"]
    lines = [f"{conclusion.title()}. Copilot recommendation.", commercial_context(trace["commercial_prediction"])]
    for status, heading in (
        ("supported", "Supporting checks"), ("contradicted", "Contrary findings"),
        ("conflict", "Conflicting findings"), ("unverified", "Missing or unresolved information"),
    ):
        claims = [claim for claim in trace["claims"] if claim["status"] == status]
        if claims:
            entries = []
            for claim in claims:
                references = sorted({record["reference"] for record in claim["evidence"] if record.get("reference")})
                suffix = f" (buyer references: {', '.join(references)})" if references else ""
                entries.append(claim["claim"] + suffix)
            lines.append(f"{heading}: {'; '.join(entries)}.")
    lines.append(f"Listing eligibility: {trace['eligibility'].upper()}.")
    market = next((claim for claim in trace["claims"] if claim["id"] == "market"), None)
    if market and market.get("cap_percent") is not None:
        lines.append(f"Buyer price-risk limit: {market['cap_percent']:g}% CPI. Without external evidence: "
                     f"{trace['without_external'].upper()} (listing-only assessment).")
    lines.append(trace["uncertainty"])
    if any(claim["status"] == "conflict" for claim in trace["claims"]):
        lines.append("Next action: independently verify the opposing buyer references before resolving the conflict.")
    elif conclusion != "allow":
        lines.append("Next action: inspect the cited checks and provide an applicable, referenced finding for reassessment.")
    else:
        lines.append("Next action: inspect the evidence graph or open a specific check if new evidence warrants review.")
    return "\n".join(lines)


def answer_topic(action, trace, *, active=None, peer_rank=None):
    product = trace["product"]
    prediction = trace["commercial_prediction"]
    claims = trace["claims"]
    finding = next((claim for claim in claims if claim["id"] == active), None)
    market = next((claim for claim in claims if claim["id"] == "market"), None)
    if action == "tier":
        if not prediction or not prediction.get("predicted_tier"):
            return "Predicted tier is unavailable. A matching model details artifact is required."
        probabilities = prediction.get("tier_probabilities", {})
        details = ", ".join(f"{tier}: {value:.1%}" for tier, value in probabilities.items())
        return f"Predicted tier: {prediction['predicted_tier']}. {details or 'Tier probabilities are unavailable.'} These are model estimates, not observed sales."
    if action == "shop":
        history = product.get("shop_history")
        count = history.get("cum_sku") if history else None
        score = product.get("score_band") or "not supplied"
        return (f"Listing-day shop score band: {score}. "
                + (f"The matched batch snapshot records {count} historical listings." if count is not None
                   else "A matched merchant-history count is unavailable. Do not infer merchant quality from missing data."))
    if action == "pricing":
        price = product.get("price")
        flag = {"1": "present", "0": "absent"}.get(str(product.get("has_price_ref")), "not supplied")
        return (f"Listing price: {price if price is not None and price != '' else 'not supplied'}. Price-reference flag: {flag}. "
                "The flag does not supply a comparable price. An authorized same-market category benchmark would help.")
    if action == "duplicate":
        flag = {"1": "flagged similar", "0": "not flagged similar"}.get(str(product.get("is_similar")), "unavailable")
        return (f"Organizer similarity flag: {flag}. This flag does not prove uniqueness or duplication. "
                "Use the duplicate-listing check with an authorized same-listing reference if you have a genuine finding.")
    if action == "demand":
        return ("A current category-demand measure is unavailable in this Copilot trace. CPI measures category prices. "
                "A dated, permitted category-level demand series could help; specific product sales cannot be inferred here.")
    if action == "market_context":
        if not market:
            return "No macro observation is loaded. Retrieve category CPI to check whether public price evidence is available."
        row = market["evidence"][0]
        value = row.get("recomputed_yoy_percent")
        if value is None:
            return "No usable CPI observation is available. " + (row.get("error") or "Check the source verification in the evidence graph.")
        return (f"Category CPI change: {value:.2f}% year over year, for {row.get('event_date') or 'an unspecified observation date'}. "
                "This measures prices and only changes the recommendation under an explicit applicable buyer cap.")
    if action == "missing_info":
        unresolved = ["Whether listing materials are complete" if claim["id"] == "materials" else claim["claim"]
                      for claim in claims if claim["status"] in {"unverified", "conflict"}]
        scope = f"Active check: {finding['claim']} ({finding['status']}). " if finding else ""
        detail = f"Missing or unresolved information: {'; '.join(unresolved)}. " if unresolved else "No unresolved check is recorded in this trace. "
        return scope + detail + "Next action: a relevant dated organizer field or an authorized, same-listing review reference would help establish a new finding."
    if action == "uncertainty":
        return trace["uncertainty"] + " " + answer_topic("missing_info", trace, active=active)
    if action in {"conflicts", "graph"}:
        scope = [claim for claim in claims if claim["status"] in {"conflict", "contradicted"}] if action == "conflicts" else claims
        return ("Claim status and sources: " + "; ".join(f"{c['claim']} ({c['status']})" for c in scope)
                if scope else "No contradicted or conflicting checks are recorded.") + " Inspect the evidence graph for the cited records."
    if action == "override_help":
        return "Use Decision audit to record an operator decision, reason and rationale. It will not rewrite the commercial prediction or the Copilot assessment."
    if action == "compare" and peer_rank:
        rank, count, overall = peer_rank
        return f"Category rank {rank} of {count}; global rank {overall}. " + commercial_context(prediction)
    return None


def recommendation_summary(trace):
    """State the decision, lead reason and next action; leave the complete trace expandable."""
    decision = trace["conclusion"]
    eligibility = trace["eligibility"]
    if decision != eligibility:
        if decision == "abstain":
            return "Abstain. The listing checks allow it, but the buyer's price-risk rule has no verified CPI result. Review the source or clarify the price-risk limit."
        return f"{decision.title()}. The listing checks allow it, but the verified CPI result exceeds the buyer's price-risk limit. Review that rule separately from the commercial prediction."
    for status, description in (("contradicted", "A check has contrary evidence"),
                                ("conflict", "A check has opposing findings"),
                                ("unverified", "A check lacks sufficient evidence")):
        finding = next((claim for claim in trace["claims"] if claim["status"] == status), None)
        if finding:
            statement = finding["claim"] if finding["id"] != "materials" else "Listing materials"
            return f"{decision.title()}. {description}: {statement}. Inspect the source before reconsidering the decision."
    return (f"{decision.title()}. The recorded listing checks support proceeding. Listing materials are marked complete. "
            "Inspect the evidence graph for what was checked, and use the separate commercial score to compare opportunities.")
