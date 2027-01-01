"""Append-only, independently auditable evidence log for one server process."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from threading import Lock


def digest(event):
    return hashlib.sha256(json.dumps(event, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class Journal:
    def __init__(self, path, mode):
        self.path = Path(path)
        self.mode = mode
        self.lock = Lock()
        self.events = []
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                record = json.loads(line)
                checksum = record.pop("digest")
                if (record["previous_digest"] != self.tail or checksum != digest(record)
                        or record["mode"] != mode or record["sequence"] != len(self.events) + 1):
                    raise ValueError("Interaction log failed integrity or mode validation.")
                self.events.append({**record, "digest": checksum})

    @property
    def tail(self):
        return self.events[-1]["digest"] if self.events else None

    def append(self, event):
        with self.lock:
            record = {**event, "sequence": len(self.events) + 1, "mode": self.mode,
                      "time": datetime.now(timezone.utc).isoformat(), "previous_digest": self.tail}
            record["digest"] = digest(record)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
                file.flush()
                os.fsync(file.fileno())
            self.events.append(record)
            return record["sequence"]

    def counts(self):
        with self.lock:
            reviews = {event["target"]: event for event in self.events if event["kind"] == "verification"}
            turns = [event for event in self.events if event["kind"] != "verification"]
            accepted = [event for event in turns if event["sequence"] in reviews]
            confirmed = {target for target, review in reviews.items()
                         if review.get("confirmed_reversal") is True and review.get("evidence_result") == "verified"}
            return {"verified": len(accepted),
                    "reversals": sum(event.get("overturned", False) and event["sequence"] in confirmed for event in accepted),
                    "pending": len(turns) - len(accepted) if self.mode == "human" else 0,
                    "rehearsal": len(turns) if self.mode == "rehearsal" else 0}

    def verify(self, sequence, note, *, usefulness, assessment, evidence_result, confirm_reversal=False):
        if self.mode != "human" or not note.strip():
            raise ValueError("Verification requires a human log and an adjudication note.")
        if not 1 <= sequence <= len(self.events) or self.events[sequence - 1]["kind"] == "verification":
            raise ValueError("Select an existing interaction sequence.")
        event = self.events[sequence - 1]
        if usefulness not in {1, 2, 3, 4, 5} or not assessment.strip():
            raise ValueError("Record the participant's usefulness rating (1–5) and assessment.")
        if evidence_result not in {"verified", "unverified", "contradicted", "not_applicable"}:
            raise ValueError("Record an evidence verification result.")
        if (event.get("introduced") or event.get("retrieval_attempt")) and evidence_result == "not_applicable":
            raise ValueError("Review the evidence introduced in this turn.")
        if confirm_reversal and not (
            evidence_result == "verified" and event.get("overturned") and {event.get("initial"), event.get("revised")} == {"allow", "reject"}
            and event.get("challenge") and event.get("introduced") and event.get("reason")
        ):
            raise ValueError("This turn does not record a complete directional reversal.")
        self.append({"kind": "verification", "target": sequence, "note": note,
                     "confirmed_reversal": confirm_reversal, "evidence_result": evidence_result,
                     "usefulness": usefulness, "participant_assessment": assessment})

    def reviewer_queue(self):
        with self.lock:
            verified = {event["target"] for event in self.events if event["kind"] == "verification"}
            fields = ("sequence", "time", "item", "kind", "initial", "question", "challenge",
                      "introduced", "revised", "overturned", "reason", "retrieval_attempt")
            pending = []
            for event in self.events:
                if self.mode != "human" or event["kind"] == "verification" or event["sequence"] in verified:
                    continue
                claims = event.get("graph", {}).get("claims", [])
                sources = {"external_market": [], "buyer_assertions": []}
                for claim in claims:
                    for evidence in claim["evidence"]:
                        kind = evidence.get("kind")
                        if kind == "market_observation":
                            sources["external_market"].append(evidence)
                        elif kind == "buyer_attestation":
                            sources["buyer_assertions"].append(evidence)
                pending.append({**{key: event.get(key) for key in fields}, "sources": sources})
            return pending
