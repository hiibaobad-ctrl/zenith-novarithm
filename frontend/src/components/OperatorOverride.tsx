import { useState } from "react";
import type { OverrideRequest, productTurn } from "../services/novarithm";

type Assessment = Awaited<ReturnType<typeof productTurn>>;
export type OverrideOrigins = Record<number, Assessment["initial"]>;

type Props = {
  assessment?: Assessment;
  origins: OverrideOrigins;
  busy: boolean;
  engineDecision?: string;
  onReview: () => Promise<boolean>;
  onOverride: (request: OverrideRequest) => Promise<boolean>;
};

export default function OperatorOverride({ assessment, origins, busy, engineDecision, onReview, onOverride }: Props) {
  const [decision, setDecision] = useState<OverrideRequest["decision"]>("allow");
  const [code, setCode] = useState("");
  const [text, setText] = useState("");

  return (
    <section className="copilot-tool" aria-label="Operator override">
      <h3>Decision review</h3>
      <p className="decision-baseline">Engine decision <strong>{engineDecision ?? "Unavailable"}</strong></p>
      {!assessment ? (
        <button className="filter-button" disabled={busy} onClick={() => void onReview()}>Review recommendation</button>
      ) : (
        <>
          <p>Current Copilot recommendation <strong>{assessment.conclusion.toUpperCase()}</strong></p>
          <form className="override-form" onSubmit={async event => {
            event.preventDefault();
            if (busy || !assessment.reasons.some(reason => reason.code === code) || !text.trim()) return;
            if (await onOverride({ action: "override", decision, code, text: text.trim() })) setText("");
          }}>
            <label>Override decision
              <select value={decision} onChange={event => setDecision(event.target.value === "reject" ? "reject" : "allow")}>
                <option value="allow">Allow</option>
                <option value="reject">Reject</option>
              </select>
            </label>
            <label>Reason code
              <select required value={code} onChange={event => setCode(event.target.value)}>
                <option value="">Choose a reason</option>
                {assessment.reasons.map(reason => (
                  <option key={reason.code} value={reason.code}>{reason.code} · {reason.name}</option>
                ))}
              </select>
            </label>
            <label>Explanation
              <textarea required maxLength={1500} value={text} onChange={event => setText(event.target.value)} />
            </label>
            <button className="filter-button" disabled={busy || !code || !text.trim()}>Record override</button>
          </form>
          <h4>Session audit history</h4>
          {assessment.overrides.length === 0 ? <p>No recorded overrides in this session.</p> : (
            <ol className="copilot-records audit-timeline">
              {assessment.overrides.map((entry, index) => (
                <li className="chat-evidence-card" key={index}>
                  <strong>{origins[index]?.toUpperCase() ?? "Original unavailable"} → {entry.decision.toUpperCase()} · {entry.code}</strong>
                  <time dateTime={entry.recordedAt}>{entry.recordedAt}</time>
                  <p>{entry.rationale}</p>
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </section>
  );
}
