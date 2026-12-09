import { useMemo, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { Crosshair, Filter, Info, Sparkles } from "lucide-react";
import "./OpportunityMap.css";

type Category = "Apparel" | "Accessories" | "Footwear" | "Bags";

type Opportunity = {
  id: string;
  name: string;
  category: Category;
  evidence: number;
  opportunity: number;
  uncertainty: number;
  tier: string;
};

const data: Opportunity[] = [
  { id: "NV-101", name: "Minimalist Shoulder Bag", category: "Bags", evidence: 88, opportunity: 92, uncertainty: 22, tier: "S" },
  { id: "NV-102", name: "Relaxed Knit Sweater", category: "Apparel", evidence: 74, opportunity: 84, uncertainty: 31, tier: "A" },
  { id: "NV-103", name: "Classic Running Sneakers", category: "Footwear", evidence: 48, opportunity: 79, uncertainty: 72, tier: "A" },
  { id: "NV-104", name: "Linen Wide-leg Trousers", category: "Apparel", evidence: 82, opportunity: 68, uncertainty: 25, tier: "B" },
  { id: "NV-105", name: "Statement Hair Clips", category: "Accessories", evidence: 23, opportunity: 87, uncertainty: 89, tier: "A" },
  { id: "NV-106", name: "Structured Mini Tote", category: "Bags", evidence: 65, opportunity: 74, uncertainty: 48, tier: "A" },
  { id: "NV-107", name: "Everyday Basic T-shirt", category: "Apparel", evidence: 92, opportunity: 43, uncertainty: 16, tier: "C" },
  { id: "NV-108", name: "Platform Sandals", category: "Footwear", evidence: 36, opportunity: 57, uncertainty: 76, tier: "B" },
  { id: "NV-109", name: "Layered Necklace Set", category: "Accessories", evidence: 19, opportunity: 63, uncertainty: 91, tier: "B" },
  { id: "NV-110", name: "Oversized Denim Jacket", category: "Apparel", evidence: 79, opportunity: 76, uncertainty: 29, tier: "A" },
  { id: "NV-111", name: "Canvas Weekend Bag", category: "Bags", evidence: 56, opportunity: 38, uncertainty: 61, tier: "C" },
  { id: "NV-112", name: "Retro Court Shoes", category: "Footwear", evidence: 31, opportunity: 91, uncertainty: 86, tier: "S" },
  { id: "NV-113", name: "Pearl Hairband", category: "Accessories", evidence: 68, opportunity: 51, uncertainty: 43, tier: "B" },
  { id: "NV-114", name: "Tailored Blazer", category: "Apparel", evidence: 96, opportunity: 28, uncertainty: 12, tier: "D" },
];

const colors: Record<Category, string> = {
  Apparel: "#ff654f",
  Accessories: "#eab66f",
  Footwear: "#a99af7",
  Bags: "#ee91b0",
};

const categories = ["All", "Apparel", "Accessories", "Footwear", "Bags"] as const;

const x = (value: number) => 65 + value * 6.35;
const y = (value: number) => 20 + (100 - value) * 2.85;

export default function OpportunityMap() {
  const [category, setCategory] = useState<string>("All");
  const [selectedId, setSelectedId] = useState("NV-101");
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  const filtered = useMemo(
    () => data.filter(item => category === "All" || item.category === category),
    [category]
  );

  const selected = filtered.find(item => item.id === selectedId) ?? filtered[0];

  return (
    <section className="opportunity-panel">
      <div className="opportunity-header">
        <div>
          <div className="opportunity-kicker">
            <span className="opportunity-kicker-dot" />
            OPPORTUNITY DISCOVERY ENGINE
          </div>
          <h2>Opportunity Intelligence Map</h2>
          <p>Explore the relationship between evidence completeness and estimated opportunity.</p>
        </div>
        <div className="opportunity-demo-label">
          <span /> SYNTHETIC DEMO
        </div>
      </div>

      <div className="opportunity-controls">
        <div className="opportunity-filters">
          <Filter size={14} />
          {categories.map(item => (
            <button
              key={item}
              className={category === item ? "op-filter active" : "op-filter"}
              onClick={() => setCategory(item)}
            >
              {item}
            </button>
          ))}
        </div>
        <div className="opportunity-count">
          {filtered.length} products
        </div>
      </div>

      <div className="opportunity-layout">
        <div className="opportunity-chart">
          <div className="opportunity-chart-caption">
            <span>OPPORTUNITY LANDSCAPE</span>
            <span>14 SYNTHETIC RECORDS</span>
          </div>

          <svg
            className="opportunity-svg"
            viewBox="0 0 760 365"
            role="img"
            aria-label="Interactive product opportunity scatter plot. Horizontal axis shows evidence completeness and vertical axis shows estimated opportunity."
          >
            <defs>
              <linearGradient id="highZone" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ff654f" stopOpacity=".10" />
                <stop offset="100%" stopColor="#ff654f" stopOpacity=".015" />
              </linearGradient>
              <radialGradient id="bubbleGlow">
                <stop offset="0%" stopColor="#ff654f" stopOpacity=".2" />
                <stop offset="100%" stopColor="#ff654f" stopOpacity="0" />
              </radialGradient>
            </defs>

            <rect x="65" y="20" width="317.5" height="142.5" fill="#ff654f" opacity=".035" />
            <rect x="382.5" y="20" width="317.5" height="142.5" fill="url(#highZone)" />
            <rect x="65" y="162.5" width="317.5" height="142.5" fill="#eab66f" opacity=".025" />

            {[0, 25, 50, 75, 100].map(value => (
              <g key={value}>
                <line
                  x1="65" y1={y(value)} x2="700" y2={y(value)}
                  stroke="#34343a" strokeDasharray="3 6"
                />
                <line
                  x1={x(value)} y1="20" x2={x(value)} y2="305"
                  stroke="#34343a" strokeDasharray="3 6"
                />
                <text x="52" y={y(value) + 4} fill="#85858e" fontSize="10" textAnchor="end">
                  {value}
                </text>
                <text x={x(value)} y="324" fill="#85858e" fontSize="10" textAnchor="middle">
                  {value}
                </text>
              </g>
            ))}

            <line x1="382.5" y1="20" x2="382.5" y2="305" stroke="#64616a" strokeDasharray="5 5" opacity=".7"/>
            <line x1="65" y1="162.5" x2="700" y2="162.5" stroke="#64616a" strokeDasharray="5 5" opacity=".7"/>

            <text x="78" y="39" fill="#eab66f" fontSize="9" opacity=".85" letterSpacing="1">HIGH OPPORTUNITY / LOW EVIDENCE</text>
            <text x="395" y="39" fill="#ff8878" fontSize="9" opacity=".9" letterSpacing="1">STRONGER SUPPORT</text>
            <text x="78" y="290" fill="#85858e" fontSize="9" letterSpacing="1">MORE UNCERTAIN</text>

            <text x="382" y="355" fill="#a1a1aa" fontSize="11" textAnchor="middle">
              EVIDENCE COMPLETENESS →
            </text>
            <text
              x="14" y="163"
              fill="#a1a1aa"
              fontSize="11"
              textAnchor="middle"
              transform="rotate(-90 14 163)"
            >
              ESTIMATED OPPORTUNITY →
            </text>

            <AnimatePresence mode="popLayout">
              {filtered.map((item, index) => {
                const isSelected = selectedId === item.id;
                const isHovered = hoveredId === item.id;
                const radius = 7 + item.uncertainty * 0.17;

                return (
                  <motion.g
                    key={item.id}
                    initial={{ opacity: 0, scale: 0 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0 }}
                    transition={{ duration: .32, delay: index * .025 }}
                    style={{ transformBox: "fill-box", transformOrigin: "center" }}
                  >
                    {(isSelected || isHovered) && (
                      <motion.circle
                        cx={x(item.evidence)}
                        cy={y(item.opportunity)}
                        r={radius + 12}
                        fill="url(#bubbleGlow)"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                      />
                    )}

                    <motion.circle
                      cx={x(item.evidence)}
                      cy={y(item.opportunity)}
                      r={radius}
                      fill={colors[item.category]}
                      fillOpacity={isSelected || isHovered ? .95 : .65}
                      stroke={colors[item.category]}
                      strokeWidth={isSelected ? 2.5 : 1}
                      strokeOpacity={isSelected ? 1 : .65}
                      animate={{
                        r: isSelected || isHovered ? radius + 3 : radius,
                        fillOpacity: isSelected || isHovered ? .95 : .65,
                      }}
                      transition={{ duration: .2 }}
                      onMouseEnter={() => setHoveredId(item.id)}
                      onMouseLeave={() => setHoveredId(null)}
                      onClick={() => setSelectedId(item.id)}
                      style={{ cursor: "pointer" }}
                      role="button"
                      tabIndex={0}
                      aria-label={`${item.name}, opportunity ${item.opportunity}, evidence ${item.evidence}`}
                      onKeyDown={event => {
                        if (event.key === "Enter" || event.key === " ") {
                          setSelectedId(item.id);
                        }
                      }}
                    />
                    {isSelected && (
                      <motion.circle
                        cx={x(item.evidence)}
                        cy={y(item.opportunity)}
                        r={radius + 7}
                        fill="none"
                        stroke={colors[item.category]}
                        strokeWidth="1"
                        strokeDasharray="3 4"
                        initial={{ opacity: 0, scale: .7 }}
                        animate={{ opacity: .8, scale: 1 }}
                      />
                    )}
                  </motion.g>
                );
              })}
            </AnimatePresence>
          </svg>

          <div className="opportunity-legend">
            {Object.entries(colors).map(([name, color]) => (
              <div key={name}>
                <span style={{ background: color }} />
                {name}
              </div>
            ))}
            <div className="uncertainty-legend">
              <span className="uncertainty-small" />
              <span className="uncertainty-large" />
              Bubble size = uncertainty
            </div>
          </div>
        </div>

        <aside className="opportunity-inspector">
          <div className="inspector-heading">
            <span>PRODUCT INSPECTOR</span>
            <Crosshair size={15} />
          </div>

          <AnimatePresence mode="wait">
            {selected && (
              <motion.div
                key={selected.id}
                className="inspector-content"
                initial={{ opacity: 0, y: 9 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -7 }}
                transition={{ duration: .2 }}
              >
                <div
                  className="inspector-product-icon"
                  style={{ color: colors[selected.category], background: `${colors[selected.category]}18` }}
                >
                  <Sparkles size={23} />
                </div>
                <div className="inspector-id">{selected.id}</div>
                <h3>{selected.name}</h3>
                <span className="inspector-category">{selected.category}</span>

                <div className="inspector-metrics">
                  <div>
                    <span>Opportunity</span>
                    <strong>{selected.opportunity}<small>/100</small></strong>
                    <div className="inspector-progress">
                      <i style={{ width: `${selected.opportunity}%`, background: "#ff654f" }} />
                    </div>
                  </div>
                  <div>
                    <span>Evidence</span>
                    <strong>{selected.evidence}<small>/100</small></strong>
                    <div className="inspector-progress">
                      <i style={{ width: `${selected.evidence}%`, background: "#58d6b1" }} />
                    </div>
                  </div>
                  <div>
                    <span>Uncertainty</span>
                    <strong>{selected.uncertainty}<small>/100</small></strong>
                    <div className="inspector-progress">
                      <i style={{ width: `${selected.uncertainty}%`, background: "#eab66f" }} />
                    </div>
                  </div>
                </div>

                <div className="inspector-tier">
                  <span>Illustrative tier</span>
                  <strong>{selected.tier}</strong>
                </div>

                <div className="inspector-insight">
                  <Info size={14} />
                  {selected.evidence < 40
                    ? "Sparse evidence: the opportunity signal requires additional validation."
                    : selected.uncertainty > 65
                    ? "Elevated uncertainty: additional information could change this assessment."
                    : "Relatively stronger evidence coverage in this demonstration."}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </aside>
      </div>

      <div className="opportunity-footer">
        <span>Illustrative coordinates · Not model predictions</span>
        <span>Bubble area represents uncertainty level</span>
      </div>
    </section>
  );
}
