import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";
const proxy = { "/api": "http://127.0.0.1:8002" };
export default defineConfig({
  plugins: [tailwindcss()],
  server: { proxy, port: 5173, strictPort: true },
  preview: { proxy },
});
