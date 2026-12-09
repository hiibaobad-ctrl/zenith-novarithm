# NOVARITHM AI Selection Copilot

The Copilot helps a buyer triage listing readiness, challenge a recommendation and record an exception. Run it from a terminal with the existing virtual environment.

```powershell
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
.venv/Scripts/python.exe -B -m novarithm.copilot --package $package
.venv/Scripts/python.exe -B -m novarithm.copilot --count
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

## Five-minute walkthrough

Select the US apparel item suggested at startup. Use **attributes**, **shop**, **explain** and **graph** to inspect the listing-day fields and decision. **market** refreshes the BLS observation. Use **cap PERCENT** only if the buyer has an explicit category price-risk limit. The graph displays the decision with and without that policy's external evidence. A fresh observation can change an otherwise eligible recommendation. An unavailable, stale or future observation triggers abstention when the cap matters.

For a disagreement, enter **challenge R09**, then enter **submit R09 fail REFERENCE_ID FINDING** if a real size-chart review shows a missing target-market chart. The recommendation moves from allow through abstain to reject on an otherwise eligible item. If a separate reviewer submits a contradictory attestation, the chart claim becomes conflicted and the Copilot abstains unless another confirmed blocker still warrants rejection. **override allow R09 REASON** records a buyer exception without changing the system's assessed recommendation.

Each scenario below uses a fresh eligible selection. These are rehearsal scripts and tested fixtures. Only enter a finding in a genuine evaluation session when the referenced evidence exists.

| Challenge | Independent evidence that warrants reopening the decision |
|---|---|
| R02 image specifications | Image QA ticket documents dimensions or background failing the category checklist. |
| R03 category mismatch | Catalog review matches the supplied attributes to a different category. |
| R05 duplicate assortment | Internal assortment review documents an indistinguishable existing listing. |
| R07 required certification | A market-specific compliance review documents a required certificate missing from the submission. |
| R09 target-market sizing | Listing QA records the missing market-specific sizing chart. |

## Rules and evidence collection

Official README §8 defines an optional tie-breaker worth up to 10 points. The four rubric dimensions are usefulness (3), evidence chain (3), use of external data (2), and honesty and engineering (2). Three judges use anchored 2/4/6 ratings and the median. Unsupported assertions cap the corresponding item at 40%. Judges should be able to complete a decision in five minutes. Required artifacts are the runnable demo, one-page product brief, evidence-chain log, AI and data compliance statement, and process record with at least one falsified hypothesis.

The append-only JSONL log defaults to ignored logs/copilot.jsonl. Each assessed turn records the session, UTC time, input, previous decision, claim graph, override and reversal status. Every retrieval attempt records its query, endpoint, UTC retrieval time, observation period, exact returned index rows where available, temporal rationale and associated market claim. The FRED CSV endpoint does not provide an observation-specific publication date, so the field is null. Do not treat observation month as publication date.

Collect at least 20 real interactions, including five disagreement follow-ups with allow-to-reject or reject-to-allow changes. Use the counter to track candidate turns, successful lookups and reversals. Verify the underlying sessions, source references and eligibility before export. Terminal input is tagged as human and piped input as fixture. These tags are operational labels and require human verification. Use one writer per log file. Do not enter personal details or proprietary document contents in the evidence prompt.

## AI and data statement

The prototype uses deterministic claim rules, a a deterministic natural-language intent router and explicit commands and a public FRED CSV download of BLS series. It has no generative model, model prompt, API key or per-token fees. Network calls send an allowlisted category series ID only. CPI measures category price change, so it supports a buyer-defined price-risk check. This release does not estimate product demand, sales or ranking from CPI. The freshness limit is an explicit prototype choice of 100 days from the observation month start. Use it for live exercises on anonymized items, whose batches have no public calendar alignment.

The official main table supplies listing attributes. The published exercise baseline and attribution fields appear as historical context for matching train rows, and the audit dictionary supplies reason descriptions. Historical human disagreements are used only as aggregate reason-code counts. Human outcomes, baseline verdicts and tier labels cannot vote in the assessment. Public items have no supplied baseline attribution. Buyer attestations form a claim-level evidence record but still require human source verification. Conflict detection applies to opposing attestations for the same supported check. The current BLS method uses a single series per category and does not infer cross-source contradictions.

The prediction engine has no dependency on this package. No competition product identifier or item outcomes are sent to FRED.

## Process record

We tested whether a disagreement alone could justify a definite new decision. The unsupported-claim test produced abstention, and opposite attestations produced a conflict. The demo requires an attested audit finding for a reversal and preserves the underlying references. This is an engineering falsification with deterministic fixtures. Operational value and external generalization remain open until real sessions are collected.


Live verification retrieved the BLS footwear CPI series through FRED on December 8, 2026 UTC. The newest observation was October 2026. The newest complete year-over-year pair was September 2026 and September 2025 (154.506 and 149.463), yielding +3.37%. The direct BLS endpoint returned an HTTP error in this environment. A regression test covers the missing comparison month, and the graph retains both the latest available date and the date used for the decision. The live provider probe and an official-package CLI rehearsal were verification work and contributed zero real interactions.


## E008 evidence and decisions

Try “Please review H-000114,” “Why did you recommend it?”, “Check the size chart,” “New evidence: fail QA-9 The chart omits US sizes,” “Show contradictions,” or “Can you reassess this item?” The CLI uses a bounded intent router and prints supported commands when a request falls outside that vocabulary. The evidence submission requires a reference ID and a finding. The example is a rehearsal. Use a genuine audit reference and finding for human evidence collection.

The version 2 graph includes typed product, listing-attribute, listing-batch shop history, claim, market observation, buyer attestation, prediction and recommendation nodes. The CLI matches source tables against the local organizer manifest and uses only the selected listing batch's shop history. For external evidence the verifier checks the allowlisted endpoint, series and US category, event and retrieval timing, and recomputes the percentage from exact cited rows. Buyer evidence must match the active item and reason, carry a timestamp and include a reference and a structured pass/fail result. Duplicate reference and result pairs count once, with no accumulated confidence. Conflicting pass/fail evidence makes the claim unresolved. Missing evidence stays unavailable.

Manifest-matched listing and shop facts can be strong for their stated scope. Buyer attestations and valid macro observations are weak. The latter can affect an explicit buyer price-risk screen, independently of listing eligibility. A confirmed listing blocker takes precedence over an unresolved check. Buyer overrides are separately logged and never alter the underlying eligibility or prediction.

### Prediction interface

Supply a frozen UTF-8 engine output with exactly the columns item_id,score,decision. The optional adapter accepts a unique item ID, a finite score between 0 and 1 and an official decision value. Run the Copilot with **--predictions PATH --trained-through B05** for an artifact generated by the existing predictor with B01–B05 training input. The adapter displays only records whose target listing batch is strictly later than the declared training cutoff. The trace identifies the source filename and SHA-256. The cutoff is operator-declared, so retain the training-data provenance with the artifact.

The current E001 score is normalized expected tier gain. The engine's cost-based decision and score are displayed as an independent commercial prediction, with no effect on the Copilot's eligibility checks. Model feature-level attributions are available only where the separate historical practice baseline supplies them. There is no path from Copilot evidence or override logs to engine inputs.

### Verification limits

A matching manifest verifies consistency with the local official package. A matching external endpoint and recalculated statistic verify the application's provenance and consistency checks. Neither provides a signed historical snapshot. FRED omits observation-specific publication dates and may revise values. Temporal checks support live assessments and recorded evidence availability, with no claim of historical vintage reconstruction. Buyer evidence is a scoped attestation and requires human review of the cited artifact. The CPI series is selected from broad official shop categories, so category price context has limited relevance to individual products. The CLI supports a bounded set of English buyer intents. It does not use an LLM or infer audit facts from unrestricted prose.

Noninteractive rehearsals use a separate default fixture log. Only terminal sessions are tagged as human candidates, and final competition counts require human adjudication.

## E009 web workspace

Run from the repository root in PowerShell. Use the sibling official package directory and generate a fresh public-mode artifact. The loopback server uses Python 3.11's standard library and browser-native HTML, CSS and JavaScript.

```powershell
$package = (Get-ChildItem ../NOVARITHM_O1 -Directory)[0].FullName
New-Item -ItemType Directory -Force logs/e009-demo | Out-Null
.venv/Scripts/python.exe -B (Join-Path $package make_local_datadir.py) --src $package --out logs/e009-demo/data --mode public
.venv/Scripts/python.exe -B predict.py --data-dir logs/e009-demo/data --out logs/e009-demo/submission.csv --dashboard-details logs/e009-demo/details.json
.venv/Scripts/python.exe -B (Join-Path $package validate_submission.py) --pred logs/e009-demo/submission.csv --items logs/e009-demo/data/test.csv
.venv/Scripts/python.exe -B -m novarithm.web --package $package --predictions logs/e009-demo/submission.csv --details logs/e009-demo/details.json --trained-through B05
```

Open http://127.0.0.1:8765/. Use **Discover products** to search the 3,000 public listings or filter by category. Select a product, ask why it received its recommendation, or open **Evidence graph** to inspect individual edges, confidence and provenance. The **Overrides** tab has a separate record of the current session's buyer decisions. Train and hidden records are excluded from the dashboard discovery population.

For a rehearsal select a listing with initial eligibility Allow, for example H-000114, open the size-chart check and submit a clearly labeled fixture as a failed check. Inspect the revised recommendation, then introduce an opposing finding to see a contradiction and abstention. Rehearsal turns are excluded from competition counts.

For real evaluation, launch with **--mode human** and use genuine participants and source references. After stopping the server, review the sequence numbers and records in ignored **logs/e009-human.jsonl**. Confirm the interaction and, where applicable, the disagreement, source evidence and directional reversal. Append a review for each qualifying sequence with:

```powershell
.venv/Scripts/python.exe -B -m novarithm.web --mode human --verify SEQUENCE --note "REVIEWER RATIONALE" --evidence-result RESULT --usefulness RATING --assessment "PARTICIPANT WORDS"
```

Replace the placeholders with the actual review data. Repeated reviews of one sequence do not increase the count. The journal stores initial and revised recommendations, challenge, new evidence, the claim responsible for the change, and separate overrides. See [Architecture](ARCHITECTURE.md) for the interfaces and verification limits.

## E010 reviewer checklist

Run human sessions on a separate human-mode journal. After the session, stop the server and list pending turns:

```powershell
.venv/Scripts/python.exe -B -m novarithm.web --mode human --review-queue
```

For each candidate, confirm a real participant completed a substantive turn. Compare the journal's initial assessment, challenge, evidence reference, revised assessment and rationale with the actual interaction. Inspect the referenced buyer artifact or retrieved source. If the turn legitimately overturned an initial allow or reject, append the review with **--confirm-reversal** as well as the E011 review fields below. A generic review earns no reversal credit. A buyer override, an abstention, or a scripted exercise does not qualify as a genuine overturn. Use one writer and retain the original journal with its verification records.

## E011 participant assessment and evidence review

Run the web workspace in human mode only for genuine sessions. Let the participant select a listing and ask their own question. If they disagree, have them record the reason and cite independent, predecision evidence. Do not suggest an outcome. After the turn ask how useful the answer was for their decision, on a scale of 1 (unusable) to 5 (ready to act), and record their own wording without identifying information. A participant can use the tool without turning a recommendation over.

Stop the server before adjudication. Read the review queue and open the recorded graph and source references in the journal. Classify the introduced evidence as verified, unverified, contradicted, or not applicable where no evidence was introduced. Append the review with the selected sequence, evidence result, usefulness rating and participant assessment. Example syntax with placeholders:

```powershell
.venv/Scripts/python.exe -B -m novarithm.web --mode human --review-queue
.venv/Scripts/python.exe -B -m novarithm.web --mode human --verify SEQUENCE --note "REVIEWER RATIONALE" --evidence-result RESULT --usefulness RATING --assessment "PARTICIPANT WORDS"
```

Append **--confirm-reversal** only when the cited artifact supports an actual directional change following a genuine disagreement. The command requires a verified evidence result and a recorded initial decision, challenge, evidence, revised decision and rationale. Repeat reviews do not create extra interactions. For export, preserve the original hash chain and keep rehearsal records out of the human evidence package.
