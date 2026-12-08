// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import '@mergin/console-lib/main.css'

import { AdminModule } from '@mergin/console-lib'
import {
  getHttpService,
  initCsrfToken,
  InstanceModule,
  moduleUtils,
  UserModule,
  useInstanceStore
} from '@mergin/lib'

import { createMerginApp } from './app'
import { createPiniaInstance, getPiniaInstance } from './store'

async function main() {
  createPiniaInstance()
  const pinia = getPiniaInstance()
  const httpService = getHttpService()

  // Only modules whose APIs need the http service (notification and form
  // stores work without init). UI of @mergin/lib (PrimeVue) is not used here.
  moduleUtils.initializeAppModule(UserModule, { httpService })
  moduleUtils.initializeAppModule(InstanceModule, { httpService })
  moduleUtils.initializeAppModule(AdminModule, { httpService })

  const instanceStore = useInstanceStore(pinia)
  const response = await instanceStore.initApp()
  initCsrfToken(response)

  createMerginApp().mount('#app')
}

main()
