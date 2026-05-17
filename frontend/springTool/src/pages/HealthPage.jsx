import { useState, useEffect } from "react";
import { health as healthApi, copilot as copilotApi } from "../api";

export default function HealthPage() {
  const [systemHealth, setSystemHealth] = useState(null);
  const [projectHealth, setProjectHealth] = useState(null);
  const [project, setProject] = useState("default");
  const [loadingSystem, setLoadingSystem] = useState(false);
  const [loadingProject, setLoadingProject] = useState(false);
  const [error, setError] = useState(null);

  async function loadSystemHealth() {
    setLoadingSystem(true);
    setError(null);
    try {
      const data = await healthApi.check();
      setSystemHealth(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoadingSystem(false);
    }
  }

  async function loadProjectHealth() {
    if (!project.trim()) return;
    setLoadingProject(true);
    setError(null);
    try {
      const data = await copilotApi.healthCheck(project);
      setProjectHealth(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoadingProject(false);
    }
  }

  useEffect(() => { loadSystemHealth(); }, []);

  return (
    <div>
      <div className="page-header">
        <h1>Health</h1>
        <p>System status and project quality metrics</p>
      </div>

      <div className="page-body">
        {error && (
          <div style={{ padding: "12px 16px", background: "var(--danger-soft)", border: "1px solid var(--danger)", borderRadius: "var(--radius)", color: "var(--danger)", marginBottom: 20, fontSize: 13 }}>
            <i className="ti ti-alert-circle" aria-hidden="true" style={{ marginRight: 6 }} />
            {error}
          </div>
        )}

        {/* System health */}
        <div style={{ marginBottom: 24 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
            <h2 style={{ fontSize: 15, fontWeight: 600 }}>System status</h2>
            <button className="btn" onClick={loadSystemHealth} disabled={loadingSystem}>
              {loadingSystem ? <span className="spinner" /> : <i className="ti ti-refresh" aria-hidden="true" />}
              Refresh
            </button>
          </div>

          {loadingSystem && !systemHealth ? (
            <div style={{ textAlign: "center", padding: "30px 0" }}>
              <span className="spinner" style={{ width: 24, height: 24, borderWidth: 3 }} />
            </div>
          ) : systemHealth ? (
            <SystemHealthCard data={systemHealth} />
          ) : null}
        </div>

        <hr className="divider" />

        {/* Project health */}
        <div>
          <h2 style={{ fontSize: 15, fontWeight: 600, marginBottom: 14 }}>Project health check</h2>

          <div className="card" style={{ marginBottom: 16 }}>
            <div style={{ display: "flex", gap: 10, alignItems: "flex-end" }}>
              <div style={{ flex: 1 }}>
                <label style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>Project name</label>
                <input type="text" value={project} onChange={e => setProject(e.target.value)} placeholder="default"
                  onKeyDown={e => e.key === "Enter" && loadProjectHealth()} />
              </div>
              <button className="btn btn-primary" onClick={loadProjectHealth} disabled={loadingProject || !project.trim()} style={{ minWidth: 120, justifyContent: "center" }}>
                {loadingProject ? <><span className="spinner" /> Checking…</> : <><i className="ti ti-heart-rate-monitor" aria-hidden="true" /> Check</>}
              </button>
            </div>
          </div>

          {projectHealth && <ProjectHealthCard data={projectHealth} />}
        </div>
      </div>
    </div>
  );
}

function SystemHealthCard({ data }) {
  const overallOk = data.status === "healthy";
  return (
    <div className="card">
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20 }}>
        <div style={{
          width: 10, height: 10, borderRadius: "50%",
          background: overallOk ? "var(--success)" : "var(--danger)",
          boxShadow: `0 0 0 3px ${overallOk ? "var(--success-soft)" : "var(--danger-soft)"}`
        }} />
        <span style={{ fontWeight: 600, fontSize: 14, color: overallOk ? "var(--success)" : "var(--danger)" }}>
          {overallOk ? "All systems operational" : "Issues detected"}
        </span>
        <span style={{ fontSize: 12, color: "var(--text-muted)", marginLeft: "auto" }}>
          {new Date(data.timestamp).toLocaleTimeString()}
        </span>
      </div>

      {/* Services */}
      <div style={{ marginBottom: 16 }}>
        <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10 }}>Services</div>
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {Object.entries(data.services ?? {}).map(([name, status]) => (
            <ServiceRow key={name} name={name} status={status} />
          ))}
        </div>
      </div>

      {/* DB status */}
      {data.database_status && (
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10 }}>Databases</div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {Object.entries(data.database_status).map(([name, status]) => (
              <ServiceRow key={name} name={name} status={status} />
            ))}
          </div>
        </div>
      )}

      {/* Project count */}
      <div style={{ display: "inline-flex", alignItems: "center", gap: 8, padding: "8px 12px", background: "var(--bg-surface)", borderRadius: "var(--radius)" }}>
        <i className="ti ti-folder" style={{ fontSize: 16, color: "var(--text-muted)" }} aria-hidden="true" />
        <span style={{ fontSize: 13, color: "var(--text-secondary)" }}>
          <strong style={{ color: "var(--text-primary)" }}>{data.project_count}</strong> project{data.project_count !== 1 ? "s" : ""} loaded
        </span>
      </div>
    </div>
  );
}

