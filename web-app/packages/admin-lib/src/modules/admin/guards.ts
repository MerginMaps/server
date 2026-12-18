// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import { Pinia } from 'pinia'
import { NavigationGuardWithThis } from 'vue-router'

import { useAdminStore } from './store'

/**
 * Route guard of admin apps: redirects to /login unless signed-in user has console access.
 * Console access is checked with console API, the result is kept until page reload or next login.
 */
export function consoleRouteGuard(
  pinia: Pinia,
  notAuthenticatedRedirectPath = 'login'
): NavigationGuardWithThis<undefined> {
  return async (to) => {
    if (to.meta.public) return true
    const adminStore = useAdminStore(pinia)
    const consoleUser =
      adminStore.consoleUser ?? (await adminStore.fetchConsoleUser())
    if (consoleUser) return true
    return {
      path: notAuthenticatedRedirectPath,
      query: { redirect: to.fullPath }
    }
  }
}
