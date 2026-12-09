// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { Component } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

/** Item of the console sidebar menu */
export interface ConsoleMenuItem {
  label: string
  /** Icon component, e.g. from `@tabler/icons-vue` */
  icon?: Component
  to: RouteLocationRaw
}
