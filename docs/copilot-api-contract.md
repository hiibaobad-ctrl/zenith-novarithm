# NOVARITHM AI Selection Copilot API Contract

Status: Proposed integration contract.
This endpoint is not yet implemented by the backend.

## Request

POST /api/copilot/query

Content-Type: application/json

{
  "product_id": "PRODUCT_ID",
  "question": "Why was this product recommended?"
}

## Response

{
  "answer": "Explanation based on the prediction and available evidence.",
  "evidence": [
    {
      "source_id": "SRC-001",
      "title": "Evidence source title",
      "url": "https://example.org/source",
      "published_at": "2026-12-01",
      "excerpt": "Relevant source passage",
      "verification_status": "verified"
    }
  ],
  "uncertainty": {
    "level": "medium",
    "reasons": ["Limited merchant history"]
  },
  "missing_information": ["Historical sales"],
  "trace_id": "TRACE-001"
}

## Requirements

- Never fabricate evidence or source URLs.
- Preserve product ID and prediction provenance.
- Distinguish verified, unverified and conflicting evidence.
- Return uncertainty and missing information.
- Preserve traceability through trace_id.
- Return HTTP errors when the service is unavailable.
- Do not silently substitute synthetic predictions.
