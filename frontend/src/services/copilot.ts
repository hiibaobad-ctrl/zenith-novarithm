export type CopilotEvidence = {
  source_id: string;
  title: string;
  url?: string;
  published_at?: string;
  excerpt?: string;
  verification_status?: "verified" | "unverified" | "conflicting";
};

export type CopilotQuery = {
  product_id: string;
  question: string;
};

export type CopilotResponse = {
  answer: string;
  evidence: CopilotEvidence[];
  uncertainty?: {
    level: "low" | "medium" | "high" | "unknown";
    reasons: string[];
  };
  missing_information?: string[];
  trace_id?: string;
};

const REQUEST_TIMEOUT_MS = 30_000;

function invalidResponse(field: string): never {
  throw new Error(`Invalid Copilot response format: ${field}.`);
}

export function readObject(value: unknown, field: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    invalidResponse(field);
  }
  return value as Record<string, unknown>;
}

export function readString(value: unknown, field: string): string {
  if (typeof value !== "string") invalidResponse(field);
  return value;
}

function optionalString(value: unknown, field: string): string | undefined {
  return value == null ? undefined : readString(value, field);
}

export function readStrings(value: unknown, field: string): string[] {
  if (!Array.isArray(value)) invalidResponse(field);
  return value.map(item => readString(item, field));
}

function readEvidence(value: unknown): CopilotEvidence {
  const item = readObject(value, "evidence item");
  const status = item.verification_status;
  if (status !== undefined && status !== "verified" && status !== "unverified" && status !== "conflicting") {
    invalidResponse("evidence.verification_status");
  }

  const url = optionalString(item.url, "evidence.url");
  if (url !== undefined) {
    const parsed = URL.parse(url);
    if (!/^https?:\/\//i.test(url) || !parsed || !parsed.hostname ||
        parsed.username || parsed.password || /[\s\\]/.test(url)) {
      invalidResponse("evidence.url must be an absolute HTTP(S) link without credentials");
    }
  }

  return {
    source_id: readString(item.source_id, "evidence.source_id"),
    title: readString(item.title, "evidence.title"),
    url,
    published_at: optionalString(item.published_at, "evidence.published_at"),
    excerpt: optionalString(item.excerpt, "evidence.excerpt"),
    verification_status: status,
  };
}

function readUncertainty(value: unknown): CopilotResponse["uncertainty"] {
  if (value === undefined) return undefined;
  const uncertainty = readObject(value, "uncertainty");
  const level = uncertainty.level;
  if (level !== "low" && level !== "medium" && level !== "high" && level !== "unknown") {
    invalidResponse("uncertainty.level");
  }
  return { level, reasons: readStrings(uncertainty.reasons, "uncertainty.reasons") };
}

export function readResponse(value: unknown): CopilotResponse {
  const result = readObject(value, "body");
  if (!Array.isArray(result.evidence)) invalidResponse("evidence");
  return {
    answer: readString(result.answer, "answer"),
    evidence: result.evidence.map(readEvidence),
    uncertainty: readUncertainty(result.uncertainty),
    missing_information: result.missing_information === undefined
      ? []
      : readStrings(result.missing_information, "missing_information"),
    trace_id: optionalString(result.trace_id, "trace_id"),
  };
}

export async function askCopilot(
  query: CopilotQuery,
  baseUrl = import.meta.env?.VITE_API_BASE_URL ?? ""
): Promise<CopilotResponse> {
  return readResponse(await requestBackend("/api/copilot/query", query, baseUrl));
}

export async function requestBackend(
  path: string,
  payload?: Record<string, string>,
  baseUrl = import.meta.env?.VITE_API_BASE_URL ?? ""
): Promise<unknown> {
  const configured = baseUrl.trim();
  const apiBaseUrl = configured.replace(/\/+$/, "");
  if (!apiBaseUrl && configured !== "/") {
    throw new Error("Backend URL has not been configured.");
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    let response: Response;
    try {
      response = await fetch(`${apiBaseUrl}${path}`, {
        ...payload && {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
        signal: controller.signal,
      });
    } catch {
      if (controller.signal.aborted) throw new Error("Copilot request timed out.");
      throw new Error("Could not reach the Copilot backend.");
    }

    if (!response.ok) {
      if (response.status === 400) {
        const body: unknown = await response.json().catch(() => null);
        if (typeof body === "object" && body !== null && "error" in body &&
            typeof body.error === "string" && body.error.length <= 300) {
          throw new Error(body.error);
        }
      }
      throw new Error(`Copilot request failed (HTTP ${response.status}).`);
    }

    let body: unknown;
    try {
      body = await response.json();
    } catch (error) {
      if (controller.signal.aborted) throw new Error("Copilot request timed out.");
      if (error instanceof SyntaxError) throw new Error("Copilot returned malformed JSON.");
      throw new Error("Could not read the Copilot response.");
    }

    return body;
  } finally {
    clearTimeout(timeout);
  }
}
