import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// The API runs on 8010 by default (8000 is reserved by Hyper-V/WSL on many Windows machines).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react(), tailwindcss()],
    server: {
      proxy: { "/api": env.API_PROXY_TARGET || "http://127.0.0.1:8010" },
    },
  };
});
