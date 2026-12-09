/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the app calls /api/..., and the dev server forwards it to the API without the
// prefix. Same origin for the browser, so no CORS locally (on AWS the Function URL answers CORS,
// ADR-022). VITE_PROXY_TARGET is the API's address: the host's port 8000 by default, the `api`
// service inside docker compose.
const apiTarget = process.env.VITE_PROXY_TARGET ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true, // the Function URL's CORS allows exactly http://localhost:5173
    // In docker compose the code is a bind mount, whose changes arrive without file events.
    ...(process.env.VITE_USE_POLLING ? { watch: { usePolling: true, interval: 300 } } : {}),
    proxy: {
      "/api": {
        target: apiTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    restoreMocks: true,
  },
});
