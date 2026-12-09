// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import '@mergin/console-lib/main.css'

import { ConsoleModule, useSessionStore } from '@mergin/console-lib'
import { getHttpService, moduleUtils, useAppStore } from '@mergin/lib'

import { createMerginApp } from './app'
import { createPiniaInstance, getPiniaInstance } from './store'

async function main() {
  createPiniaInstance()
  const pinia = getPiniaInstance()

  // Console talks only to the standalone console backend (/console/*), the
  // http service of @mergin/lib is shared (CSRF token, interceptors).
  // Notification and form stores of @mergin/lib work without init.
  moduleUtils.initializeAppModule(ConsoleModule, {
    httpService: getHttpService()
  })

  // CSRF token, console settings and signed-in user, needed by router guard
  try {
    await useSessionStore(pinia).init()
  } catch {
    // shown as notification by App.vue
    useAppStore(pinia).setServerError(
      'Failed to load console, please try again later.'
    )
  }

  createMerginApp().mount('#app')
}

main()
