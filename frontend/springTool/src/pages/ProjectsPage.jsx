import { useState, useEffect, useRef } from "react";
import { projects as api, ingestion } from "../api";

export default function ProjectsPage() {
  const [list, setList] = useState({ uploaded: [], processed: [] });
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [statusMap, setStatusMap] = useState({});
  const [ingestingMap, setIngestingMap] = useState({});
  const fileRef = useRef();

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await api.list();
      setList(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  async function handleUpload(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await api.upload(file);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setUploading(false);
      fileRef.current.value = "";
    }
  }

  async function handleDelete(name) {
    if (!confirm(`Delete project "${name}"?`)) return;
    try {
      await api.delete(name);
      await load();
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleStatus(name) {
    try {
      const s = await api.status(name);
      setStatusMap(m => ({ ...m, [name]: s }));
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleIngest(name) {
    setIngestingMap(m => ({ ...m, [name]: true }));
    try {
      await ingestion.ingest(name);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setIngestingMap(m => ({ ...m, [name]: false }));
    }
  }

  const allProjects = [
    ...list.uploaded.map(p => ({ ...p, kind: "uploaded" })),
    ...list.processed.map(p => ({ ...p, kind: "processed" })),
  ];

  return (
    <div>
      <div className="page-header">
        <h1>Projects</h1>
        <p>Upload and manage your codebases</p>
      </div>

      <div className="page-body">
        {/* Upload area */}
        <div className="card" style={{ marginBottom: 20 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
            <div>
              <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 2 }}>Upload project</div>
              <div style={{ fontSize: 12.5, color: "var(--text-secondary)" }}>ZIP file only · Java, Spring Boot, or any supported project</div>
            </div>
            <button
              className="btn btn-primary"
              onClick={() => fileRef.current?.click()}
              disabled={uploading}
            >
              {uploading ? <span className="spinner" /> : <i className="ti ti-upload" aria-hidden="true" />}
              {uploading ? "Uploading…" : "Choose ZIP"}
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".zip"
              style={{ display: "none" }}
              onChange={handleUpload}
            />
          </div>

          {error && (
            <div style={{ padding: "10px 12px", background: "var(--danger-soft)", border: "1px solid var(--danger)", borderRadius: "var(--radius)", color: "var(--danger)", fontSize: 13 }}>
              <i className="ti ti-alert-circle" aria-hidden="true" style={{ marginRight: 6 }} />
              {error}
            </div>
          )}
        </div>

        {/* Bulk actions */}
        {allProjects.length > 0 && (
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
            <span style={{ fontSize: 13, color: "var(--text-secondary)" }}>
              {allProjects.length} project{allProjects.length !== 1 ? "s" : ""}
            </span>
            <button className="btn" onClick={() => ingestion.ingestAll().catch(e => setError(e.message))}>
              <i className="ti ti-refresh" aria-hidden="true" />
              Re-ingest all
            </button>
          </div>
        )}

        {/* Project list */}
        {loading ? (
          <div style={{ textAlign: "center", padding: "40px 0", color: "var(--text-muted)" }}>
            <span className="spinner" style={{ width: 24, height: 24, borderWidth: 3 }} />
          </div>
        ) : allProjects.length === 0 ? (
          <EmptyState />
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {allProjects.map(p => (
              <ProjectRow
                key={p.name + p.kind}
                project={p}
                status={statusMap[p.name]}
                ingesting={ingestingMap[p.name]}
                onDelete={() => handleDelete(p.name)}
                onStatus={() => handleStatus(p.name)}
                onIngest={() => handleIngest(p.name)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ProjectRow({ project, status, ingesting, onDelete, onStatus, onIngest }) {
  const [expanded, setExpanded] = useState(false);
  const sizeKB = Math.round(project.size / 1024);

  return (
    <div className="card" style={{ padding: 0 }}>
      {/* Header row */}
      <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "14px 18px" }}>
        <div style={{
          width: 36, height: 36, borderRadius: "var(--radius)",
          background: "var(--accent-soft)", color: "var(--accent)",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 18, flexShrink: 0
        }}>
          <i className="ti ti-folder" aria-hidden="true" />
        </div>

        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 2, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {project.name}
          </div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            {sizeKB > 0 ? `${sizeKB} KB` : "< 1 KB"}
          </div>
        </div>

        <span className={`badge ${project.kind === "processed" ? "badge-success" : "badge-info"}`}>
          {project.kind}
        </span>

        <div style={{ display: "flex", gap: 6 }}>
          <button className="btn" onClick={onIngest} disabled={ingesting} title="Ingest">
            {ingesting ? <span className="spinner" /> : <i className="ti ti-database-import" aria-hidden="true" />}
            {ingesting ? "Ingesting…" : "Ingest"}
          </button>
          <button
            className="btn"
            onClick={() => { setExpanded(e => !e); if (!status) onStatus(); }}
            title="View status"
          >
            <i className="ti ti-info-circle" aria-hidden="true" />
          </button>
          <button className="btn btn-danger" onClick={onDelete} title="Delete">
            <i className="ti ti-trash" aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* Status panel */}
      {expanded && status && (
        <div style={{
          borderTop: "1px solid var(--border)",
          padding: "14px 18px",
          background: "var(--bg-surface)",
          borderRadius: "0 0 var(--radius-lg) var(--radius-lg)"
        }}>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(100px, 1fr))", gap: 12 }}>
            {Object.entries(status.file_counts ?? {}).map(([type, count]) => (
              <FileStat key={type} label={type} count={count} />
            ))}
          </div>
          <div style={{ marginTop: 12, fontSize: 12, color: "var(--text-muted)" }}>
            Total: <strong style={{ color: "var(--text-secondary)" }}>{status.total_files}</strong> files
          </div>
        </div>
      )}
    </div>
  );
}

function FileStat({ label, count }) {
  const icons = { java: "ti-coffee", log: "ti-file-description", sql: "ti-database", docs: "ti-markdown", config: "ti-settings" };
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <i className={`ti ${icons[label] ?? "ti-file"}`} style={{ fontSize: 16, color: "var(--text-muted)" }} aria-hidden="true" />
      <div>
        <div style={{ fontSize: 16, fontWeight: 600 }}>{count}</div>
        <div style={{ fontSize: 11, color: "var(--text-muted)" }}>{label}</div>
      </div>
    </div>
  );
}

function EmptyState() {
  return (
    <div style={{ textAlign: "center", padding: "60px 0", color: "var(--text-muted)" }}>
      <i className="ti ti-folder-off" style={{ fontSize: 40, display: "block", marginBottom: 12 }} aria-hidden="true" />
      <div style={{ fontSize: 14 }}>No projects yet</div>
      <div style={{ fontSize: 12.5, marginTop: 4 }}>Upload a ZIP file to get started</div>
    </div>
  );
}