function ServiceRow({ name, status }) {
  const ok = status === "healthy";
  const notConf = status === "not_configured";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "7px 10px", background: "var(--bg-surface)", borderRadius: "var(--radius)" }}>
      <div style={{
        width: 7, height: 7, borderRadius: "50%", flexShrink: 0,
        background: notConf ? "var(--text-muted)" : ok ? "var(--success)" : "var(--danger)"
      }} />
      <span style={{ fontSize: 13, flex: 1, textTransform: "capitalize" }}>{name.replace(/_/g, " ")}</span>
      <span style={{
        fontSize: 11.5,
        color: notConf ? "var(--text-muted)" : ok ? "var(--success)" : "var(--danger)"
      }}>
        {status}
      </span>
    </div>
  );
}

function ProjectHealthCard({ data }) {
  const scores = [
    { label: "Quality",     value: data.quality_score,     icon: "ti-star" },
    { label: "Security",    value: data.security_score,    icon: "ti-shield" },
    { label: "Performance", value: data.performance_score, icon: "ti-gauge" },
    { label: "Validation",  value: data.validation_score,  icon: "ti-check" },
  ].filter(s => s.value != null);

  const status = data.overall_status ?? "unknown";
  const isHealthy = status === "healthy";

  return (
    <div className="card">
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 20 }}>
        <span className={`badge ${isHealthy ? "badge-success" : "badge-warning"}`} style={{ fontSize: 13, padding: "4px 12px" }}>
          <i className={`ti ${isHealthy ? "ti-check" : "ti-alert-triangle"}`} aria-hidden="true" />
          {status.replace(/_/g, " ")}
        </span>
      </div>

      {scores.length > 0 && (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: 12, marginBottom: 20 }}>
          {scores.map(s => <ScoreCard key={s.label} {...s} />)}
        </div>
      )}

      {data.detailed_report && (
        <>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Detailed report</div>
          <div style={{
            background: "var(--bg-surface)", borderRadius: "var(--radius)", padding: "14px 16px",
            fontSize: 13, lineHeight: 1.75, whiteSpace: "pre-wrap", color: "var(--text-primary)",
            maxHeight: 350, overflowY: "auto"
          }}>
            {data.detailed_report}
          </div>
        </>
      )}
    </div>
  );
}

function ScoreCard({ label, value, icon }) {
  const pct = Math.round(value * 100);
  const color = pct >= 70 ? "var(--success)" : pct >= 40 ? "var(--warning)" : "var(--danger)";
  return (
    <div style={{ background: "var(--bg-surface)", borderRadius: "var(--radius)", padding: "14px", textAlign: "center" }}>
      <i className={`ti ${icon}`} style={{ fontSize: 22, color, display: "block", marginBottom: 8 }} aria-hidden="true" />
      <div style={{ fontSize: 22, fontWeight: 600, color, marginBottom: 4 }}>{pct}%</div>
      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{label}</div>
    </div>
  );
}