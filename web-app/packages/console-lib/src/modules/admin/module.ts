// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { Module } from '@mergin/lib'

/** Provides http service for AdminApi, routes are defined by the app. */
export const AdminModule: Module = {
  name: 'adminModule',
  httpService: undefined,
  init: (services) => {
    if (services.httpService) {
      AdminModule.httpService = services.httpService
    } else {
      console.error(`Module ${AdminModule.name} - missing httpService`)
    }
  }
}
