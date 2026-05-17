import { useState } from "react";
import { analysis as api } from "../api";

const ANALYSES = [
  { id: "database",      label: "Database",      icon: "ti-database",           answerKey: "schema_analysis",       color: "var(--accent)" },
  { id: "documentation", label: "Documentation",  icon: "ti-book",               answerKey: "coverage_analysis",     color: "var(--success)" },
  { id: "configuration", label: "Configuration",  icon: "ti-settings",           answerKey: "audit_report",          color: "var(--warning)" },
  { id: "dependencies",  label: "Dependencies",   icon: "ti-hierarchy",          answerKey: "dependency_report",     color: "#a78bfa" },
  { id: "security",      label: "Security",       icon: "ti-shield-check",       answerKey: "security_report",       color: "var(--danger)" },
  { id: "batchJob",      label: "Batch job",      icon: "ti-player-play",        answerKey: "explanation",           color: "#34d399" },
  { id: "methodCalls",   label: "Method calls",   icon: "ti-binary-tree",        answerKey: "visualization",         color: "#f472b6" },
];

export default function AnalysisPage() {
  const [selected, setSelected] = useState("database");
  const [project, setProject] = useState("default");
  const [extra, setExtra] = useState("");   // job name OR method name
  const [maxDepth, setMaxDepth] = useState(5);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const current = ANALYSES.find(a => a.id === selected);
  const needsExtra = selected === "batchJob" || selected === "methodCalls";

  async function run() {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      let data;
      switch (selected) {
        case "database":      data = await api.database(project); break;
        case "documentation": data = await api.documentation(project); break;
        case "configuration": data = await api.configuration(project); break;
        case "dependencies":  data = await api.dependencies(project); break;
        case "security":      data = await api.security(project); break;
        case "batchJob":      data = await api.batchJob(project, extra); break;
        case "methodCalls":   data = await api.methodCalls(project, extra, maxDepth); break;
      }
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Analysis</h1>
        <p>Deep-dive into specific aspects of your project</p>
      </div>

      <div className="page-body">
        {/* Analysis type grid */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))", gap: 10, marginBottom: 20 }}>
          {ANALYSES.map(a => (
            <button
              key={a.id}
              onClick={() => { setSelected(a.id); setResult(null); setError(null); }}
              style={{
                display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 8,
                padding: "14px 14px",
                background: selected === a.id ? "var(--bg-card)" : "var(--bg-surface)",
                border: `1px solid ${selected === a.id ? a.color : "var(--border)"}`,
                borderRadius: "var(--radius-lg)",
                cursor: "pointer",
                transition: "all 0.15s",
                textAlign: "left",
              }}
            >
              <i className={`ti ${a.icon}`} style={{ fontSize: 20, color: selected === a.id ? a.color : "var(--text-muted)" }} aria-hidden="true" />
              <span style={{ fontSize: 13, fontWeight: 500, color: selected === a.id ? "var(--text-primary)" : "var(--text-secondary)" }}>
                {a.label}
              </span>
            </button>
          ))}
        </div>

        {/* Run panel */}
        <div className="card" style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
            <div style={{ flex: 1, minWidth: 150 }}>
              <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Project</label>
              <input type="text" value={project} onChange={e => setProject(e.target.value)} placeholder="default" />
            </div>

            {selected === "batchJob" && (
              <div style={{ flex: 1, minWidth: 150 }}>
                <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Job name</label>
                <input type="text" value={extra} onChange={e => setExtra(e.target.value)} placeholder="e.g. orderProcessingJob" />
              </div>
            )}

            {selected === "methodCalls" && (
              <>
                <div style={{ flex: 1, minWidth: 150 }}>
                  <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Method name</label>
                  <input type="text" value={extra} onChange={e => setExtra(e.target.value)} placeholder="e.g. createUser" />
                </div>
                <div style={{ width: 100 }}>
                  <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Max depth</label>
                  <input type="number" min={1} max={15} value={maxDepth} onChange={e => setMaxDepth(Number(e.target.value))} />
                </div>
              </>
            )}

            <button
              className="btn btn-primary"
              onClick={run}
              disabled={loading || !project.trim() || (needsExtra && !extra.trim())}
              style={{ alignSelf: "flex-end", minWidth: 120, justifyContent: "center" }}
            >
              {loading
                ? <><span className="spinner" /> Running…</>
                : <><i className={`ti ${current.icon}`} aria-hidden="true" /> Run {current.label}</>
              }
            </button>
          </div>
        </div>

        {/* Error */}
        {error && (
          <div style={{ padding: "12px 16px", background: "var(--danger-soft)", border: "1px solid var(--danger)", borderRadius: "var(--radius)", color: "var(--danger)", marginBottom: 20, fontSize: 13 }}>
            <i className="ti ti-alert-circle" aria-hidden="true" style={{ marginRight: 6 }} />
            {error}
          </div>
        )}

        {/* Results */}
        {result && <AnalysisResult result={result} type={selected} answerKey={current.answerKey} color={current.color} />}
      </div>
    </div>
  );
}

