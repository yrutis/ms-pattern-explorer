import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import vuetify from 'vite-plugin-vuetify'

// `--mode demo` builds the demo, which computes in the browser instead of asking the backend
export default defineConfig(({ mode }) => ({
  // the demo runs from any folder of a static web server, e.g. on GitHub Pages
  base: mode === 'demo' ? './' : '/',
  // autoImport: only the Vuetify components the app uses end up in the bundle
  plugins: [vue(), vuetify({ autoImport: true })],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      // where requests go: the backend, or in the demo the Web Workers (src/api.js)
      '@request': fileURLToPath(
        new URL(mode === 'demo' ? './src/demo/client.js' : './src/request/backend.js', import.meta.url),
      ),
    },
  },
  server: {
    port: 8080,
  },
  build: {
    rolldownOptions: {
      output: {
        // Plotly and Vuetify change rarely: own chunks, so browsers keep them cached
        codeSplitting: {
          groups: [
            { name: 'plotly', test: /node_modules[\\/]plotly/ },
            { name: 'vuetify', test: /node_modules[\\/]vuetify/ },
          ],
        },
      },
    },
    // the prebuilt Plotly bundle alone is about 1.4 MB; it is already the smallest one with heatmaps
    chunkSizeWarningLimit: 1500,
    // the licenses of the bundled packages, which the minified files no longer carry, next to the app
    license: { fileName: 'third-party-licenses.txt' },
  },
}))
