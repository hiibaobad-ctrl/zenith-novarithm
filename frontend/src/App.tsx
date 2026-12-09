
import { useMemo, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, Bell,
  CheckCircle2, ChevronDown, CircleHelp, Database,
  Filter, LayoutDashboard, Menu, Package,
  Search, Settings, ShieldCheck, Sparkles, TrendingUp,
  X, Zap
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer,
  Tooltip, XAxis, YAxis, PieChart, Pie, Cell
} from "recharts";
import "./App.css";
import OpportunityMap from "./components/OpportunityMap";
import { askCopilot, type CopilotEvidence, type CopilotResponse } from "./services/copilot";

type Product = {
  id: string;
  name: string;
  category: string;
  score: number;
  tier: string;
  decision: "ALLOW" | "REJECT";
  confidence: string;
  factors: string[];
};

type ChatMessage = {
  role: "assistant" | "user";
  text: string;
  evidence?: CopilotEvidence[];
  uncertainty?: CopilotResponse["uncertainty"];
  missingInformation?: string[];
  traceId?: string;
};

const products: Product[] = [
  {
    id: "NV-2048", name: "Minimalist Shoulder Bag",
    category: "Accessories", score: 0.94, tier: "S",
    decision: "ALLOW", confidence: "High",
    factors: ["Strong category demand", "Complete attributes", "Positive merchant history"]
  },
  {
    id: "NV-1932", name: "Relaxed Fit Knit Sweater",
    category: "Women's Clothing", score: 0.89, tier: "A",
    decision: "ALLOW", confidence: "High",
    factors: ["Seasonal alignment", "Good attribute coverage", "Category support"]
  },
  {
    id: "NV-2176", name: "Classic Running Sneakers",
    category: "Shoes", score: 0.82, tier: "A",
    decision: "ALLOW", confidence: "Medium",
    factors: ["Category demand", "Competitive price", "Limited shop history"]
  },
  {
    id: "NV-1884", name: "Linen Summer Trousers",
    category: "Women's Clothing", score: 0.71, tier: "B",
    decision: "ALLOW", confidence: "Medium",
    factors: ["Good product completeness", "Moderate historical support"]
  },
  {
    id: "NV-2251", name: "Decorative Hair Clip Set",
    category: "Accessories", score: 0.38, tier: "C",
    decision: "REJECT", confidence: "Medium",
    factors: ["Weak demand signals", "Limited supporting history"]
  },
  {
    id: "NV-2019", name: "Basic Canvas Tote",
    category: "Bags", score: 0.26, tier: "D",
    decision: "REJECT", confidence: "Low",
    factors: ["Low predicted potential", "Sparse evidence"]
  }
];

const trendData = [
  { month: "Jan", score: 38 },
  { month: "Feb", score: 45 },
  { month: "Mar", score: 41 },
  { month: "Apr", score: 54 },
  { month: "May", score: 49 },
  { month: "Jun", score: 63 },
  { month: "Jul", score: 58 },
  { month: "Aug", score: 71 },
  { month: "Sep", score: 67 },
  { month: "Oct", score: 79 },
  { month: "Nov", score: 74 },
  { month: "Dec", score: 88 }
];

const decisionData = [
  { name: "Allow", value: 68, color: "#58d6b1" },
  { name: "Reject", value: 32, color: "#e18a78" }
];

