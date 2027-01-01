"""Adapter for the frontend's single-question contract."""


def query(workspace, product_id, question):
    if not product_id or not question or not question.strip():
        raise ValueError("Provide product_id and question.")
    token = workspace.open_session()
    try:
        workspace.turn(token, product_id, "select", {})
        result = workspace.turn(token, product_id, "chat", {"text": question})
    finally:
        workspace.sessions.pop(token)
    trace = result["trace"]
    evidence = []
    for claim in trace["claims"]:
        for index, record in enumerate(claim["evidence"]):
            status = record.get("verification", {})
            verified = (status.get("authenticity") == "matches_local_official_manifest"
                        or (status.get("authenticity") == "matched_endpoint"
                            and status.get("consistency") == "recomputed"
                            and status.get("temporal_validity") == "current"
                            and status.get("relevance") == "matched_us_category"
                            and status.get("reliability") != "unavailable"))
            excerpt = record.get("excerpt")
            evidence.append({
                "source_id": f"{claim['id']}:evidence:{index}", "title": claim["claim"],
                "url": record.get("url"), "published_at": record.get("publication_date"),
                "excerpt": excerpt if isinstance(excerpt, str) else None,
                "verification_status": ("conflicting" if claim["status"] == "conflict"
                                        else "verified" if verified else "unverified"),
                "kind": record["kind"], "relation": record["relation"],
                "verification": status, "observed_at": record.get("event_date"),
                "retrieved_at": record.get("retrieved_at"), "source_record": record,
            })
    missing = [claim["claim"] for claim in trace["claims"] if claim["status"] == "unverified"]
    return {"answer": result["messages"][-1]["reply"], "evidence": evidence,
            "uncertainty": {"level": "unknown", "reasons": [trace["uncertainty"]]},
            "missing_information": missing, "trace_id": str(result["sequence"]),
            "prediction": trace["commercial_prediction"], "trace": trace,
            "synthetic": workspace.synthetic}
