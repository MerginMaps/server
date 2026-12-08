// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'
import Components from 'unplugin-vue-components/vite'
import { defineConfig } from 'vite'

import packageJson from './package.json'

// Every dependency (and its subpaths, e.g. `@nuxt/ui/components/Button.vue`)
// is resolved by the app, not bundled.
const externals = [
  ...Object.keys(packageJson.dependencies),
  ...Object.keys(packageJson.peerDependencies)
].map((name) => new RegExp(`^${name}(/.*)?$`))

export default defineConfig(({ mode }) => ({
  plugins: [
    vue(),
    // Nuxt UI components (<UButton>, ...) are compiled to imports of
    // `@nuxt/ui/components/*.vue` and left external. The app's `@nuxt/ui/vite`
    // plugin then resolves them, so they get the app's theme (app config).
    Components({
      dts: true,
      dirs: [],
      resolvers: [
        (name) => {
          if (/^U[A-Z]/.test(name)) {
            return {
              name: 'default',
              from: `@nuxt/ui/components/${name.slice(1)}.vue`
            }
          }
        }
      ]
    })
  ],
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
