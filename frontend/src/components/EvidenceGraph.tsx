import { useState } from "react";
import { Minus, Plus, RotateCcw } from "lucide-react";
import type { productTurn } from "../services/novarithm";

type Assessment = Awaited<ReturnType<typeof productTurn>>;
type GraphNode = Assessment["graph"]["nodes"][number];

function textValue(value: unknown) {
  return typeof value === "string" && value.trim() ? value : undefined;
}

function nodeLabel(node: GraphNode) {
  if (node.kind === "product") return textValue(node.data.item_id) ?? "Product";
  if (node.kind === "buyer_attestation") return textValue(node.data.reference) ?? "Buyer attestation";
  return textValue(node.data.statement) ?? textValue(node.data.decision)?.toUpperCase() ??
    textValue(node.data.source) ?? node.kind.replaceAll("_", " ");
}

export function EvidenceNode({ node, assessment }: { node: GraphNode; assessment: Assessment }) {
  const source = assessment.evidence.find(evidence => evidence.source_id === node.id);
  const verification = Object.entries(node.data.verification ?? {}).filter(([, value]) => typeof value === "string");
  const reference = textValue(node.data.reference);
  return (
    <article className="chat-evidence-card">
      <strong>{source?.title ?? nodeLabel(node)}</strong>
      {source && <small>Verification: {source.verification_status ?? "unavailable"}</small>}
      {source?.url && <a href={source.url} target="_blank" rel="noopener noreferrer">Open source</a>}
      {reference && <small>Reference: {reference}</small>}
      {source?.excerpt && <p>{source.excerpt}</p>}
      {verification.map(([key, value]) => <small key={key}>{key.replaceAll("_", " ")}: {String(value).replaceAll("_", " ")}</small>)}
    </article>
  );
}

export default function EvidenceGraph({ assessment }: { assessment: Assessment }) {
  const { nodes, edges } = assessment.graph;
  const byId = new Map(nodes.map(node => [node.id, node]));
  const [focusedId, setFocusedId] = useState("");
  const [scale, setScale] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const focused = byId.get(focusedId);
  const columns = [
    nodes.filter(node => !["claim", "product", "recommendation"].includes(node.kind)),
    nodes.filter(node => node.kind === "claim"),
    nodes.filter(node => ["product", "recommendation"].includes(node.kind)),
  ];
  const coordinates = new Map(columns.flatMap((column, index) => column.map((node, row) =>
    [node.id, { x: 72 + index * 171, y: 34 + row * Math.min(44, 225 / Math.max(1, column.length - 1)) }] as const)));
  const adjacent = new Set(edges.filter(edge => edge.from === focusedId || edge.to === focusedId)
    .flatMap(edge => [edge.from, edge.to]));
  return (
    <section className="copilot-tool" aria-label="Evidence graph">
      <h3>Evidence graph</h3>
      <p>{assessment.uncertainty?.reasons.join(" ")}</p>
      <div className="graph-key"><span>Evidence</span><span>Claims</span><span>Assessment</span></div>
      <div className="graph-viewport">
        <div className="plot-controls" aria-label="Evidence graph zoom">
          <button aria-label="Zoom graph out" onClick={() => setScale(value => Math.max(.7, value - .15))}><Minus size={14}/></button>
          <button aria-label="Zoom graph in" onClick={() => setScale(value => Math.min(2, value + .15))}><Plus size={14}/></button>
          <button aria-label="Reset graph view" onClick={() => { setScale(1); setPan({ x: 0, y: 0 }); setFocusedId(""); }}><RotateCcw size={14}/></button>
        </div>
        <svg viewBox="0 0 490 288" aria-label="Directed evidence relationships"
          onPointerDown={event => { if (event.target === event.currentTarget) event.currentTarget.setPointerCapture(event.pointerId); }}
          onPointerMove={event => {
            if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
            const ratio = 490 / event.currentTarget.getBoundingClientRect().width;
            setPan(value => ({ x: value.x + event.movementX * ratio, y: value.y + event.movementY * ratio }));
          }}>
          <g transform={`translate(${pan.x} ${pan.y}) translate(245 144) scale(${scale}) translate(-245 -144)`}>
            {edges.map(edge => {
              const from = coordinates.get(edge.from);
              const to = coordinates.get(edge.to);
              if (!from || !to) return null;
              const active = edge.from === focusedId || edge.to === focusedId;
              const color = edge.relation === "contradicts" ? "#ff785f" : edge.relation === "supports" ? "#a4c7bb" : "#a69584";
              const middle = (from.x + to.x) / 2;
              return <path key={`${edge.from}:${edge.to}:${edge.relation}`} fill="none" stroke={color}
                strokeWidth={active ? 2.5 : 1} opacity={focusedId ? active ? 1 : .16 : .57}
                strokeDasharray={edge.relation === "contradicts" ? "4 3" : undefined}
                d={`M${from.x} ${from.y} C${middle} ${from.y}, ${middle} ${to.y}, ${to.x} ${to.y}`}>
                <title>{edge.relation.replaceAll("_", " ")}</title>
              </path>;
            })}
            {nodes.map(node => {
              const point = coordinates.get(node.id);
              if (!point) return null;
              const selected = focusedId === node.id;
              const label = nodeLabel(node);
              return <g key={node.id} className="evidence-point" role="button" tabIndex={0} aria-pressed={selected}
                aria-label={`${label}, ${textValue(node.data.status) ?? node.kind.replaceAll("_", " ")}`}
                opacity={!focusedId || adjacent.has(node.id) || selected ? 1 : .48}
                transform={`translate(${point.x} ${point.y})`} onClick={() => setFocusedId(node.id)}
                onKeyDown={event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); setFocusedId(node.id); } }}>
                <rect x="-64" y="-12" width="128" height="24" rx="4" fill={selected ? "#50312a" : "#21191b"}
                  stroke={selected || node.data.status === "conflict" ? "#ff785f" : "#6b504a"}/>
                <text x="0" y="3" textAnchor="middle" fill="#f2e9dd" fontSize="9">{label.length > 23 ? `${label.slice(0, 22)}…` : label}</text>
                <title>{label}</title>
              </g>;
            })}
          </g>
        </svg>
      </div>
      <p className="graph-instructions">Select a node to highlight its relationships. Drag the background to pan.</p>
      {focused && <details key={focused.id} open className="focused-node">
        <summary>{nodeLabel(focused)}{focused.data.status ? ` · ${String(focused.data.status)}` : ""}</summary>
        <EvidenceNode node={focused} assessment={assessment}/>
      </details>}

      {nodes.filter(node => node.kind === "claim").map(claim => (
        <section key={claim.id} className="graph-claim">
          <h4>{nodeLabel(claim)}</h4>
          <span className={`evidence-status ${claim.data.status === "conflict" ? "conflicting" : "unknown"}`}>
            {textValue(claim.data.status) ?? "Status unavailable"}
          </span>
          {edges.filter(edge => edge.to === claim.id && byId.get(edge.from)?.kind !== "product")
            .map(edge => {
              const source = byId.get(edge.from);
              if (!source) return null;
              return (
                <div className="graph-edge" key={`${edge.from}:${edge.relation}`}>
                  <span>{edge.relation.replaceAll("_", " ")} → {nodeLabel(claim)}</span>
                  <EvidenceNode node={source} assessment={assessment} />
                </div>
              );
            })}
        </section>
      ))}
      <details>
        <summary>All graph relationships</summary>
        <ul className="copilot-records">
          {edges.map(edge => {
            const from = byId.get(edge.from);
            const to = byId.get(edge.to);
            if (!from || !to) return null;
            return <li key={`${edge.from}:${edge.relation}:${edge.to}`}>
              {nodeLabel(from)} → {edge.relation.replaceAll("_", " ")} → {nodeLabel(to)}
            </li>;
          })}
        </ul>
      </details>
    </section>
  );
}

