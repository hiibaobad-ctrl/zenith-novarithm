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

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? ""
).trim().replace(/\/+$/, "");

export async function askCopilot(
  query: CopilotQuery
): Promise<CopilotResponse> {
  if (!API_BASE_URL) {
    throw new Error(
      "Live Copilot unavailable: backend URL has not been configured."
    );
  }

  const response = await fetch(
    `${API_BASE_URL}/api/copilot/query`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(query),
    }
  );

  const result = await response.json();

  if (!response.ok) {
    throw new Error(
      result.detail ?? `Copilot request failed (${response.status}).`
    );
  }

  if (typeof result.answer !== "string") {
    throw new Error("Invalid Copilot response format.");
  }

  return {
    answer: result.answer,
    evidence: result.evidence ?? [],
    uncertainty: result.uncertainty,
    missing_information: result.missing_information ?? [],
    trace_id: result.trace_id,
  };
}
