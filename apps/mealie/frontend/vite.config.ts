import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5176,
    proxy: {
      "/recipes": "http://localhost:8003",
      "/tags": "http://localhost:8003",
      "/categories": "http://localhost:8003",
      "/tools": "http://localhost:8003",
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
