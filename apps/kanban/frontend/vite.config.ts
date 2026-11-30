import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5175,
    proxy: {
      "/cards": "http://localhost:8002",
      "/board": "http://localhost:8002",
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
