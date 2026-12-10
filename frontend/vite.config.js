import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const entorno = loadEnv(mode, '.', '');
  // Backend al que el servidor de desarrollo reenvia /api (evita CORS en local).
  const destinoApi = entorno.VITE_PROXY_API || 'http://localhost:8000';

  return {
    devtools: {
      // Remove this `apply` property to enable devtools for build as well
      apply: 'serve',
    },
    plugins: [react()],
    server: {
      proxy: {
        '/api': { target: destinoApi, changeOrigin: true },
      },
    },
  };
});