function App() {
  const [selectedId, setSelectedId] = useState("NV-2048");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("ALL");
  const [copilotOpen, setCopilotOpen] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      text: "Welcome to NOVARITHM. Select a product and ask about its prediction, supporting evidence, uncertainty or decision rationale."
    }
  ]);
  const [copilotLoading, setCopilotLoading] = useState(false);

  const selectedProduct = products.find(p => p.id === selectedId) ?? products[0];

  const filteredProducts = useMemo(() => {
    return products.filter(product => {
      const matchesSearch =
        product.name.toLowerCase().includes(search.toLowerCase()) ||
        product.id.toLowerCase().includes(search.toLowerCase()) ||
        product.category.toLowerCase().includes(search.toLowerCase());

      const matchesFilter = filter === "ALL" || product.decision === filter;
      return matchesSearch && matchesFilter;
    });
  }, [search, filter]);

  async function sendQuestion() {
    const trimmed = question.trim();
    if (!trimmed || copilotLoading) return;

    setQuestion("");
    setMessages(prev => [...prev, { role: "user", text: trimmed }]);
    setCopilotLoading(true);

    try {
      const result = await askCopilot({
        product_id: selectedProduct.id,
        question: trimmed
      });

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          text: result.answer,
          evidence: result.evidence,
          uncertainty: result.uncertainty,
          missingInformation: result.missing_information,
          traceId: result.trace_id
        }
      ]);
    } catch (error) {
      const detail = error instanceof Error
        ? error.message
        : "Unexpected connection error.";

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          text: `Live Copilot unavailable: ${detail}. No synthetic answer has been substituted.`
        }
      ]);
    } finally {
      setCopilotLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">N</div>
          <div>
            <div className="brand-name">NOVARITHM</div>
            <div className="brand-subtitle">INTELLIGENCE PLATFORM</div>
          </div>
          <button className="icon-button mobile-close" onClick={() => setMobileMenu(false)}>
            <X size={18} />
          </button>
        </div>

        <div className="workspace-switch">
          <div className="workspace-icon"><Activity size={17} /></div>
          <div className="workspace-copy">
            <span>Workspace</span>
            <strong>ZENITH Research</strong>
          </div>
          <ChevronDown size={15} />
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="nav-list">
          <a className="nav-item active" href="#overview" onClick={() => setMobileMenu(false)}>
            <LayoutDashboard size={18} /> Overview
          </a>
          <a className="nav-item" href="#products" onClick={() => setMobileMenu(false)}>
            <Package size={18} /> Product intelligence
          </a>
          <button className="nav-item" onClick={() => { setCopilotOpen(true); setMobileMenu(false); }}>
            <Sparkles size={18} /> AI Selection Copilot
            <span className="nav-tag">NEW</span>
          </button>
          <a className="nav-item" href="#evidence" onClick={() => setMobileMenu(false)}>
            <Database size={18} /> Evidence library
          </a>
          <a className="nav-item" href="#audit" onClick={() => setMobileMenu(false)}>
            <ShieldCheck size={18} /> Decision audit
          </a>
        </nav>

        <div className="nav-label second-label">SYSTEM</div>
        <nav className="nav-list">
          <a className="nav-item" href="#market">
            <TrendingUp size={18} /> Market signals
          </a>
          <button className="nav-item" onClick={() => alert("Settings are not configured in this prototype.")}>
            <Settings size={18} /> Settings
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="engine-status">
            <span className="status-dot" />
            <div>
              <strong>Demo environment</strong>
              <span>Prediction API not connected</span>
            </div>
          </div>
          <div className="user-profile">
            <div className="avatar">HZ</div>
            <div className="user-copy">
              <strong>Team ZENITH</strong>
              <span>Research workspace</span>
            </div>
            <Settings size={16} />
          </div>
        </div>
      </aside>

      {mobileMenu && <div className="mobile-backdrop" onClick={() => setMobileMenu(false)} />}

      <main className="main-area" id="overview">
        <header className="topbar">
          <button className="icon-button mobile-menu-button" onClick={() => setMobileMenu(true)}>
            <Menu size={20} />
          </button>
          <div className="breadcrumb">
            <span>Workspace</span><span className="breadcrumb-separator">/</span><strong>Overview</strong>
          </div>
          <div className="topbar-actions">
            <label className="global-search">
              <Search size={16} />
              <input placeholder="Search products..." value={search} onChange={e => setSearch(e.target.value)} />
              <kbd>⌘ K</kbd>
            </label>
            <button className="icon-button notification-button" aria-label="Notifications">
              <Bell size={18} />
              <i />
            </button>
            <div className="top-avatar">HZ</div>
          </div>
        </header>

        <div className="page-content">
          <div className="demo-banner">
            <div className="demo-banner-icon"><Zap size={15} /></div>
            <span><strong>Demonstration environment</strong> — All displayed product metrics are illustrative, not live model predictions.</span>
            <span className="demo-banner-right">LOCAL PREVIEW</span>
          </div>

          <section className="page-heading">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" /> PRODUCT INTELLIGENCE</div>
              <h1>Decision <span>intelligence.</span></h1>
              <p>Understand product potential. Make evidence-aware decisions.</p>
            </div>
            <button className="copilot-button" onClick={() => setCopilotOpen(true)}>
              <Sparkles size={16} /> Ask NOVARITHM <span>↗</span>
            </button>
          </section>

          <section className="metrics-grid">
            <div className="metric-card">
              <div className="metric-top"><span>Products analyzed</span><div className="metric-icon"><Package size={17} /></div></div>
              <div className="metric-value">3,000</div>
              <div className="metric-foot"><span className="metric-positive"><ArrowUpRight size={14} /> 12.8%</span><span>vs previous batch · illustrative</span></div>
              <div className="metric-spark spark-one"><span /><span /><span /><span /><span /><span /><span /></div>
            </div>
            <div className="metric-card">
              <div className="metric-top"><span>High-potential products</span><div className="metric-icon green"><TrendingUp size={17} /></div></div>
              <div className="metric-value">184</div>
              <div className="metric-foot"><span className="metric-positive"><ArrowUpRight size={14} /> 8.4%</span><span>illustrative batch signal</span></div>
              <div className="metric-spark spark-two"><span /><span /><span /><span /><span /><span /><span /></div>
            </div>
            <div className="metric-card">
              <div className="metric-top"><span>Decision distribution</span><div className="metric-icon amber"><ShieldCheck size={17} /></div></div>
              <div className="metric-value">68<span className="metric-unit">%</span></div>
              <div className="metric-foot"><span className="metric-neutral">ALLOW</span><span>illustrative decisions</span></div>
              <div className="metric-spark spark-three"><span /><span /><span /><span /><span /><span /><span /></div>
            </div>
            <div className="metric-card">
              <div className="metric-top"><span>Evidence coverage</span><div className="metric-icon purple"><Database size={17} /></div></div>
              <div className="metric-value">92.4<span className="metric-unit">%</span></div>
              <div className="metric-foot"><span className="metric-neutral">DEMO ONLY</span><span>not a measured system result</span></div>
              <div className="metric-spark spark-four"><span /><span /><span /><span /><span /><span /><span /></div>
            </div>
          </section>

          <section className="analytics-grid">
            <div className="panel trend-panel">
              <div className="panel-heading">
                <div>
                  <div className="panel-kicker">PERFORMANCE OVERVIEW</div>
                  <h2>Product potential trend</h2>
                  <p>Illustrative category-level signal over time</p>
                </div>
                <button className="select-button">Last 12 months <ChevronDown size={14} /></button>
              </div>
              <div className="chart-legend"><span className="legend-dot" /> Potential index <span className="legend-note">Illustrative values</span></div>
              <div className="trend-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendData} margin={{ top: 10, right: 8, left: -22, bottom: 0 }}>
                    <defs>
                      <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#ff654f" stopOpacity={0.22} />
                        <stop offset="95%" stopColor="#ff654f" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid stroke="#252d2d" vertical={false} strokeDasharray="3 5" />
                    <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fill: "#788581", fontSize: 11 }} dy={10} />
                    <YAxis axisLine={false} tickLine={false} tick={{ fill: "#788581", fontSize: 11 }} />
                    <Tooltip contentStyle={{ background: "#151d1b", border: "1px solid #34433e", borderRadius: 10, color: "#fff" }} />
                    <Area type="monotone" dataKey="score" stroke="#ff654f" strokeWidth={2.5} fill="url(#trendFill)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel decision-panel">
              <div className="panel-heading">
                <div>
                  <div className="panel-kicker">OPERATIONAL DECISIONS</div>
                  <h2>Decision overview</h2>
                  <p>Illustrative recommendation mix</p>
                </div>
                <button className="more-button">···</button>
              </div>
              <div className="donut-wrap">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={decisionData} dataKey="value" nameKey="name" innerRadius={57} outerRadius={76} paddingAngle={4} stroke="none">
                      {decisionData.map(entry => <Cell key={entry.name} fill={entry.color} />)}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="donut-center"><strong>68%</strong><span>ALLOW</span></div>
              </div>
              <div className="decision-legend">
                <div><span className="legend-dot allow-dot" /> Allow <strong>68%</strong></div>
                <div><span className="legend-dot reject-dot" /> Reject <strong>32%</strong></div>
              </div>
              <div className="decision-foot"><ShieldCheck size={14} /> Actual decisions require the official cost-sensitive policy.</div>
            </div>
          </section>

          <OpportunityMap />

          <section className="panel products-panel" id="products">
            <div className="panel-heading products-heading">
              <div>
                <div className="panel-kicker">PRODUCT REVIEW</div>
                <h2>Product ranking</h2>
                <p>Explore product potential and inspect individual recommendations.</p>
              </div>
              <div className="table-actions">
                <label className="table-search"><Search size={15} /><input placeholder="Find a product..." value={search} onChange={e => setSearch(e.target.value)} /></label>
                <button className="filter-button" onClick={() => setFilter(filter === "ALL" ? "ALLOW" : filter === "ALLOW" ? "REJECT" : "ALL")}>
                  <Filter size={15} /> {filter === "ALL" ? "All decisions" : filter}
                </button>
              </div>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>PRODUCT</th><th>CATEGORY</th><th>POTENTIAL SCORE</th><th>ESTIMATED TIER</th><th>DECISION</th><th>CONFIDENCE</th><th />
                  </tr>
                </thead>
                <tbody>
                  {filteredProducts.map(product => (
                    <tr key={product.id} className={selectedId === product.id ? "selected-row" : ""} onClick={() => setSelectedId(product.id)}>
                      <td><div className="product-name-cell"><div className="product-symbol"><Package size={16} /></div><div><strong>{product.name}</strong><span>{product.id}</span></div></div></td>
                      <td className="muted-cell">{product.category}</td>
                      <td><div className="score-cell"><strong>{product.score.toFixed(2)}</strong><div className="score-track"><span style={{ width: `${product.score * 100}%` }} /></div></div></td>
                      <td><span className={`tier tier-${product.tier.toLowerCase()}`}>{product.tier}</span></td>
                      <td><span className={`decision-badge ${product.decision.toLowerCase()}`}><span />{product.decision}</span></td>
                      <td className="muted-cell">{product.confidence}</td>
                      <td><span className="row-arrow">↗</span></td>
                    </tr>
                  ))}
                  {filteredProducts.length === 0 && <tr><td colSpan={7} className="empty-state">No matching demonstration products.</td></tr>}
                </tbody>
              </table>
            </div>
            <div className="table-footer"><span>Showing {filteredProducts.length} illustrative products</span><button onClick={() => { setSearch(""); setFilter("ALL"); }}>Reset filters <ArrowDownRight size={14} /></button></div>
          </section>

          <section className="bottom-grid">
            <div className="panel selected-panel" id="evidence">
              <div className="panel-heading">
                <div><div className="panel-kicker">SELECTED PRODUCT</div><h2>Decision details</h2></div>
                <span className="demo-pill">DEMO</span>
              </div>
              <div className="selected-product">
                <div className="selected-product-icon"><Package size={24} /></div>
                <div className="selected-product-copy"><strong>{selectedProduct.name}</strong><span>{selectedProduct.id} · {selectedProduct.category}</span></div>
                <div className={`decision-badge ${selectedProduct.decision.toLowerCase()}`}><span />{selectedProduct.decision}</div>
              </div>
              <div className="selected-score-row"><div><span>Potential score</span><strong>{selectedProduct.score.toFixed(2)}</strong></div><div><span>Estimated tier</span><strong>{selectedProduct.tier}</strong></div><div><span>Confidence</span><strong>{selectedProduct.confidence}</strong></div></div>
              <div className="factor-title">Illustrative contributing factors</div>
              <div className="factor-list">{selectedProduct.factors.map((factor) => <div key={factor}><CheckCircle2 size={15} />{factor}</div>)}</div>
              <div className="evidence-note"><CircleHelp size={15} /> These factors are examples only. Actual model explanations are not connected yet.</div>
            </div>

            <div className="panel copilot-card" id="market">
              <div className="copilot-card-top"><div className="copilot-orb"><Sparkles size={21} /></div><span className="demo-pill">PROTOTYPE</span></div>
              <div className="panel-kicker">INTELLIGENCE ASSISTANT</div>
              <h2>Go beyond the prediction.</h2>
              <p>Question a recommendation, inspect its evidence and understand the uncertainty behind a decision.</p>
              <div className="suggestion-list">
                <button onClick={() => { setQuestion("Why was this product recommended?"); setCopilotOpen(true); }}>Why was this product recommended? <span>↗</span></button>
                <button onClick={() => { setQuestion("Show the supporting evidence and dates."); setCopilotOpen(true); }}>Show supporting evidence and dates <span>↗</span></button>
              </div>
              <button className="copilot-open-button" onClick={() => setCopilotOpen(true)}>Open AI Selection Copilot <Sparkles size={15} /></button>
            </div>
          </section>

          <footer className="app-footer">
            <span>© 2026 NOVARITHM · TEAM ZENITH</span>
            <span><span className="footer-dot" /> Local development environment</span>
            <span>Evidence-adaptive decision intelligence</span>
          </footer>
        </div>
      </main>

      {copilotOpen && (
        <div className="copilot-overlay" onClick={() => setCopilotOpen(false)}>
          <section className="copilot-drawer" onClick={e => e.stopPropagation()}>
            <header className="drawer-header">
              <div className="drawer-title">
                <div className="copilot-orb small"><Sparkles size={17} /></div>
                <div>
                  <strong>NOVARITHM Copilot</strong>
                  <span>
                    {import.meta.env.VITE_API_BASE_URL
                      ? "API configured · connection checked on request"
                      : "Backend endpoint not configured"}
                  </span>
                </div>
              </div>
              <button className="icon-button" onClick={() => setCopilotOpen(false)}>
                <X size={19} />
              </button>
            </header>

            <div className="drawer-context">
              <span>ACTIVE PRODUCT</span>
              <strong>{selectedProduct.name}</strong>
              <small>{selectedProduct.id} · {selectedProduct.decision} · Demonstration record</small>
            </div>

            <div className="chat-messages" aria-live="polite">
              {messages.map((message, index) => (
                <div key={index} className={`chat-message ${message.role}`}>
                  {message.role === "assistant" && (
                    <div className="chat-avatar"><Sparkles size={14} /></div>
                  )}

                  <div className="chat-message-content">
                    <div className="chat-bubble">{message.text}</div>

                    {message.evidence && message.evidence.length > 0 && (
                      <div className="chat-evidence">
                        <div className="chat-section-label">RETURNED EVIDENCE</div>
                        {message.evidence.map((item, evidenceIndex) => (
                          <article className="chat-evidence-card"
                            key={`${item.source_id}-${evidenceIndex}`}>
                            <div className="chat-evidence-meta">
                              <span>{item.source_id}</span>
                              <span className={`evidence-status ${item.verification_status ?? "unknown"}`}>
                                {(item.verification_status ?? "status unavailable").replace("_", " ")}
                              </span>
                            </div>
                            {item.url ? (
                              <a href={item.url} target="_blank" rel="noopener noreferrer">
                                {item.title}
                              </a>
                            ) : (
                              <strong>{item.title}</strong>
                            )}
                            {item.published_at && (
                              <small>Published: {item.published_at}</small>
                            )}
                            {item.excerpt && <p>{item.excerpt}</p>}
                          </article>
                        ))}
                      </div>
                    )}

                    {message.uncertainty && (
                      <div className="chat-uncertainty">
                        <strong>
                          Uncertainty: {message.uncertainty.level.toUpperCase()}
                        </strong>
                        {message.uncertainty.reasons.map((reason, i) => (
                          <span key={i}>• {reason}</span>
                        ))}
                      </div>
                    )}

                    {message.missingInformation && message.missingInformation.length > 0 && (
                      <div className="chat-missing">
                        <strong>Missing information</strong>
                        {message.missingInformation.map((item, i) => (
                          <span key={i}>• {item}</span>
                        ))}
                      </div>
                    )}

                    {message.traceId && (
                      <small className="chat-trace">Trace: {message.traceId}</small>
                    )}
                  </div>
                </div>
              ))}

              {copilotLoading && (
                <div className="chat-message assistant">
                  <div className="chat-avatar"><Sparkles size={14} /></div>
                  <div className="chat-bubble copilot-loading">
                    <span />
                    <span />
                    <span />
                    Retrieving response...
                  </div>
                </div>
              )}
            </div>

            <div className="drawer-disclaimer">
              Responses and evidence must come from the configured backend.
              No demonstration predictions are used as live answers.
            </div>

            <form className="chat-composer" onSubmit={e => {
              e.preventDefault();
              void sendQuestion();
            }}>
              <input
                value={question}
                onChange={e => setQuestion(e.target.value)}
                placeholder="Ask about this recommendation..."
                disabled={copilotLoading}
              />
              <button type="submit" disabled={!question.trim() || copilotLoading}>
                <ArrowUpRight size={18} />
              </button>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
