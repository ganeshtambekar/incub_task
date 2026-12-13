import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

// In development the SPA talks to the FastAPI server through this proxy,
// so no CORS setup is needed. In production set VITE_API_URL instead.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.js',
    css: false,
    coverage: { provider: 'v8', include: ['src/lib/**', 'src/components/**'] },
  },
})
