const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function request(method, path, body, isFormData = false) {
  const opts = {
    method,
    headers: isFormData ? {} : { "Content-Type": "application/json" },
    body: isFormData ? body : body ? JSON.stringify(body) : undefined,
  };
  const res = await fetch(`${BASE}${path}`, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Request failed");
  }
  return res.json();
}

// ── Copilot ──────────────────────────────────────────────────
export const copilot = {
  ask: (question, project = "default", include_details = false) =>
    request("POST", "/copilot/ask", { question, project, include_details }),

  analyzeError: (project, log_message, context) =>
    request("POST", "/copilot/analyze/error", { project, log_message, context }),

  analyzePerformance: (project, description) =>
    request("POST", `/copilot/analyze/performance?project=${encodeURIComponent(project)}&description=${encodeURIComponent(description)}`),

  healthCheck: (project) =>
    request("GET", `/copilot/health/${project}`),
};

// ── Projects ─────────────────────────────────────────────────
export const projects = {
  list: () =>
    request("GET", "/projects/list"),

  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return request("POST", "/projects/upload", fd, true);
  },

  delete: (name) =>
    request("DELETE", `/projects/${name}`),

  status: (name) =>
    request("GET", `/projects/${name}/status`),
};

// ── Ingestion ─────────────────────────────────────────────────
export const ingestion = {
  ingest: (name) =>
    request("POST", `/ingestion/ingest/${name}`),

  ingestAll: () =>
    request("POST", "/ingestion/ingest-all"),
};

// ── Analysis ─────────────────────────────────────────────────
export const analysis = {
  database: (project) =>
    request("GET", `/analysis/database/${project}`),

  documentation: (project) =>
    request("GET", `/analysis/documentation/${project}`),

  configuration: (project) =>
    request("GET", `/analysis/configuration/${project}`),

  dependencies: (project) =>
    request("POST", `/analysis/dependency/${project}`),

  security: (project) =>
    request("POST", `/analysis/security/${project}`),

  batchJob: (project, jobName) =>
    request("GET", `/analysis/batch/${project}/${jobName}`),

  methodCalls: (project, method, maxDepth = 5) =>
    request("GET", `/analysis/method-calls/${project}/${method}?max_depth=${maxDepth}`),
};

// ── Health ────────────────────────────────────────────────────
export const health = {
  check: () =>
    request("GET", "/health"),
};