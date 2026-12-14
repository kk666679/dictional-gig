import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import path from 'path'
import { defineConfig } from 'vite'

export default defineConfig(({ command }) => ({
  // Serve built assets under FastAPI at /workbench; keep dev server at /.
  base: command === 'build' ? '/workbench/' : '/',
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/auth': 'http://localhost:8000',
      '/investigations': 'http://localhost:8000',
      '/transactions': 'http://localhost:8000',
      '/alerts': 'http://localhost:8000',
      '/evidence': 'http://localhost:8000',
      '/graph': 'http://localhost:8000',
      '/dashboard': 'http://localhost:8000',
    },
  },
}))
