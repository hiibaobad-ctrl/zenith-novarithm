import { useState } from "react";
import type { productTurn, TurnInput } from "../services/novarithm";

type Assessment = Awaited<ReturnType<typeof productTurn>>;

export default function EvidenceReview({ assessment, busy, onTurn }: {
  assessment: Assessment; busy: boolean; onTurn: (input: TurnInput) => Promise<boolean>;
}) {
  const [choice, setChoice] = useState("");
  const [reference, setReference] = useState("");
  const [excerpt, setExcerpt] = useState("");
  const [result, setResult] = useState<"pass" | "fail">("pass");
  const valid = reference.trim().length >= 3 && excerpt.trim().length >= 8;
  const active = assessment.checks.find(check => check.code === assessment.active);
  return <details className="snapshot">
    <summary>Review listing evidence</summary>
    <form className="override-form" onSubmit={event => {
      event.preventDefault();
      if (choice) void onTurn({ action: "challenge", code: choice });
    }}>
      <label>Check to investigate
        <select value={choice} onChange={event => setChoice(event.target.value)} required>
          <option value="">Choose a check</option>
          {assessment.checks.map(check => <option value={check.code} key={check.code}>{check.name}</option>)}
        </select>
      </label>
      <button className="filter-button" disabled={busy || !choice}>Open check</button>
    </form>
    <p>{active ? `Active: ${active.name}. Review available records below.` : "Choose a check before adding a finding."}</p>
    <form className="override-form" onSubmit={async event => {
      event.preventDefault();
      if (!active || busy || !valid) return;
      if (await onTurn({ action: "submit", code: active.code, result, reference: reference.trim(), excerpt: excerpt.trim() })) {
        setReference(""); setExcerpt("");
      }
    }}>
      <p>Use an authorized same-listing record. Keep an open check unresolved if you cannot verify a finding. Conflicts arise from opposing recorded findings.</p>
      <label>Finding
        <select value={result} onChange={event => setResult(event.target.value === "fail" ? "fail" : "pass")}>
          <option value="pass">Pass</option><option value="fail">Fail</option>
        </select>
      </label>
      <label>Source reference<input value={reference} onChange={event => setReference(event.target.value)} minLength={3} maxLength={120} required /></label>
      <label>Relevant excerpt<textarea value={excerpt} onChange={event => setExcerpt(event.target.value)} minLength={8} maxLength={1000} required /></label>
      <button className="filter-button" disabled={busy || !active || !valid}>Submit and reassess</button>
      {active && !valid && <small>Enter a reference and a relevant excerpt to enable submission.</small>}
    </form>
    {assessment.previous && <p aria-live="polite">{assessment.previous.toUpperCase()} → {assessment.conclusion.toUpperCase()}. {assessment.changeReason}</p>}
  </details>;
}
