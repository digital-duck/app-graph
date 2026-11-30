import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5174,
    proxy: {
      "/expenses": "http://localhost:8001",
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
