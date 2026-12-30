import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: "./",
  // Em desenvolvimento, a API roda separada (python -m desktop.launcher --server).
  server: { proxy: { "/api": "http://127.0.0.1:8756" } },
});
