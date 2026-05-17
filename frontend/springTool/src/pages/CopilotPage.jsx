import { useState, useRef, useEffect } from "react";
import { copilot as api } from "../api";

const MODES = [
  { id: "ask",          label: "Ask",          icon: "ti-message-circle",   desc: "General question about your codebase" },
  { id: "error",        label: "Error",        icon: "ti-bug",              desc: "Analyze an error from logs" },
  { id: "performance",  label: "Performance",  icon: "ti-gauge",            desc: "Investigate performance issues" },
];

export default function CopilotPage() {
  const [mode, setMode] = useState("ask");
  const [project, setProject] = useState("default");
  const [question, setQuestion] = useState("");
  const [context, setContext] = useState("");
  const [details, setDetails] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const textareaRef = useRef();
  const resultRef = useRef();

  function handleKeyDown(e) {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) submit();
  }

  async function submit() {
    if (!question.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      let data;
      if (mode === "ask") {
        data = await api.ask(question, project, details);
      } else if (mode === "error") {
        data = await api.analyzeError(project, question, context || undefined);
      } else {
        data = await api.analyzePerformance(project, question);
      }
      setResult(data);
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Java Copilot</h1>
        <p>Ask questions about your codebase using AI-powered analysis</p>
      </div>

      <div className="page-body" style={{ maxWidth: 820 }}>
        {/* Mode selector */}
        <div style={{ display: "flex", gap: 8, marginBottom: 20 }}>
          {MODES.map(m => (
            <button
              key={m.id}
              onClick={() => { setMode(m.id); setResult(null); setError(null); }}
              className={`btn ${mode === m.id ? "btn-primary" : ""}`}
              style={{ flex: 1, justifyContent: "center", flexDirection: "column", padding: "10px 12px", height: "auto", gap: 4 }}
            >
              <i className={`ti ${m.icon}`} style={{ fontSize: 18 }} aria-hidden="true" />
              <span>{m.label}</span>
            </button>
          ))}
        </div>

        {/* Form card */}
        <div className="card" style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", gap: 10, marginBottom: 14 }}>
            <div style={{ flex: 1 }}>
              <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Project</label>
              <input
                type="text"
                value={project}
                onChange={e => setProject(e.target.value)}
                placeholder="default"
              />
            </div>
            {mode === "ask" && (
              <div style={{ display: "flex", alignItems: "flex-end" }}>
                <label style={{ display: "flex", alignItems: "center", gap: 7, fontSize: 13, color: "var(--text-secondary)", cursor: "pointer", paddingBottom: 9 }}>
                  <input
                    type="checkbox"
                    checked={details}
                    onChange={e => setDetails(e.target.checked)}
                    style={{ width: "auto", accentColor: "var(--accent)" }}
                  />
                  Detailed analysis
                </label>
              </div>
            )}
          </div>

          <div style={{ marginBottom: mode === "error" ? 14 : 0 }}>
            <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>
              {mode === "ask" ? "Question" : mode === "error" ? "Log / error message" : "Describe the performance issue"}
            </label>
            <textarea
              ref={textareaRef}
              rows={4}
              value={question}
              onChange={e => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={PLACEHOLDER[mode]}
            />
          </div>

          {mode === "error" && (
            <div style={{ marginBottom: 0 }}>
              <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Context (optional)</label>
              <input type="text" value={context} onChange={e => setContext(e.target.value)} placeholder="Additional context…" />
            </div>
          )}

          <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 14 }}>
            <span style={{ fontSize: 12, color: "var(--text-muted)", marginRight: "auto", alignSelf: "center" }}>
              ⌘ + Enter to submit
            </span>
            <button
              className="btn btn-primary"
              onClick={submit}
              disabled={loading || !question.trim()}
              style={{ minWidth: 110, justifyContent: "center" }}
            >
              {loading ? <span className="spinner" /> : <i className="ti ti-send" aria-hidden="true" />}
              {loading ? "Analyzing…" : "Ask"}
            </button>
          </div>
        </div>

        {/* Error banner */}
        {error && (
          <div style={{ padding: "12px 16px", background: "var(--danger-soft)", border: "1px solid var(--danger)", borderRadius: "var(--radius)", color: "var(--danger)", marginBottom: 20, fontSize: 13 }}>
            <i className="ti ti-alert-circle" aria-hidden="true" style={{ marginRight: 6 }} />
            {error}
          </div>
        )}

        {/* Result */}
        {result && <ResultCard result={result} mode={mode} ref={resultRef} />}
      </div>
    </div>
  );
}

