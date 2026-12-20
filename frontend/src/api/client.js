const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(message, { code = "UNKNOWN_ERROR", status = 0, detail = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.detail = detail;
  }
}

async function request(path, { method = "GET", body = undefined, timeoutMs = 15000 } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  const headers = { Accept: "application/json" };
  const options = {
    method,
    headers,
    signal: controller.signal,
  };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch (err) {
    clearTimeout(timer);
    if (err && err.name === "AbortError") {
      throw new ApiError(
        "The request timed out. The backend may still be initialising the semantic model.",
        { code: "REQUEST_TIMEOUT", status: 0 }
      );
    }
    throw new ApiError(
      "Unable to reach the ResearchRadar backend. Confirm FastAPI is running on port 8000.",
      { code: "NETWORK_ERROR", status: 0 }
    );
  }

  clearTimeout(timer);

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    const errObj = payload && payload.error ? payload.error : null;
    throw new ApiError(
      (errObj && errObj.message) || `Request failed with status ${response.status}.`,
      {
        code: (errObj && errObj.code) || `HTTP_${response.status}`,
        status: response.status,
        detail: errObj ? errObj.detail : null,
      }
    );
  }

  return payload;
}

export function getHealth() {
  return request("/health", { timeoutMs: 5000 });
}

export function searchPapers({
  query,
  max_results = 30,
  year_from = null,
  year_to = null,
  refresh = false,
  mode = "auto",
  include_without_abstract = false,
}) {
  const payload = {
    query,
    max_results,
    refresh,
    mode,
    include_without_abstract,
  };
  if (year_from !== null && year_from !== "") {
    payload.year_from = Number(year_from);
  }
  if (year_to !== null && year_to !== "") {
    payload.year_to = Number(year_to);
  }
  // Allow up to 90s on first cold-start search (embedding model load + OpenAlex).
  return request("/search", { method: "POST", body: payload, timeoutMs: 90000 });
}

export function getSearchHistory(limit = 10, offset = 0) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  return request(`/searches?${params.toString()}`);
}

export function getSearchById(searchId) {
  return request(`/searches/${encodeURIComponent(searchId)}`);
}

export function getRelatedPapers(paperId, { search_id = null, top_k = 5, mode = "auto" } = {}) {
  const params = new URLSearchParams({
    top_k: String(top_k),
    mode,
  });
  if (search_id !== null && search_id !== undefined) {
    params.set("search_id", String(search_id));
  }
  return request(`/papers/${encodeURIComponent(paperId)}/related?${params.toString()}`, {
    timeoutMs: 45000,
  });
}

export function comparePapers({ paper_a_id, paper_b_id, mode = "auto" }) {
  return request("/compare", {
    method: "POST",
    body: { paper_a_id, paper_b_id, mode },
    timeoutMs: 45000,
  });
}

export function getSearchInsights(searchId) {
  return request(`/searches/${encodeURIComponent(searchId)}/insights`);
}