export function MarketResearch({ assessment, busy, onRetrieve }: {
  assessment?: Assessment;
  busy: boolean;
  onRetrieve: () => void;
}) {
  const observations = assessment?.graph.nodes.filter(node => node.kind === "market_observation") ?? [];
  return (
    <section className="copilot-tool" aria-label="Macro research">
      <h3>Macro research</h3>
      <p>Retrieve category-level US price context for the selected listing.</p>
      <button className="filter-button" disabled={busy} onClick={onRetrieve}>Retrieve category CPI</button>
      {assessment && observations.map(node => {
        const dates = [
          ["Observation date", node.data.event_date],
          ["Latest available observation", node.data.latest_available_date],
          ["Publication date", node.data.publication_date],
          ["Retrieved at", node.data.retrieved_at],
        ] as const;
        const percent = node.data.recomputed_yoy_percent;
        const series = textValue(node.data.query);
        const observations = Array.isArray(node.data.excerpt) && series ? node.data.excerpt.flatMap(row => {
          if (!row || typeof row !== "object" || typeof row[series] !== "string") return [];
          const value = Number(row[series]);
          const date = textValue(row.observation_date);
          return date && Number.isFinite(value) && value > 0 ? [{ date, value }] : [];
        }).sort((a, b) => a.date.localeCompare(b.date)) : [];
        const maximum = Math.max(1, ...observations.map(row => row.value));

        return (
          <section key={node.id} className="graph-claim">
            <EvidenceNode node={node} assessment={assessment} />
            {textValue(node.data.error) && <p role="status">{textValue(node.data.error)}</p>}
            {textValue(node.data.query) && <p>Series: {textValue(node.data.query)}</p>}
            {typeof percent === "number" && Number.isFinite(percent) && <p>Verified year-over-year change: {percent.toFixed(2)}%</p>}
            {observations.length > 1 && <div className="macro-comparison" aria-label="Cited CPI index observations">
              <strong>Cited CPI index observations</strong>
              {observations.map(row => <div key={row.date}><span>{row.date}</span>
                <meter min={0} max={maximum} value={row.value} aria-label={`CPI index on ${row.date}`}/><strong>{row.value.toFixed(3)}</strong>
              </div>)}
            </div>}
            <dl className="market-dates">
              {dates.map(([label, value]) => (
                <div key={label}><dt>{label}</dt><dd>{textValue(value) ?? "Unavailable"}</dd></div>
              ))}
            </dl>
            {textValue(node.data.temporal_rationale) && <p>{textValue(node.data.temporal_rationale)}</p>}
          </section>
        );
      })}
    </section>
  );
}