function AnalysisResult({ result, type, answerKey, color }) {
  const mainText = result[answerKey] ?? "";

  // Score field if present
  const scoreField = result.security_score ?? result.coverage_score;

  return (
    <div className="card">
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16 }}>
        <div style={{ width: 6, height: 20, background: color, borderRadius: 3 }} />
        <span style={{ fontWeight: 600, fontSize: 14, textTransform: "capitalize" }}>
          {type.replace(/([A-Z])/g, " $1")} results
        </span>
        {scoreField != null && (
          <span className={`badge ${scoreField > 0.7 ? "badge-success" : scoreField > 0.4 ? "badge-warning" : "badge-danger"}`} style={{ marginLeft: "auto" }}>
            Score {Math.round(scoreField * 100)}%
          </span>
        )}
      </div>

      {/* Main text/explanation */}
      {mainText && (
        <div style={{
          background: "var(--bg-surface)",
          borderRadius: "var(--radius)",
          padding: "14px 16px",
          fontSize: 13,
          fontFamily: type === "batchJob" || type === "methodCalls" ? "var(--font-mono)" : "var(--font-sans)",
          lineHeight: 1.75,
          whiteSpace: "pre-wrap",
          color: "var(--text-primary)",
          marginBottom: 16,
          maxHeight: 400,
          overflowY: "auto",
        }}>
          {mainText}
        </div>
      )}

      {/* Extra fields grid */}
      <ExtraFields result={result} type={type} />
    </div>
  );
}

function ExtraFields({ result, type }) {
  const extras = [];

  // Security: vulnerabilities list
  if (result.vulnerabilities?.length) {
    extras.push(
      <ListSection key="vuln" title="Vulnerabilities" icon="ti-shield-x" color="var(--danger)" items={result.vulnerabilities} />
    );
  }
  // Secrets found
  if (result.secrets_found?.length) {
    extras.push(
      <ListSection key="secrets" title="Secrets found" icon="ti-key" color="var(--warning)" items={result.secrets_found} />
    );
  }
  // Config issues
  if (result.configuration_issues?.length) {
    extras.push(
      <ListSection key="cfg" title="Configuration issues" icon="ti-settings-exclamation" color="var(--warning)" items={result.configuration_issues} />
    );
  }
  // Anti-patterns
  if (result.anti_patterns?.length) {
    extras.push(
      <ListSection key="ap" title="Anti-patterns" icon="ti-ban" color="var(--danger)" items={result.anti_patterns} />
    );
  }
  // Circular deps
  if (result.circular_dependencies && Object.keys(result.circular_dependencies).length) {
    extras.push(
      <JsonSection key="circ" title="Circular dependencies" icon="ti-refresh-alert" color="var(--danger)" data={result.circular_dependencies} />
    );
  }

  if (extras.length === 0) return null;
  return <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>{extras}</div>;
}

function ListSection({ title, icon, color, items }) {
  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
        <i className={`ti ${icon}`} style={{ fontSize: 15, color }} aria-hidden="true" />
        <span style={{ fontSize: 12, fontWeight: 600, color }}>{title}</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
        {items.slice(0, 10).map((item, i) => (
          <div key={i} style={{ padding: "7px 10px", background: "var(--bg-surface)", borderRadius: "var(--radius)", fontSize: 12.5, color: "var(--text-secondary)" }}>
            {typeof item === "string" ? item : JSON.stringify(item)}
          </div>
        ))}
        {items.length > 10 && <div style={{ fontSize: 12, color: "var(--text-muted)", paddingLeft: 10 }}>+{items.length - 10} more</div>}
      </div>
    </div>
  );
}

function JsonSection({ title, icon, color, data }) {
  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
        <i className={`ti ${icon}`} style={{ fontSize: 15, color }} aria-hidden="true" />
        <span style={{ fontSize: 12, fontWeight: 600, color }}>{title}</span>
      </div>
      <pre style={{ padding: "10px 12px", background: "var(--bg-surface)", borderRadius: "var(--radius)", fontSize: 12, color: "var(--text-secondary)", overflowX: "auto" }}>
        {JSON.stringify(data, null, 2)}
      </pre>
    </div>
  );
}