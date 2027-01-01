"""Apply buyer policy to verified evidence and export the assessment."""
from dataclasses import asdict
from datetime import datetime, time, timezone

from .graph import NodeKind, Relation, export_graph
from .verification import Reliability, Verification, verify_attestation, verify_market

CHECKS = {"R02": "Image specifications pass", "R03": "Category placement matches",
          "R05": "Assortment is sufficiently differentiated", "R07": "Required certification is present",
          "R09": "Target-market size chart is present"}


def finding(identifier, statement, status, evidence):
    return {"id": identifier, "claim": statement, "status": status, "evidence": evidence}


def attestation_finding(code, records, item_id, as_of):
    evidence = []
    seen = set()
    votes = set()
    for record in records:
        verified = verify_attestation(record, code, item_id, as_of)
        result = record.get("result")
        identity = (" ".join(record.get("reference", "").casefold().split()), result,
                    verified.reliability)
        if identity in seen:
            continue
        seen.add(identity)
        relation = Relation.CONTEXT
        if verified.reliability == Reliability.WEAK:
            votes.add(result)
            relation = Relation.SUPPORTS if result == "pass" else Relation.CONTRADICTS
        evidence.append({**record, "source": "buyer attestation", "kind": NodeKind.ATTESTATION,
                         "relation": relation, "verification": asdict(verified)})
    status = {frozenset({"pass"}): "supported", frozenset({"fail"}): "contradicted",
              frozenset({"pass", "fail"}): "conflict"}.get(frozenset(votes), "unverified")
    return finding(code, CHECKS[code], status, evidence)


def assess(product, checks, market=None, cap=None, today=None, *, prediction=None, as_of=None):
    as_of = as_of or (datetime.combine(today, time.max, timezone.utc) if today
                      else datetime.now(timezone.utc))
    material = product.get("is_complete")
    status, relation = {
        "1": ("supported", Relation.SUPPORTS), "-1": ("contradicted", Relation.CONTRADICTS),
    }.get(material, ("unverified", Relation.CONTEXT))
    source = product.get("listing_source")
    official = bool(source and source.get("sha256"))
    listing_verification = Verification(
        "matches_local_official_manifest" if official else "provided_listing",
        "listing_materials", "listing_day_snapshot", "known_flag" if material in {"1", "-1"} else "missing",
        (Reliability.STRONG if official else Reliability.WEAK)
        if relation != Relation.CONTEXT else Reliability.UNAVAILABLE,
    )
    claims = [finding("materials", "Listing materials are marked complete", status, [{
        "source": source or "provided listing", "field": "is_complete", "value": material,
        "kind": NodeKind.LISTING, "relation": relation, "verification": asdict(listing_verification),
    }])]
    claims.extend(attestation_finding(code, records, product.get("item_id"), as_of)
                  for code, records in checks.items())
    statuses = {claim["status"] for claim in claims}
    eligibility = ("reject" if "contradicted" in statuses else
                   "abstain" if statuses & {"unverified", "conflict"} else "allow")

    attributes = {key: product[key] for key in ("attr_vals", "cate_code", "shop_main_cate", "price")
                  if product.get(key)}
    claims.append(finding("listing_context", "Listing attributes", "context", [{
        "source": source or "provided listing", "kind": NodeKind.LISTING,
        "relation": Relation.CONTEXT, "value": attributes,
        "reliability": (Reliability.STRONG if official else Reliability.WEAK)
        if attributes else Reliability.UNAVAILABLE,
    }]))
    shop = product.get("shop_history")
    if shop and shop.get("batch") != product.get("listing_batch"):
        shop = None
    claims.append(finding("shop_context", "Shop evidence available at listing", "context", [{
        "source": product.get("shop_history_source"), "kind": NodeKind.SHOP, "relation": Relation.CONTEXT,
        "value": {"score_band": product.get("score_band"), "listing_batch_history": shop},
        "reliability": Reliability.STRONG if shop and product.get("shop_history_source") else Reliability.UNAVAILABLE,
    }]))

    decision = eligibility
    if market is not None or cap is not None:
        verified, percent, age = verify_market(market, product.get("shop_main_cate"), as_of)
        status = "context"
        relation = Relation.CONTEXT
        if cap is not None:
            if percent is None:
                status = "unverified"
            elif percent <= cap:
                status, relation = "supported", Relation.SUPPORTS
            else:
                status, relation = "contradicted", Relation.CONTRADICTS
            if eligibility == "allow":
                decision = {"supported": "allow", "contradicted": "reject", "unverified": "abstain"}[status]
        claim = finding("market", "US category CPI meets the buyer's price-risk limit"
                        if cap is not None else "US category price context", status, [{
                            **(market or {}), "kind": NodeKind.MARKET, "relation": relation,
                            "verification": asdict(verified), "recomputed_yoy_percent": percent,
                        }])
        claims.append({**claim, "age_days": age, "cap_percent": cap})

    reasons = [f"{claim['claim']} [{claim['status']}]" for claim in claims
               if claim["status"] != "context"]
    return {"schema_version": 2, "assessed_at": as_of.isoformat(), "product": {**product, "shop_history": shop},
            "claims": claims, "conclusion": decision, "eligibility": eligibility,
            "without_external": eligibility, "commercial_prediction": prediction,
            "decision_reasons": reasons,
            "uncertainty": "Listing checks and buyer policy only. Sales potential is unverified.",
            **export_graph(product, claims, decision, prediction)}
