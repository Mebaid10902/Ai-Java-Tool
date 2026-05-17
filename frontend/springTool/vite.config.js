import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // Proxy all /copilot, /projects, /analysis, /ingestion, /health to your FastAPI
      "/copilot":   { target: "http://localhost:8000", changeOrigin: true },
      "/projects":  { target: "http://localhost:8000", changeOrigin: true },
      "/analysis":  { target: "http://localhost:8000", changeOrigin: true },
      "/ingestion": { target: "http://localhost:8000", changeOrigin: true },
      "/health":    { target: "http://localhost:8000", changeOrigin: true },
    },
  },
});