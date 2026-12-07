import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Local demo only: Flask remains a separate process.
// E2E uses an isolated loopback server; normal development remains on 5000.
const e2ePort = process.env.AURA_E2E === '1' ? process.env.AURA_E2E_BACKEND_PORT : '5000'
if (!/^\d{1,5}$/.test(e2ePort || '') || Number(e2ePort) < 1024 || Number(e2ePort) > 65535) throw new Error('Invalid local backend port')
const backend = `http://127.0.0.1:${e2ePort}`
const proxy = {
  '/api': { target: backend, changeOrigin: true },
  '/static': { target: backend, changeOrigin: true },
}
export default defineConfig({
  plugins: [react()],
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy },
  preview: { host: '127.0.0.1', port: 4173, strictPort: true, proxy },
})
