import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // requests to /api/... are forwarded to FastAPI, so the browser sees one origin (no CORS)
    // 127.0.0.1 instead of localhost: Node resolves localhost to IPv6 (::1) first, uvicorn listens on IPv4
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
