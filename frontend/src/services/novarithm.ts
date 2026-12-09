import { readObject, readResponse, readString, requestBackend } from "./copilot.ts";

type Decision = "ALLOW" | "REJECT";

export type Prediction = {
  item: string;
  score: number;
  decision?: Decision;
  tier?: string;
  run?: string;
  trainedThrough: string;
  model?: string;
  probabilities?: { tier: string; value: number }[];
};

export type Product = {
  id: string;
  category: string;
  attributes: string;
  rank: number | null;
  prediction: Prediction | null;
};

function readPrediction(value: unknown): Prediction | null {
  if (value === null) return null;
  const row = readObject(value, "prediction");
  const score = row.ranking_score;
  if (typeof score !== "number" || !Number.isFinite(score) || score < 0 || score > 1) {
    throw new Error("Invalid ranking score.");
  }
  const decision = row.engine_decision;
  if (decision !== "放行" && decision !== "驳回" && !(decision === undefined && row.synthetic === true)) {
    throw new Error("Invalid engine decision.");
  }
  const distribution = row.tier_probabilities === undefined ? undefined : readObject(row.tier_probabilities, "tier_probabilities");
  const probabilities = distribution && ["S", "A", "B", "C", "D"].map(tier => {
    const value = distribution[tier];
    if (typeof value !== "number" || !Number.isFinite(value) || value < 0 || value > 1) {
      throw new Error("Invalid tier probability.");
    }
    return { tier, value };
  });
  if (probabilities && Math.abs(probabilities.reduce((sum, entry) => sum + entry.value, 0) - 1) > 1e-8) {
    throw new Error("Tier probabilities must sum to one.");
  }
  return {
    item: readString(row.item_id, "prediction.item_id"),
    score,
    decision: decision === "放行" ? "ALLOW" : decision === "驳回" ? "REJECT" : undefined,
    tier: row.predicted_tier === undefined ? undefined : readString(row.predicted_tier, "predicted_tier"),
    run: row.artifact_sha256 === undefined ? undefined : readString(row.artifact_sha256, "artifact_sha256"),
    trainedThrough: readString(row.trained_through, "trained_through"),
    model: row.model_id == null ? undefined : readString(row.model_id, "model_id"),
    probabilities,
  };
}

function readCount(value: unknown): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0) {
    throw new Error("Invalid catalog count or rank.");
  }
  return value;
}

export async function getProducts(query: string, page: number, baseUrl?: string, category = "") {
  const params = new URLSearchParams({ q: query, page: String(page) });
  if (category) params.set("category", category);
  const result = readObject(await requestBackend(`/api/products?${params}`, undefined, baseUrl), "catalog");
  if (!Array.isArray(result.products)) throw new Error("Invalid product list.");
  const products: Product[] = result.products.map(value => {
    const row = readObject(value, "product");
    const id = readString(row.item, "item");
    const prediction = readPrediction(row.prediction);
    if (prediction && prediction.item !== id) throw new Error("Prediction item does not match the catalog.");
    return {
      id,
      category: readString(row.category, "category"),
      attributes: readString(row.attributes, "attributes"),
      rank: row.rank === null ? null : readCount(row.rank),
      prediction,
    };
  });
  return {
    products,
    total: readCount(result.total),
    size: readCount(result.catalog_size),
    scored: readCount(result.scored),
    mode: readString(result.mode, "mode"),
    categories: Array.isArray(result.categories) ? result.categories.map(value => readString(value, "category")) : [],
  };
}

export async function openSession(baseUrl?: string) {
  const result = readObject(await requestBackend("/api/session", {}, baseUrl), "session");
  return readString(result.session, "session");
}

export type OverrideRequest = { action: "override"; decision: "allow" | "reject"; code: string; text: string };
export type TurnInput = string | OverrideRequest | { action: "market" } |
  { action: "challenge"; code: string } |
  { action: "submit"; code: string; result: "pass" | "fail"; reference: string; excerpt: string };

