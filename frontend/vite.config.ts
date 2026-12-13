import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The hosted demo only allows same-origin images, including small SVGs.
  build: { assetsInlineLimit: 0 },
  test: { environment: "jsdom", setupFiles: ["./src/test/setup.ts"] },
  server: {
    port: 5173,
    strictPort: true,
    proxy: { "/api": process.env.API_TARGET ?? "http://127.0.0.1:8000" },
  },
});
