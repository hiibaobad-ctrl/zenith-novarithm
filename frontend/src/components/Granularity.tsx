import { useState } from "react";
import { ArrowUpRight, Layers3 } from "lucide-react";

const layers = [
  ["Global", "Broad historical reference for sparse listings."],
  ["Category", "Product-category context when it is available."],
  ["Context", "Comparable category and fulfillment conditions."],
  ["Merchant", "Merchant-specific history when sufficient evidence exists."],
] as const;

export default function Granularity() {
  const [layer, setLayer] = useState(0);
  return <details className="granularity">
    <summary><Layers3 size={18}/><span>Explore evidence granularity<small>Architectural illustration</small></span><ArrowUpRight size={17}/></summary>
    <div className="granularity-body">
      <div className="layers" aria-label="Conceptual evidence levels">
        {layers.map(([name], index) => <button aria-pressed={layer === index} key={name} onClick={() => setLayer(index)}>{name}</button>)}
      </div>
      <div><h3>{layers[layer][0]}</h3><p>{layers[layer][1]}</p><p>Per-level contributions and reliability are unavailable in the current API.</p></div>
    </div>
  </details>;
}
