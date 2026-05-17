import { useState } from "react";
import ProjectsPage from "./pages/ProjectsPage";
import CopilotPage from "./pages/CopilotPage";
import AnalysisPage from "./pages/AnalysisPage";
import HealthPage from "./pages/HealthPage";
import "./styles/Globals.css";

const NAV_ITEMS = [
  { id: "copilot",  label: "Copilot",   icon: "ti-robot",       page: CopilotPage  },
  { id: "projects", label: "Projects",  icon: "ti-folder",      page: ProjectsPage },
  { id: "analysis", label: "Analysis",  icon: "ti-chart-dots",  page: AnalysisPage },
  { id: "health",   label: "Health",    icon: "ti-heart-rate-monitor", page: HealthPage },
];

export default function App() {
  const [active, setActive] = useState("copilot");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const ActivePage = NAV_ITEMS.find(n => n.id === active)?.page ?? CopilotPage;

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "open" : "closed"}`}>
        <div className="sidebar-logo">
          <i className="ti ti-brain" aria-hidden="true" />
          {sidebarOpen && <span>Java Copilot</span>}
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map(item => (
            <button
              key={item.id}
              className={`nav-item ${active === item.id ? "active" : ""}`}
              onClick={() => setActive(item.id)}
              aria-current={active === item.id ? "page" : undefined}
            >
              <i className={`ti ${item.icon}`} aria-hidden="true" />
              {sidebarOpen && <span>{item.label}</span>}
            </button>
          ))}
        </nav>

        <button
          className="sidebar-toggle"
          onClick={() => setSidebarOpen(o => !o)}
          aria-label={sidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
        >
          <i className={`ti ${sidebarOpen ? "ti-layout-sidebar-left-collapse" : "ti-layout-sidebar-left-expand"}`} aria-hidden="true" />
        </button>
      </aside>

      <main className="main-content">
        <ActivePage />
      </main>
    </div>
  );
}