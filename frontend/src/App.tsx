
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import {
  Activity, ArrowDownRight,
  ArrowUpRight, Database,
  LayoutDashboard, Menu, Package,
  Search, ShieldCheck, Sparkles, TrendingUp,
  X, Zap
} from "lucide-react";
import "./App.css";
import "./components/CopilotTools.css";
import EvidenceReview from "./components/EvidenceReview";
import EvidenceGraph, { MarketResearch } from "./components/EvidenceGraph";
import OperatorOverride, { type OverrideOrigins } from "./components/OperatorOverride";
import Opening, { ZenithMark } from "./components/Opening";
import Granularity from "./components/Granularity";
import "./Design.css";

const OpportunityMap = lazy(() => import("./components/OpportunityMap"));
import { type CopilotEvidence, type CopilotResponse } from "./services/copilot";
import { getProducts, openSession, productTurn, type TurnInput } from "./services/novarithm";

type ChatMessage = {
  role: "assistant" | "user";
  text: string;
  evidence?: CopilotEvidence[];
  uncertainty?: CopilotResponse["uncertainty"];
  missingInformation?: string[];
  traceId?: string;
  details?: string;
};

function App() {
  const [selectedId, setSelectedId] = useState("");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [comparisonId, setComparisonId] = useState("");
  const [sort, setSort] = useState<"rank" | "category">("rank");
  const [tour, setTour] = useState(false);
  const [tourStep, setTourStep] = useState(0);
  const [page, setPage] = useState(1);
  const [catalog, setCatalog] = useState<Awaited<ReturnType<typeof getProducts>>>();
  const [catalogError, setCatalogError] = useState("");
  const [loading, setLoading] = useState(true);
  const [catalogAttempt, setCatalogAttempt] = useState(0);
  const [copilotOpen, setCopilotOpen] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [question, setQuestion] = useState("");
  const [histories, setHistories] = useState<Record<string, ChatMessage[]>>({});
  const [copilotLoading, setCopilotLoading] = useState(false);
  const [tool, setTool] = useState<"chat" | "override" | "graph" | "market">("chat");
  const [toolError, setToolError] = useState("");
  const [assessments, setAssessments] = useState<Record<string, Awaited<ReturnType<typeof productTurn>>>>({});
  const [origins, setOrigins] = useState<Record<string, OverrideOrigins>>({});
  const inFlight = useRef(false);
  const drawer = useRef<HTMLElement>(null);
  const trigger = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!copilotOpen) return;
    drawer.current?.querySelector<HTMLElement>("button")?.focus();
    return () => {
      requestAnimationFrame(() => {
        const previous = trigger.current;
        if (previous && previous.getClientRects().length && getComputedStyle(previous).visibility === "visible") {
          previous.focus();
        } else {
          document.querySelector<HTMLElement>(".mobile-menu-button")?.focus();
        }
      });
    };
  }, [copilotOpen]);

  function showCopilot(view: typeof tool = "chat") {
    trigger.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    setTool(view);
    setToolError("");
    setCopilotOpen(true);
    setMobileMenu(false);
  }

  function retryCatalog() {
    setCatalogError("");
    setLoading(true);
    setCatalogAttempt(attempt => attempt + 1);
  }

  const sessions = useRef(new Map<string, string>());

  useEffect(() => {
    let current = true;
    const timer = setTimeout(() => {
      getProducts(search, page, undefined, category).then(result => {
        if (!current) return;
        setCatalog(result);
        setSelectedId(id => result.products.some(product => product.id === id)
          ? id : result.products[0]?.id ?? "");
      }).catch(error => {
        if (!current) return;
        setCatalog(undefined);
        setCatalogError(error instanceof Error ? error.message : "Catalog request failed.");
      }).finally(() => {
        if (current) setLoading(false);
      });
    }, search ? 250 : 0);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [search, page, category, catalogAttempt]);

  function updateSearch(value: string) {
    if (value === search) return;
    setLoading(true);
    setCatalogError("");
    setSearch(value);
    setPage(1);
  }

  function goToPage(value: number) {
    setLoading(true);
    setCatalogError("");
    setPage(value);
  }

  const products = loading ? [] : catalog?.products ?? [];
  const selectedProduct = products.find(product => product.id === selectedId);
  const context = JSON.stringify([selectedProduct?.id, selectedProduct?.prediction, catalog?.mode]);
  const messages = histories[context] ?? [];

  async function runTurn(input?: TurnInput): Promise<boolean> {
    if (inFlight.current || !selectedProduct) return false;
    inFlight.current = true;
    setCopilotLoading(true);
    setToolError("");

    function append(message: ChatMessage) {
      setHistories(previous => ({ ...previous, [context]: [...(previous[context] ?? []), message] }));
    }
    if (typeof input === "string") append({ role: "user", text: input });

    try {
      let session = sessions.current.get(context);
      if (!session) {
        session = await openSession();
        const selection = await productTurn(session, selectedProduct);
        setAssessments(previous => ({ ...previous, [context]: selection }));
        sessions.current.set(context, session);
        if (!input) return true;
      }

      const result = await productTurn(session, selectedProduct, input);
      setAssessments(previous => ({ ...previous, [context]: result }));
      if (typeof input === "object" && input.action === "override" && result.overrides.length) {
        setOrigins(previous => ({
          ...previous,
          [context]: { ...previous[context], [result.overrides.length - 1]: result.initial },
        }));
      }
      if (typeof input === "string") {
        append({
          role: "assistant",
          text: result.answer,
          evidence: result.evidence,
          uncertainty: result.uncertainty,
          missingInformation: result.missing_information,
          traceId: result.trace_id,
          details: result.details,
        });
      }
      return true;
    } catch (error) {
      setToolError(error instanceof Error ? error.message : "Unexpected connection error.");
      return false;
    } finally {
      inFlight.current = false;
      setCopilotLoading(false);
    }
  }

  function sendQuestion() {
    const text = question.trim();
    if (!text || inFlight.current || !selectedProduct) return;
    setQuestion("");
    void runTurn(text);
  }

  const tableProducts = sort === "category"
    ? [...products].sort((a, b) => a.category.localeCompare(b.category) ||
      (a.rank ?? Infinity) - (b.rank ?? Infinity) || a.id.localeCompare(b.id))
    : products;
  const comparison = products.find(product => product.id === comparisonId && product.id !== selectedProduct?.id);
  const assessment = assessments[context];
  const journey = [
    { title: "Explore the landscape", text: "Score height shows expected ranking gain on a zero-to-one scale. Select a product node.", action: "Go to the universe", target: "universe" },
    { title: "Trace a prediction", text: "Check the selected listing’s score, rank, tier, and the fields the engine did not supply.", action: "Open product inspector", target: "evidence" },
    { title: "Challenge the recommendation", text: "Ask why, then try ‘Check the size chart’. Use only clearly marked synthetic rehearsal findings.", action: "Open Copilot", view: "chat" },
    { title: "Inspect conflicting evidence", text: "In the same review, enter opposing rehearsal findings such as ‘Evidence: fail DEMO-QA-1 Synthetic missing chart’ and ‘Evidence: pass DEMO-QA-2 Synthetic chart present’. Then inspect the graph.", action: "Open evidence graph", view: "graph" },
    { title: "Record a buyer exception", text: "Choose an operator decision, a reason code, and a rationale. Review the resulting audit entry.", action: "Open decision audit", view: "override" },
    { title: "Check market context", text: "Select the synthetic footwear listing to request the permitted CPI series. Compare its observation date and retrieval time.", action: "Open macro research", view: "market" },
  ] as const;
  const step = journey[tourStep];

  return (
    <div className="app-shell">
      <aside id="workspace-navigation" inert={copilotOpen} className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><ZenithMark/></div>
          <div>
            <div className="brand-name">NOVARITHM</div>
            <div className="brand-subtitle">INTELLIGENCE PLATFORM</div>
          </div>
          <button className="icon-button mobile-close" aria-label="Close navigation" onClick={() => setMobileMenu(false)}>
            <X size={18} />
          </button>
        </div>

        <div className="workspace-switch">
          <div className="workspace-icon"><Activity size={17} /></div>
          <div className="workspace-copy">
            <span>Workspace</span>
            <strong>ZENITH Research</strong>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="nav-list">
          <a className="nav-item active" href="#overview" onClick={() => setMobileMenu(false)}>
            <LayoutDashboard size={18} /> Overview
          </a>
          <a className="nav-item" href="#products" onClick={() => setMobileMenu(false)}>
            <Package size={18} /> Product intelligence
          </a>
          <button className="nav-item" onClick={() => showCopilot()}>
            <Sparkles size={18} /> AI Selection Copilot
          </button>
          <button className="nav-item" onClick={() => showCopilot("graph")}>
            <Database size={18} /> Evidence graph
          </button>
          <button className="nav-item" onClick={() => showCopilot("override")}>
            <ShieldCheck size={18} /> Decision audit
          </button>
        </nav>

        <div className="nav-label second-label">SYSTEM</div>
        <nav className="nav-list">
          <button className="nav-item" onClick={() => showCopilot("market")}>
            <TrendingUp size={18} /> Market signals
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="engine-status">
            <span className="status-dot" />
            <div>
              <strong>Prediction API</strong>
              <span>{loading ? "Loading" : catalog ? "Connected" : "Unavailable"}</span>
            </div>
          </div>
          <div className="user-profile">
            <div className="avatar">HZ</div>
            <div className="user-copy">
              <strong>Team ZENITH</strong>
              <span>Research workspace</span>
            </div>
          </div>
        </div>
      </aside>

      {mobileMenu && <div className="mobile-backdrop" onClick={() => setMobileMenu(false)} />}

      <main className="main-area" id="overview" inert={copilotOpen}>
        <header className="topbar">
          <button className="icon-button mobile-menu-button" aria-label="Open navigation" aria-controls="workspace-navigation" aria-expanded={mobileMenu} onClick={() => setMobileMenu(true)}>
            <Menu size={20} />
          </button>
          <div className="breadcrumb">
            <span>Workspace</span><span className="breadcrumb-separator">/</span><strong>Overview</strong>
          </div>
          <div className="topbar-actions">
            <label className="global-search">
              <Search size={16} />
              <input aria-label="Search products" placeholder="Search products..." value={search} onChange={e => updateSearch(e.target.value)} />
            </label>
            <div className="top-avatar">HZ</div>
          </div>
        </header>

        <div className="page-content">
          {catalog?.mode === "synthetic_demo" && (
            <div className="demo-banner"><Zap size={15} /> Synthetic judge demonstration · no official engine decisions</div>
          )}
          {loading && <p role="status">Loading products…</p>}
          {catalogError && <div role="alert">
            <p>{catalogError}</p><button className="filter-button" onClick={retryCatalog}>Retry catalog</button>
          </div>}
          <Opening demo={catalog?.mode === "synthetic_demo"} onTour={() => setTour(value => !value)} />
          {tour && <section className="judge-tour" aria-label="Judge walkthrough">
            <div><span className="design-kicker">GUIDED REVIEW · {tourStep + 1} / {journey.length}</span><h2>{step.title}</h2><p>{step.text}</p></div>
            <div className="opening-actions">
              {"target" in step ? <a className="design-primary" href={`#${step.target}`}>{step.action}</a> :
                <button className="design-primary" onClick={() => showCopilot(step.view)}>{step.action}</button>}
              <button className="design-text-button" disabled={tourStep === 0} onClick={() => setTourStep(value => value - 1)}>Back</button>
              <button className="design-text-button" onClick={() => tourStep === journey.length - 1 ? setTour(false) : setTourStep(value => value + 1)}>
                {tourStep === journey.length - 1 ? "Finish walkthrough" : "Next step"}</button>
              <button aria-label="Close walkthrough" className="icon-button" onClick={() => setTour(false)}><X size={16}/></button>
            </div>
          </section>}
          {catalog && (
            <section className="workspace-strip" aria-label="Catalog summary">
              <span><strong>{catalog.size.toLocaleString()}</strong> catalog products</span>
              <span><strong>{catalog.scored.toLocaleString()}</strong> scored listings</span>
              <label>Category <select value={category} onChange={event => {
                setLoading(true); setCatalogError(""); setCategory(event.target.value); setPage(1);
              }}><option value="">All categories</option>
                {catalog.categories.map(value => <option key={value} value={value}>{value}</option>)}
              </select></label>
            </section>
          )}
          <div className="workspace-composition">
            <Suspense fallback={<p role="status">Loading opportunity universe…</p>}>
              <OpportunityMap products={products} selectedId={selectedId} onSelect={setSelectedId} />
            </Suspense>
            <div className="panel selected-panel" id="evidence">
              <div className="panel-heading">
                <div><div className="design-kicker">PRODUCT INSPECTOR</div><h2>Prediction details</h2></div>
              </div>
              {selectedProduct ? (
                <>
                  <div className="inspector-identity"><span>{selectedProduct.category}</span><h3>{selectedProduct.id}</h3></div>
                  {selectedProduct.prediction && <div className="inspector-score">
                    <span>Ranking score</span><strong>{selectedProduct.prediction.score.toFixed(4)}</strong>
                    <meter min={0} max={1} value={selectedProduct.prediction.score} aria-label="Ranking score"/>
                  </div>}
                  <div className="selected-score-row">
                    <div><span>Global rank</span><strong>{selectedProduct.rank ?? "Unavailable"}</strong></div>
                    <div><span>Predicted tier</span><strong>{selectedProduct.prediction?.tier ?? "Unavailable"}</strong></div>
                    <div><span>Engine decision</span><strong>{selectedProduct.prediction?.decision ?? "Unavailable"}</strong></div>
                  </div>
                  {selectedProduct.attributes && <p>{selectedProduct.attributes}</p>}
                  {selectedProduct.prediction && <details className="snapshot">
                    <summary>Prediction snapshot</summary>
                    {selectedProduct.prediction.model && <p>Model: {selectedProduct.prediction.model}</p>}
                    {selectedProduct.prediction.probabilities && <dl aria-label="Predicted tier probabilities">
                      {selectedProduct.prediction.probabilities.map(entry => <div key={entry.tier}>
                        <dt>Tier {entry.tier}</dt><dd>{(entry.value * 100).toFixed(1)}%</dd>
                      </div>)}
                    </dl>}
                    <p>Trained through {selectedProduct.prediction.trainedThrough}</p>
                    <p>{selectedProduct.prediction.run ?? "Artifact hash unavailable"}</p>
                  </details>}
                  <details className="snapshot">
                    <summary>Compare on this catalog page</summary>
                    <label>Comparison product <select value={comparison?.id ?? ""} onChange={event => setComparisonId(event.target.value)}>
                      <option value="">Choose a listing</option>
                      {products.filter(product => product.id !== selectedProduct.id).map(product =>
                        <option key={product.id} value={product.id}>{product.id} · {product.category}</option>)}
                    </select></label>
                    {comparison && <dl aria-label="Comparison prediction">
                      <dt>Ranking score</dt><dd>{comparison.prediction?.score.toFixed(4) ?? "Unavailable"}</dd>
                      <dt>Global rank</dt><dd>{comparison.rank ?? "Unavailable"}</dd>
                      <dt>Engine decision</dt><dd>{comparison.prediction?.decision ?? "Unavailable"}</dd>
                    </dl>}
                  </details>
                  <div className="inspector-assessment">
                    <span>Copilot recommendation</span>
                    <strong>{assessment?.conclusion.toUpperCase() ?? "Review pending"}</strong>
                    {assessment?.uncertainty && <p>{assessment.uncertainty.reasons.join(" ")}</p>}
                    <button className="design-text-button" onClick={() => showCopilot(assessment ? "graph" : "chat")}>
                      {assessment ? "Inspect evidence" : "Review in Copilot"} <ArrowDownRight size={14}/>
                    </button>
                  </div>
                </>
              ) : <p>Select a catalog product.</p>}
            </div>

          </div>
          <Granularity/>

          <section className="panel products-panel" id="products">
            <div className="panel-heading products-heading">
              <div>
                <div className="panel-kicker">PRODUCT REVIEW</div>
                <h2>Product ranking</h2>
                <p>Explore product potential and inspect individual recommendations.</p>
              </div>
              <div className="table-actions">
                <label className="table-search"><Search size={15} /><input aria-label="Find a product" placeholder="Find a product..." value={search} onChange={e => updateSearch(e.target.value)} /></label>
              </div>
            </div>
            <label className="design-kicker">Sort this page <select value={sort} onChange={event => setSort(event.target.value === "category" ? "category" : "rank")}>
              <option value="rank">Global rank</option><option value="category">Category</option>
            </select></label>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>PRODUCT</th><th>CATEGORY</th><th>POTENTIAL SCORE</th><th>ESTIMATED TIER</th><th>DECISION</th><th>GLOBAL RANK</th>
                  </tr>
                </thead>
                <tbody>
                  {tableProducts.map(product => (
                    <tr key={product.id} className={selectedId === product.id ? "selected-row" : ""}>
                      <td><button className="filter-button" aria-pressed={selectedId === product.id} onClick={() => setSelectedId(product.id)}>{product.id}</button></td>
                      <td>{product.category}</td>
                      <td>{product.prediction?.score.toFixed(4) ?? "Unavailable"}</td>
                      <td>{product.prediction?.tier ?? "Unavailable"}</td>
                      <td>{product.prediction?.decision ?? "Unavailable"}</td>
                      <td>{product.rank ?? "Unavailable"}</td>
                    </tr>
                  ))}
                  {!loading && !catalogError && products.length === 0 && <tr><td colSpan={6} className="empty-state">No matching products.</td></tr>}
                </tbody>
              </table>
            </div>
            <div className="table-footer">
              <span>{catalog?.total ?? 0} matching products</span>
              <button disabled={loading || page === 1} onClick={() => goToPage(page - 1)}>Previous</button>
              <button disabled={loading || page * 15 >= (catalog?.total ?? 0)} onClick={() => goToPage(page + 1)}>Next</button>
              <button onClick={() => updateSearch("")}>Clear search <ArrowDownRight size={14} /></button>
            </div>
          </section>

          <section className="bottom-grid">
            <div className="panel copilot-card" id="market">
              <div className="copilot-card-top"><div className="copilot-orb"><Sparkles size={21} /></div></div>
              <div className="panel-kicker">INTELLIGENCE ASSISTANT</div>
              <h2>Go beyond the prediction.</h2>
              <p>Question a recommendation, inspect its evidence and understand the uncertainty behind a decision.</p>
              <div className="suggestion-list">
                <button onClick={() => { setQuestion("Why was this product recommended?"); showCopilot(); }}>Why was this product recommended? <span>↗</span></button>
                <button onClick={() => { showCopilot("market"); }}>Find market evidence <span>↗</span></button>
                <button onClick={() => { setQuestion("Show the supporting evidence and dates."); showCopilot(); }}>Show supporting evidence and dates <span>↗</span></button>
              </div>
              <button className="copilot-open-button" onClick={() => showCopilot()}>Open AI Selection Copilot <Sparkles size={15} /></button>
            </div>
          </section>

          <footer className="app-footer">
            <span>© 2026 NOVARITHM · TEAM ZENITH</span>

            <span>Evidence-adaptive decision intelligence</span>
          </footer>
        </div>
      </main>

      {copilotOpen && (
        <div className="copilot-overlay" onClick={() => setCopilotOpen(false)}>
          <section className="copilot-drawer" ref={drawer} role="dialog" aria-modal="true"
            aria-labelledby="copilot-title" onClick={event => event.stopPropagation()}
            onKeyDown={event => {
              if (event.key === "Escape") {
                event.preventDefault();
                setCopilotOpen(false);
              }
              if (event.key !== "Tab") return;
              const controls = [...event.currentTarget.querySelectorAll<HTMLElement>(
                "button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), summary"
              )].filter(control => control.getClientRects().length);
              const first = controls[0];
              const last = controls.at(-1);
              if (event.shiftKey && document.activeElement === first) {
                event.preventDefault();
                last?.focus();
              } else if (!event.shiftKey && document.activeElement === last) {
                event.preventDefault();
                first?.focus();
              }
            }}>
            <header className="drawer-header">
              <div className="drawer-title">
                <div className="copilot-orb small"><Sparkles size={17} /></div>
                <div>
                  <strong id="copilot-title">NOVARITHM Copilot</strong>
                  <span>
                    {import.meta.env.VITE_API_BASE_URL
                      ? "API configured · connection checked on request"
                      : "Backend endpoint not configured"}
                  </span>
                </div>
              </div>
              <button className="icon-button" aria-label="Close Copilot" onClick={() => setCopilotOpen(false)}>
                <X size={19} />
              </button>
            </header>

            <div className="drawer-context">
              <span>ACTIVE PRODUCT</span>
              <strong>{selectedProduct?.id ?? "Select a product"}</strong>
              <small>
                Rank {selectedProduct?.rank ?? "unavailable"} · Score {selectedProduct?.prediction?.score.toFixed(4) ?? "unavailable"}
                {" · "}{selectedProduct?.prediction?.decision ?? "Engine decision unavailable"}
              </small>
            </div>

            <nav className="copilot-tool-nav" aria-label="Copilot views">
              <button className="filter-button" aria-pressed={tool === "chat"} onClick={() => setTool("chat")}>Chat</button>
              <button className="filter-button" aria-pressed={tool === "override"} onClick={() => setTool("override")}>Override and audit</button>
              <button className="filter-button" aria-pressed={tool === "graph"} onClick={() => setTool("graph")}>Evidence graph</button>
              <button className="filter-button" aria-pressed={tool === "market"} onClick={() => setTool("market")}>Macro research</button>
            </nav>
            {copilotLoading && tool !== "chat" && <p className="copilot-tool-status" role="status">Waiting for backend…</p>}
            {toolError && <p className="copilot-tool-error" role="alert">{toolError}</p>}
            {tool === "override" && selectedProduct && (
              <OperatorOverride key={context} assessment={assessments[context]}
                origins={origins[context] ?? {}} busy={copilotLoading}
                engineDecision={selectedProduct.prediction?.decision} onReview={() => runTurn()} onOverride={runTurn} />
            )}
            {tool === "graph" && selectedProduct && (
              assessments[context] ? <>
                <EvidenceReview key={context} assessment={assessments[context]} busy={copilotLoading} onTurn={runTurn} />
                <EvidenceGraph assessment={assessments[context]} />
              </> : (
                <section className="copilot-tool">
                  <button className="filter-button" disabled={copilotLoading} onClick={() => void runTurn()}>Load assessment graph</button>
                </section>
              )
            )}
            {tool === "market" && selectedProduct && (
              <MarketResearch assessment={assessments[context]} busy={copilotLoading}
                onRetrieve={() => void runTurn({ action: "market" })} />
            )}
            {tool === "chat" && <>
            <div className="chat-messages" aria-live="polite">
              {messages.map((message, index) => (
                <div key={index} className={`chat-message ${message.role}`}>
                  {message.role === "assistant" && (
                    <div className="chat-avatar"><Sparkles size={14} /></div>
                  )}

                  <div className="chat-message-content">
                    <div className="chat-bubble" style={{ whiteSpace: "pre-line" }}>{message.text}</div>
                    {message.details && <details className="snapshot">
                      <summary>Technical details</summary>
                      <p style={{ whiteSpace: "pre-line" }}>{message.details}</p>
                    </details>}

                    {message.evidence && message.evidence.length > 0 && (
                      <details className="chat-evidence">
                        <summary>Sources · {message.evidence.length}</summary>
                        <button className="filter-button" onClick={() => setTool("graph")}>Open evidence graph</button>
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
                      </details>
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
              Copilot assesses listing eligibility separately from the engine decision.
            </div>

            <div className="copilot-prompts" aria-label="Suggested questions">
              {["Why this recommendation?", "Check the size chart", "Show contradictions"].map(prompt => (
                <button key={prompt} className="filter-button" disabled={copilotLoading || !selectedProduct} onClick={() => void runTurn(prompt)}>{prompt}</button>
              ))}
            </div>
            <form className="chat-composer" onSubmit={e => {
              e.preventDefault();
              void sendQuestion();
            }}>
              <input
                value={question}
                onChange={e => setQuestion(e.target.value)}
                aria-label="Ask about this recommendation"
                placeholder="Ask about this recommendation..."
                disabled={copilotLoading || !selectedProduct}
              />
              <button type="submit" aria-label="Send question" disabled={!question.trim() || copilotLoading || !selectedProduct}>
                <ArrowUpRight size={18} />
              </button>
            </form>
            </>}
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