const PLACEHOLDER = {
  ask: "e.g. Analyze the UserService for security vulnerabilities",
  error: "Paste the stack trace or error log here…",
  performance: "e.g. The /api/orders endpoint is slow under load",
};

import { forwardRef } from "react";

const ResultCard = forwardRef(function ResultCard({ result, mode }, ref) {
  const answer = result.answer ?? result.analysis ?? result.root_cause ?? result.performance_report ?? "";
  const score = result.quality_score ?? result.confidence_score;

  return (
    <div className="card" ref={ref}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
        <i className="ti ti-sparkles" style={{ fontSize: 18, color: "var(--accent)" }} aria-hidden="true" />
        <span style={{ fontWeight: 600, fontSize: 14 }}>Analysis result</span>
        {score != null && (
          <span className={`badge ${score > 0.7 ? "badge-success" : score > 0.4 ? "badge-warning" : "badge-danger"}`} style={{ marginLeft: "auto" }}>
            Quality {Math.round(score * 100)}%
          </span>
        )}
        {result.execution_time != null && (
          <span style={{ fontSize: 12, color: "var(--text-muted)" }}>{result.execution_time.toFixed(2)}s</span>
        )}
      </div>

      {/* Main answer */}
      <div style={{
        background: "var(--bg-surface)",
        borderRadius: "var(--radius)",
        padding: "14px 16px",
        fontSize: 13.5,
        lineHeight: 1.75,
        whiteSpace: "pre-wrap",
        color: "var(--text-primary)",
        marginBottom: (result.parsers_used?.length || result.metadata) ? 16 : 0
      }}>
        {answer || "No answer returned."}
      </div>

      {/* Parsers used */}
      {result.parsers_used?.length > 0 && (
        <div style={{ marginBottom: result.metadata ? 16 : 0 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Parsers used</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {result.parsers_used.map(p => (
              <span key={p} className="badge badge-muted">{p}</span>
            ))}
          </div>
        </div>
      )}

      {/* Metadata scores */}
      {result.metadata && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(110px, 1fr))", gap: 10 }}>
          {Object.entries(result.metadata).filter(([,v]) => v != null).map(([k, v]) => (
            <MetaScore key={k} label={k.replace(/_/g, " ")} value={v} />
          ))}
        </div>
      )}

      {/* Error analysis extras */}
      {result.code_location?.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Code locations</div>
          {result.code_location.map((loc, i) => (
            <div key={i} style={{ padding: "8px 12px", background: "var(--bg-surface)", borderRadius: "var(--radius)", fontSize: 12.5, fontFamily: "var(--font-mono)", marginBottom: 6, color: "var(--text-secondary)" }}>
              {JSON.stringify(loc)}
            </div>
          ))}
        </div>
      )}

      {/* Performance bottlenecks */}
      {result.bottlenecks?.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Bottlenecks</div>
          {result.bottlenecks.map((b, i) => (
            <div key={i} style={{ padding: "8px 12px", background: "var(--warning-soft)", borderRadius: "var(--radius)", fontSize: 13, marginBottom: 6, color: "var(--warning)" }}>
              <i className="ti ti-alert-triangle" aria-hidden="true" style={{ marginRight: 6 }} />
              {typeof b === "string" ? b : JSON.stringify(b)}
            </div>
          ))}
        </div>
      )}
    </div>
  );
});

function MetaScore({ label, value }) {
  const isNum = typeof value === "number";
  const pct = isNum ? Math.round(value * 100) : null;
  return (
    <div style={{ background: "var(--bg-surface)", borderRadius: "var(--radius)", padding: "10px 12px" }}>
      <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4, textTransform: "capitalize" }}>{label}</div>
      <div style={{ fontWeight: 600, fontSize: 15, color: pct != null ? scoreColor(pct) : "var(--text-primary)" }}>
        {pct != null ? `${pct}%` : String(value)}
      </div>
    </div>
  );
}

function scoreColor(pct) {
  if (pct >= 70) return "var(--success)";
  if (pct >= 40) return "var(--warning)";
  return "var(--danger)";
}