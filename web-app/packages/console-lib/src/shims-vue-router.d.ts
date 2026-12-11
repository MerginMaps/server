// Copyright (C) Lutra Consulting Limited
//
// SPDX-License-Identifier: AGPL-3.0-only OR LicenseRef-MerginMaps-Commercial

import type { Component } from 'vue'
import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** Route is accessible without authentication */
    public?: boolean
    /** Page title, a function is resolved by `useRouterTitle` (`getConsoleTitle` for console routes) */
    title?: string | string[] | ((route, extended) => string | string[])
    /** Label of the route in the console sidebar menu and page header */
    menuTitle?: string
    /** Navigation icon component, e.g. `Settings` from `@tabler/icons-vue` */
    icon?: Component
    /** Show the route in the console sidebar menu (needs `name`, `menuTitle` and `icon`) */
    menu?: boolean
    /** Position in the sidebar menu, lower first */
    menuOrder?: number
    /** Hides the menu item when it returns false, evaluated reactively (e.g. store flags) */
    menuVisible?: () => boolean
  }
}
