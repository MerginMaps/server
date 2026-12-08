// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { NodeGlobalsPolyfillPlugin } from '@esbuild-plugins/node-globals-polyfill'
import ui from '@nuxt/ui/vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'

const serverPort = process.env.FLASK_RUN_PORT ?? 5000
const backend = { target: `http://127.0.0.1:${serverPort}` }

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  base:
    mode === 'production' && process.env.PUBLIC_PATH
      ? process.env.PUBLIC_PATH
      : '/',
  plugins: [
    vue(),
    ui({
      // Bundle every icon used in sources (and the ones below) at build time,
      // so self-hosted instances never fetch icons from the Iconify API.
      icon: {
        clientBundle: {
          scan: {
            globInclude: [
              'src/**/*.{vue,ts}',
              // icons used in @mergin/console-lib components
              '../console-lib/src/**/*.{vue,ts}'
            ]
          }
        }
      },
      ui: {
        // palettes are defined in @mergin/console-lib/main.css (from @mergin/lib theme)
        colors: {
          primary: 'grass',
          secondary: 'forest',
          success: 'grass',
          info: 'ocean',
          warning: 'sun',
          error: 'negative',
          // custom neutral palette works at runtime, the type allows only Tailwind ones
          neutral: 'night' as 'slate'
        },
        icons: {
          arrowDown: 'i-tabler-arrow-down',
          arrowLeft: 'i-tabler-arrow-left',
          arrowRight: 'i-tabler-arrow-right',
          arrowUp: 'i-tabler-arrow-up',
          caution: 'i-tabler-alert-square-rounded',
          check: 'i-tabler-check',
          chevronDoubleLeft: 'i-tabler-chevrons-left',
          chevronDoubleRight: 'i-tabler-chevrons-right',
          chevronDown: 'i-tabler-chevron-down',
          chevronLeft: 'i-tabler-chevron-left',
          chevronRight: 'i-tabler-chevron-right',
          chevronUp: 'i-tabler-chevron-up',
          close: 'i-tabler-x',
          copy: 'i-tabler-copy',
          copyCheck: 'i-tabler-copy-check',
          dark: 'i-tabler-moon',
          drag: 'i-tabler-grip-vertical',
          edit: 'i-tabler-pencil',
          ellipsis: 'i-tabler-dots',
          error: 'i-tabler-square-rounded-x',
          external: 'i-tabler-external-link',
          eye: 'i-tabler-eye',
          eyeOff: 'i-tabler-eye-off',
          file: 'i-tabler-file',
          folder: 'i-tabler-folder',
          folderOpen: 'i-tabler-folder-open',
          hash: 'i-tabler-hash',
          info: 'i-tabler-info-square-rounded',
          light: 'i-tabler-sun',
          loading: 'i-tabler-loader-2',
          menu: 'i-tabler-menu',
          minus: 'i-tabler-minus',
          panelClose: 'i-tabler-layout-sidebar-left-collapse',
          panelOpen: 'i-tabler-layout-sidebar-left-expand',
          plus: 'i-tabler-plus',
          reload: 'i-tabler-reload',
          search: 'i-tabler-search',
          stop: 'i-tabler-player-stop',
          star: 'i-tabler-star',
          success: 'i-tabler-square-rounded-check',
          system: 'i-tabler-device-desktop',
          tip: 'i-tabler-bulb',
          trash: 'i-tabler-trash',
          upload: 'i-tabler-upload',
          warning: 'i-tabler-alert-triangle'
        },
        // Mergin Maps buttons: grass background with forest text
        button: {
          slots: { base: 'font-semibold' },
          compoundVariants: [
            {
              color: 'primary',
              variant: 'solid',
              class: 'text-forest-800'
            }
          ]
        },
        card: { defaultVariants: { variant: 'soft' } },
        // soft alerts look like @mergin/lib messages (light background, dark text)
        alert: {
          defaultVariants: { variant: 'soft' },
          compoundVariants: [
            {
              color: 'success',
              variant: 'soft',
              class: {
                root: 'bg-success-200 text-forest-800 dark:bg-success/10 dark:text-success'
              }
            },
            {
              color: 'info',
              variant: 'soft',
              class: {
                root: 'bg-info-200 text-info-900 dark:bg-info/10 dark:text-info'
              }
            },
            {
              color: 'warning',
              variant: 'soft',
              class: {
                root: 'bg-warning-200 text-warning-900 dark:bg-warning/10 dark:text-warning'
              }
            },
            {
              color: 'error',
              variant: 'soft',
              class: {
                root: 'bg-error-200 text-error-900 dark:bg-error/10 dark:text-error'
              }
            }
          ]
        },
        empty: { defaultVariants: { variant: 'soft' } },
        input: { defaultVariants: { variant: 'soft' } },
        select: { defaultVariants: { variant: 'soft' } },
        textarea: { defaultVariants: { variant: 'soft' } },
        selectMenu: { defaultVariants: { variant: 'soft' } },
        inputMenu: { defaultVariants: { variant: 'soft' } },
        inputNumber: { defaultVariants: { variant: 'soft' } },
        inputTags: { defaultVariants: { variant: 'soft' } },
        inputDate: { defaultVariants: { variant: 'soft' } },
        inputTime: { defaultVariants: { variant: 'soft' } },
        pinInput: { defaultVariants: { variant: 'soft' } },
        dasboardPanel: { slots: { body: 'bg-default' } }
      }
    })
  ],

  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
      url: 'rollup-plugin-node-polyfills/polyfills/url'
    },
    // @mergin/lib and @mergin/console-lib externalize these, make sure
    // they resolve to the same (console-app) copy as the app itself.
    dedupe: [
      'vue',
      'pinia',
      'vue-router',
      '@nuxt/ui',
      '@mergin/lib',
      '@mergin/console-lib'
    ]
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
      '/v1': backend,
      '/v2': backend,
      '/app': backend,
      '/ping': backend,
      '/config': backend
    },
    watch: {
      ignored: ['!**/node_modules/@mergin/**']
    }
  }
}))
