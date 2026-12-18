// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import { defineConfig } from 'vite'

import packageJson from './package.json'

// Every dependency (and its subpaths, e.g. `vue-sonner/style.css`)
// is resolved by the app, not bundled. shadcn-vue components (src/components/ui)
// are part of the library.
const externals = [
  ...Object.keys(packageJson.dependencies),
  ...Object.keys(packageJson.peerDependencies)
].map((name) => new RegExp(`^${name}(/.*)?$`))

export default defineConfig(({ mode }) => ({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, './src')
    },
    dedupe: ['vue', 'pinia', 'vue-router', '@mergin/lib']
  },
  build: {
    sourcemap: mode !== 'production',
    lib: {
      entry: resolve(__dirname, 'src/main.ts'),
      name: 'console-lib',
      fileName: 'console-lib',
      formats: ['es']
    },
    rollupOptions: {
      external: externals,
      output: {
        exports: 'named'
      }
    }
  },
  optimizeDeps: {
    exclude: ['vue', 'vue-demi', '@mergin'],
    esbuildOptions: {
      define: {
        global: 'globalThis'
      }
    }
  }
}))