export async function productTurn(session: string, product: Product, input?: TurnInput, baseUrl?: string) {
  const fields: Record<string, string> = typeof input === "string" ? { action: "chat", text: input } : input ?? { action: "select" };
  const result = readObject(await requestBackend("/api/turn", {
    session,
    item: product.id,
    ...fields,
  }, baseUrl), "turn");
  const trace = readObject(result.trace, "trace");
  const traceProduct = readObject(trace.product, "trace.product");
  if (traceProduct.item_id !== product.id) throw new Error("Copilot returned a different product.");
  if (result.rank !== product.rank) throw new Error("Copilot returned a different rank. Reload the catalog before continuing.");
  const prediction = readPrediction(trace.commercial_prediction);
  const expected = product.prediction;
  if (prediction?.item !== expected?.item || prediction?.run !== expected?.run ||
      prediction?.trainedThrough !== expected?.trainedThrough ||
      prediction?.score !== expected?.score || prediction?.decision !== expected?.decision) {
    throw new Error("Copilot returned a different prediction. Reload the catalog before continuing.");
  }
  if (!Array.isArray(result.messages) || !Array.isArray(trace.claims)) {
    throw new Error("Invalid Copilot turn.");
  }
  const last = readObject(result.messages.at(-1), "latest message");
  const evidence = trace.claims.flatMap(value => {
    const claim = readObject(value, "claim");
    if (!Array.isArray(claim.evidence)) throw new Error("Invalid claim evidence.");
    return claim.evidence.map((value, index) => {
      const record = readObject(value, "claim evidence");
      const verification = record.verification == null ? {} : readObject(record.verification, "verification");
      const verified = verification.authenticity === "matches_local_official_manifest" ||
        (verification.authenticity === "matched_endpoint" &&
          verification.consistency === "recomputed" && verification.temporal_validity === "current" &&
          verification.relevance === "matched_us_category" && verification.reliability !== "unavailable");
      return {
        source_id: `${readString(claim.id, "claim.id")}:evidence:${index}`,
        title: evidenceTitle(record.source, readString(claim.claim, "claim.claim")),
        url: record.url,
        published_at: record.publication_date,
        excerpt: typeof record.excerpt === "string" ? record.excerpt : undefined,
        verification_status: claim.status === "conflict" ? "conflicting" : verified ? "verified" : "unverified",
      };
    });
  });
  const response = readResponse({
    answer: last.reply,
    evidence,
    trace_id: String(readCount(result.sequence)),
    uncertainty: { level: "unknown", reasons: [trace.uncertainty] },
    missing_information: trace.claims.flatMap(value => {
      const claim = readObject(value, "claim");
      return claim.status === "unverified" ? [claim.claim] : [];
    }),
  });
  const reasons = Object.entries(readObject(result.reasons, "reasons")).map(([code, value]) => {
    const reason = readObject(value, "reason");
    return { code, name: readString(reason.name, "reason.name") };
  });
  if (!Array.isArray(result.overrides)) throw new Error("Invalid override history.");
  const overrides = result.overrides.map(value => {
    const row = readObject(value, "override");
    return {
      decision: readDecision(row.decision),
      code: readString(row.code, "override.code"),
      rationale: readString(row.reason, "override.reason"),
      recordedAt: readString(row.recorded_at, "override.recorded_at"),
    };
  });
  const change = readObject(result.change, "change");
  return {
    ...response,
    details: typeof last.details === "string" ? last.details : undefined,
    conclusion: readAssessment(trace.conclusion),
    initial: readAssessment(change.initial),
    reasons,
    active: typeof result.active === "string" ? result.active : undefined,
    previous: change.previous == null ? undefined : readAssessment(change.previous),
    changeReason: typeof change.reason === "string" ? change.reason : "",
    checks: result.checks === undefined ? [] : Object.entries(readObject(result.checks, "checks"))
      .map(([code, name]) => ({ code, name: readString(name, "check") })),
    overrides,
    graph: readGraph(trace.nodes, trace.edges),
  };
}

function readGraph(nodeValues: unknown, edgeValues: unknown) {
  if (!Array.isArray(nodeValues) || !Array.isArray(edgeValues)) {
    throw new Error("Invalid evidence graph.");
  }
  const nodes = nodeValues.map(value => {
    const node = readObject(value, "graph node");
    return {
      id: readString(node.id, "node.id"),
      kind: readString(node.kind, "node.kind"),
      data: readObject(node.data, "node.data"),
    };
  });
  const ids = new Set(nodes.map(node => node.id));
  if (ids.size !== nodes.length) throw new Error("Duplicate evidence graph node.");
  const edges = edgeValues.map(value => {
    const edge = readObject(value, "graph edge");
    const from = readString(edge.from, "edge.from");
    const to = readString(edge.to, "edge.to");
    if (!ids.has(from) || !ids.has(to)) throw new Error("Evidence relationship references an unknown node.");
    return { from, to, relation: readString(edge.relation, "edge.relation") };
  });
  return { nodes, edges };
}

function readDecision(value: unknown) {
  if (value === "allow" || value === "reject") return value;
  throw new Error("Invalid buyer decision.");
}

function readAssessment(value: unknown) {
  if (value === "abstain") return value;
  return readDecision(value);
}

function evidenceTitle(source: unknown, claim: string): string {
  if (typeof source === "string") return `${claim} · ${source}`;
  if (source !== null && typeof source === "object" && !Array.isArray(source)) {
    const record = readObject(source, "source");
    if (typeof record.file === "string") return `${claim} · ${record.file}`;
  }
  return claim;
}
