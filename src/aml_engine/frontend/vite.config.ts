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
      '@': path.resolve(import.meta.dirname, './src'),
    },
  },
  build: {
    chunkSizeWarningLimit: 1500,
    rolldownOptions: {
      output: {
        manualChunks(id) {
          if (id.includes('/node_modules/react/') || id.includes('/node_modules/react-dom/') || id.includes('/node_modules/scheduler/')) {
            return 'react-vendor'
          }
          if (id.includes('/node_modules/@tanstack/react-query/') || id.includes('/node_modules/@tanstack/query-core/')) {
            return 'query-vendor'
          }
          if (id.includes('/node_modules/@xyflow/') || id.includes('/node_modules/d3-') || id.includes('/node_modules/dagre-d3-es/')) {
            return 'flow-vendor'
          }
          if (id.includes('/node_modules/elkjs/')) {
            return 'elk-layout'
          }
          if (id.includes('/node_modules/@radix-ui/') || id.includes('/node_modules/cmdk/')) {
            return 'ui-vendor'
          }
          if (id.includes('/node_modules/lucide-react/')) {
            return 'icons-vendor'
          }
          return undefined
        },
      },
    },
  },
  server: {
    host: '127.0.0.1',
    strictPort: true,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/agentic': 'http://127.0.0.1:8000',
      '/orchestration': 'http://127.0.0.1:8000',
      '/observability': 'http://127.0.0.1:8000',
      '/reporting': 'http://127.0.0.1:8000',
      '/auth': 'http://127.0.0.1:8000',
      '/investigations': 'http://127.0.0.1:8000',
      '/transactions': 'http://127.0.0.1:8000',
      '/alerts': 'http://127.0.0.1:8000',
      '/edd': 'http://127.0.0.1:8000',
      '/evidence': 'http://127.0.0.1:8000',
      '/graph': 'http://127.0.0.1:8000',
      '/dashboard': 'http://127.0.0.1:8000',
      '/rules': 'http://127.0.0.1:8000',
      '/rag': 'http://127.0.0.1:8000',
      '/jobs': 'http://127.0.0.1:8000',
      '/exports': 'http://127.0.0.1:8000',
      '/evaluation': 'http://127.0.0.1:8000',
      '/agents': 'http://127.0.0.1:8000',
      '/mcp_server': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    },
  },
}))
