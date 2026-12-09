// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { NodeGlobalsPolyfillPlugin } from '@esbuild-plugins/node-globals-polyfill'
import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'

// standalone console backend (server/console.py), e.g. in server folder:
// FLASK_APP=console flask run --port 5006 (EE: FLASK_APP=mergin_console.py)
const consolePort = process.env.FLASK_RUN_PORT ?? 5006
const consoleBackend = { target: `http://127.0.0.1:${consolePort}` }

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  base:
    mode === 'production' && process.env.PUBLIC_PATH
      ? process.env.PUBLIC_PATH
      : '/',
  plugins: [
    vue(),
    // theme and shadcn-vue components come from @mergin/console-lib/main.css
    tailwindcss()
  ],

  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      url: 'rollup-plugin-node-polyfills/polyfills/url'
    },
    // @mergin/lib and @mergin/console-lib externalize these, make sure
    // they resolve to the same (console-app) copy as the app itself.
    dedupe: ['vue', 'pinia', 'vue-router', '@mergin/lib', '@mergin/console-lib']
  },
  build: {
    sourcemap: mode !== 'production'
  },
  optimizeDeps: {
    exclude: ['vue', '@mergin', 'vue-demi'],
    esbuildOptions: {
      define: {
        global: 'globalThis'
      },
      plugins: [
        NodeGlobalsPolyfillPlugin({
          process: false,
          buffer: false
        })
      ]
    }
  },
  server: {
    proxy: {
      '/console': consoleBackend
    },
    watch: {
      ignored: ['!**/node_modules/@mergin/**']
    }
  }
}))
