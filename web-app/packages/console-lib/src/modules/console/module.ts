// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { Module } from '@mergin/lib'

/** Provides http service for console API, routes are defined by the app. */
export const ConsoleModule: Module = {
  name: 'consoleModule',
  httpService: undefined,
  init: (services) => {
    if (services.httpService) {
      ConsoleModule.httpService = services.httpService
    } else {
      console.error(`Module ${ConsoleModule.name} - missing httpService`)
    }
  }
}
