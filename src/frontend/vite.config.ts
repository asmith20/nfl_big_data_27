import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The backend is expected at http://127.0.0.1:8000 (`just dev` in src/backend).
// Requests to /api/* are proxied there with the /api prefix stripped, so the
// browser only ever talks to the Vite origin and the API needs no CORS setup.
const apiTarget = process.env.API_URL ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: apiTarget,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
