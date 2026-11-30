import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ mode }) => {
  const { PCONFIG_API_TARGET = 'http://127.0.0.1:8000' } = loadEnv(mode, '.', 'PCONFIG_')
  // Preserve the browser Origin and the /auth path of the refresh cookie.
  const proxy = {
    '/auth': { target: PCONFIG_API_TARGET },
    '/configuration': { target: PCONFIG_API_TARGET, ws: true },
    '/components': { target: PCONFIG_API_TARGET },
    '/users': { target: PCONFIG_API_TARGET },
  }

  return {
    plugins: [react(), tailwindcss()],
    server: { port: 5173, strictPort: true, proxy },
    preview: { port: 5173, strictPort: true, proxy },
  }
})
