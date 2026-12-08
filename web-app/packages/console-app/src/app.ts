// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { useAppStore } from '@mergin/lib'
import ui from '@nuxt/ui/vue-plugin'
import { createApp } from 'vue'

import App from './App.vue'
import { createRouter } from './router'
import { addRouterToPinia, getPiniaInstance } from './store'

const createMerginApp = () => {
  const pinia = getPiniaInstance()
  const router = createRouter(pinia)
  addRouterToPinia(router)
  router.onError((e) => {
    const appStore = useAppStore(pinia)
    appStore.setServerError(e.message)
  })

  return createApp(App).use(pinia).use(router).use(ui)
}

export { createMerginApp }
